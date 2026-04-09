from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.db.session import get_db
from app.models.user import User, Student, RoleEnum
from app.core.security import get_current_user, require_role
from app.schemas.schemas import (
    StudentCreate, StudentOut, StudentUpdate, StudentListResponse,
)

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("", response_model=StudentOut, status_code=201)
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    # Ensure user exists and has student role
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != RoleEnum.student:
        raise HTTPException(status_code=400, detail="User role must be 'student'")
    if db.query(Student).filter(Student.reg_number == payload.reg_number).first():
        raise HTTPException(status_code=400, detail="Registration number already exists")

    student = Student(**payload.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.get("", response_model=StudentListResponse)
def list_students(
    department_id: Optional[UUID] = None,
    year: Optional[int] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin", "lecturer")),
):
    query = db.query(Student).join(User)
    if department_id:
        query = query.filter(Student.department_id == department_id)
    if year:
        query = query.filter(Student.year_of_study == year)
    if search:
        query = query.filter(
            User.first_name.ilike(f"%{search}%") |
            User.last_name.ilike(f"%{search}%") |
            Student.reg_number.ilike(f"%{search}%")
        )
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return StudentListResponse(
        items=items, total=total, page=page,
        pages=-(-total // limit), limit=limit,
    )


@router.get("/{student_id}", response_model=StudentOut)
def get_student(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Students can only view their own profile
    if current_user.role == RoleEnum.student:
        if not current_user.student_profile or current_user.student_profile.id != student_id:
            raise HTTPException(status_code=403, detail="Access denied")

    return student


@router.put("/{student_id}", response_model=StudentOut)
def update_student(
    student_id: UUID,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(student, field, value)
    db.commit()
    db.refresh(student)
    return student
