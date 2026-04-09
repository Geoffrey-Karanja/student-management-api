from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.db.session import get_db
from app.models.user import (
    User, Assignment, Submission, Enrollment, RoleEnum,
)
from app.core.security import get_current_user, require_role
from app.schemas.schemas import (
    AssignmentCreate, AssignmentOut,
    SubmissionCreate, SubmissionOut,
)

router = APIRouter(prefix="/assignments", tags=["Assignments"])


@router.post("", response_model=AssignmentOut, status_code=201)
def create_assignment(
    payload: AssignmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("lecturer", "admin")),
):
    assignment = Assignment(**payload.model_dump())
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("", response_model=List[AssignmentOut])
def list_assignments(
    course_id: Optional[UUID] = None,
    status: Optional[str] = None,  # "open" | "closed"
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Assignment)

    # Students only see assignments for their enrolled courses
    if current_user.role == RoleEnum.student:
        profile = current_user.student_profile
        if not profile:
            return []
        enrolled_course_ids = [e.course_id for e in profile.enrollments]
        query = query.filter(Assignment.course_id.in_(enrolled_course_ids))

    if course_id:
        query = query.filter(Assignment.course_id == course_id)
    if status == "open":
        query = query.filter(Assignment.due_date >= datetime.utcnow())
    elif status == "closed":
        query = query.filter(Assignment.due_date < datetime.utcnow())

    return query.order_by(Assignment.due_date.asc()).all()


@router.get("/{assignment_id}", response_model=AssignmentOut)
def get_assignment(
    assignment_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.post("/{assignment_id}/submit", response_model=SubmissionOut, status_code=201)
def submit_assignment(
    assignment_id: UUID,
    payload: SubmissionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if datetime.utcnow() > assignment.due_date:
        raise HTTPException(status_code=400, detail="Submission deadline has passed")

    student = current_user.student_profile
    if not student:
        raise HTTPException(status_code=400, detail="No student profile found")

    existing = db.query(Submission).filter(
        Submission.assignment_id == assignment_id,
        Submission.student_id == student.id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already submitted")

    submission = Submission(
        assignment_id=assignment_id,
        student_id=student.id,
        **payload.model_dump(),
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/{assignment_id}/submissions", response_model=List[SubmissionOut])
def list_submissions(
    assignment_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("lecturer", "admin")),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment.submissions
