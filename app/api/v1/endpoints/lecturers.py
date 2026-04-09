from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.db.session import get_db
from app.models.user import User, Lecturer, RoleEnum
from app.core.security import require_role
from app.schemas.schemas import LecturerCreate, LecturerOut

router = APIRouter(prefix="/lecturers", tags=["Lecturers"])


@router.post("", response_model=LecturerOut, status_code=201)
def create_lecturer(
    payload: LecturerCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != RoleEnum.lecturer:
        raise HTTPException(status_code=400, detail="User role must be 'lecturer'")
    if db.query(Lecturer).filter(Lecturer.staff_number == payload.staff_number).first():
        raise HTTPException(status_code=400, detail="Staff number already exists")

    lecturer = Lecturer(**payload.model_dump())
    db.add(lecturer)
    db.commit()
    db.refresh(lecturer)
    return lecturer


@router.get("", response_model=List[LecturerOut])
def list_lecturers(
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    return db.query(Lecturer).all()


@router.get("/{lecturer_id}", response_model=LecturerOut)
def get_lecturer(
    lecturer_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    lecturer = db.query(Lecturer).filter(Lecturer.id == lecturer_id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Lecturer not found")
    return lecturer
