from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID

from app.db.session import get_db
from app.models.user import (
    User, Student, AttendanceSession, AttendanceRecord,
    Enrollment, RoleEnum,
)
from app.core.security import get_current_user, require_role
from app.schemas.schemas import (
    AttendanceCreate, AttendanceSessionOut, AttendanceUpdate,
    StudentAttendanceOut, AttendanceSummary,
)

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post("", response_model=AttendanceSessionOut, status_code=201)
def mark_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("lecturer", "admin")),
):
    lecturer = current_user.lecturer_profile
    if not lecturer:
        raise HTTPException(status_code=400, detail="User has no lecturer profile")

    # Check session doesn't already exist for this date + course
    existing = db.query(AttendanceSession).filter(
        AttendanceSession.course_id == payload.course_id,
        AttendanceSession.date == payload.date,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Attendance already marked for this date")

    session = AttendanceSession(
        course_id=payload.course_id,
        date=payload.date,
        marked_by_id=lecturer.id,
    )
    db.add(session)
    db.flush()  # get session.id before adding records

    records = [
        AttendanceRecord(
            session_id=session.id,
            student_id=entry.student_id,
            status=entry.status,
        )
        for entry in payload.records
    ]
    db.bulk_save_objects(records)
    db.commit()

    return AttendanceSessionOut(
        session_id=session.id,
        recorded=len(records),
        date=session.date,
    )


@router.get("/course/{course_id}")
def get_course_attendance(
    course_id: UUID,
    student_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin", "lecturer")),
):
    query = (
        db.query(AttendanceRecord)
        .join(AttendanceSession)
        .filter(AttendanceSession.course_id == course_id)
    )
    if student_id:
        query = query.filter(AttendanceRecord.student_id == student_id)

    records = query.all()
    return [
        {
            "date": r.session.date,
            "student_id": r.student_id,
            "status": r.status,
        }
        for r in records
    ]


@router.get("/student/{student_id}", response_model=StudentAttendanceOut)
def get_student_attendance(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Students can only view own attendance
    if current_user.role == RoleEnum.student:
        profile = current_user.student_profile
        if not profile or profile.id != student_id:
            raise HTTPException(status_code=403, detail="Access denied")

    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    enrollments = (
        db.query(Enrollment).filter(Enrollment.student_id == student_id).all()
    )

    by_course = []
    total_sessions = 0
    total_present = 0

    for enrollment in enrollments:
        course = enrollment.course
        sessions = db.query(AttendanceSession).filter(
            AttendanceSession.course_id == course.id
        ).all()
        session_ids = [s.id for s in sessions]

        if not session_ids:
            continue

        records = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id.in_(session_ids),
            AttendanceRecord.student_id == student_id,
        ).all()

        present = sum(1 for r in records if r.status == "present")
        late = sum(1 for r in records if r.status == "late")
        absent = sum(1 for r in records if r.status == "absent")
        n = len(sessions)
        percent = round((present + late * 0.5) / n * 100, 1) if n else 0

        total_sessions += n
        total_present += present

        by_course.append({
            "course": course,
            "percent": percent,
            "sessions": n,
            "present": present,
            "absent": absent,
            "late": late,
        })

    overall = round(total_present / total_sessions * 100, 1) if total_sessions else 0
    return StudentAttendanceOut(overall_percent=overall, by_course=by_course)


@router.put("/{record_id}", status_code=200)
def update_attendance(
    record_id: UUID,
    payload: AttendanceUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("lecturer", "admin")),
):
    record = db.query(AttendanceRecord).filter(AttendanceRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    record.status = payload.status
    db.commit()
    return {"message": "Attendance updated", "status": payload.status}
