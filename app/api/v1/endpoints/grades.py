from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.db.session import get_db
from app.models.user import (
    User, Grade, Submission, Student, Enrollment, RoleEnum,
)
from app.core.security import get_current_user, require_role
from app.schemas.schemas import (
    GradeCreate, GradeOut, GradeUpdate,
    StudentGradesOut, CourseGradeSummary,
)

router = APIRouter(prefix="/grades", tags=["Grades"])


@router.post("", response_model=GradeOut, status_code=201)
def create_grade(
    payload: GradeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("lecturer", "admin")),
):
    submission = db.query(Submission).filter(Submission.id == payload.submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    if submission.grade:
        raise HTTPException(status_code=400, detail="Submission already graded. Use PUT to update.")

    # Validate score doesn't exceed max
    max_score = submission.assignment.max_score
    if payload.score > max_score:
        raise HTTPException(
            status_code=400,
            detail=f"Score {payload.score} exceeds max score of {max_score}",
        )

    lecturer = current_user.lecturer_profile
    grade = Grade(
        submission_id=payload.submission_id,
        score=payload.score,
        feedback=payload.feedback,
        graded_by_id=lecturer.id if lecturer else None,
    )
    db.add(grade)
    db.commit()
    db.refresh(grade)
    return grade


@router.get("/student/{student_id}", response_model=StudentGradesOut)
def get_student_grades(
    student_id: UUID,
    course_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Students can only see their own grades
    if current_user.role == RoleEnum.student:
        profile = current_user.student_profile
        if not profile or profile.id != student_id:
            raise HTTPException(status_code=403, detail="Access denied")

    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    query = (
        db.query(Submission)
        .filter(Submission.student_id == student_id)
        .join(Grade)
    )

    grades_list = []
    total_weighted = 0.0
    total_credits = 0

    for submission in query.all():
        assignment = submission.assignment
        if course_id and assignment.course_id != course_id:
            continue
        grade = submission.grade
        percentage = round(grade.score / assignment.max_score * 100, 1)
        grades_list.append({
            "course": assignment.course,
            "assignment_title": assignment.title,
            "score": grade.score,
            "max_score": assignment.max_score,
            "percentage": percentage,
        })
        credits = assignment.course.credits
        total_weighted += (percentage / 100) * 4.0 * credits
        total_credits += credits

    gpa = round(total_weighted / total_credits, 2) if total_credits else 0.0
    return StudentGradesOut(gpa=gpa, grades=grades_list)


@router.get("/course/{course_id}", response_model=CourseGradeSummary)
def get_course_grade_summary(
    course_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin", "lecturer")),
):
    grades = (
        db.query(Grade)
        .join(Submission)
        .join(Submission.assignment)
        .filter(Submission.assignment.has(course_id=course_id))
        .all()
    )
    if not grades:
        return CourseGradeSummary(
            average=0, highest=0, lowest=0, pass_rate=0, total_graded=0
        )

    scores = [g.score for g in grades]
    passing = sum(1 for g in grades if g.score / g.submission.assignment.max_score >= 0.5)
    return CourseGradeSummary(
        average=round(sum(scores) / len(scores), 2),
        highest=max(scores),
        lowest=min(scores),
        pass_rate=round(passing / len(scores) * 100, 1),
        total_graded=len(scores),
    )


@router.put("/{grade_id}", response_model=GradeOut)
def update_grade(
    grade_id: UUID,
    payload: GradeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("lecturer", "admin")),
):
    grade = db.query(Grade).filter(Grade.id == grade_id).first()
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(grade, field, value)
    db.commit()
    db.refresh(grade)
    return grade
