from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID

from app.db.session import get_db
from app.models.user import User, Department, Course, Enrollment, Student
from app.core.security import get_current_user, require_role
from app.schemas.schemas import (
    DepartmentCreate, DepartmentOut,
    CourseCreate, CourseOut, EnrollRequest,
)

router = APIRouter(tags=["Departments & Courses"])


# ── Departments ─────────────────────────────────────────────────────────────

@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    if db.query(Department).filter(Department.code == payload.code).first():
        raise HTTPException(status_code=400, detail="Department code already exists")
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(Department).all()


# ── Courses ────────────────────────────────────────────────────────────────

@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    if db.query(Course).filter(Course.code == payload.code).first():
        raise HTTPException(status_code=400, detail="Course code already exists")
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/courses", response_model=List[CourseOut])
def list_courses(
    department_id: Optional[UUID] = None,
    lecturer_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Course).filter(Course.is_active == True)
    if department_id:
        query = query.filter(Course.department_id == department_id)
    if lecturer_id:
        query = query.filter(Course.lecturer_id == lecturer_id)
    return query.all()


@router.post("/courses/{course_id}/enroll", status_code=200)
def enroll_student(
    course_id: UUID,
    payload: EnrollRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    existing = db.query(Enrollment).filter(
        Enrollment.course_id == course_id,
        Enrollment.student_id == payload.student_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Student already enrolled")

    enrollment = Enrollment(course_id=course_id, student_id=payload.student_id)
    db.add(enrollment)
    db.commit()
    return {"message": "Enrolled successfully"}
