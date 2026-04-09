from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.user import Notification, NotificationType, User, Enrollment
from uuid import UUID


def _get_db():
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


@celery_app.task(name="notify_assignment_posted")
def notify_assignment_posted(assignment_id: str, course_id: str, title: str):
    """Notify all enrolled students when a new assignment is posted."""
    db = SessionLocal()
    try:
        enrollments = db.query(Enrollment).filter(
            Enrollment.course_id == course_id
        ).all()

        notifications = [
            Notification(
                user_id=e.student.user_id,
                type=NotificationType.assignment,
                title="New Assignment",
                message=f'Assignment "{title}" has been posted.',
                related_id=assignment_id,
            )
            for e in enrollments
            if e.student
        ]
        db.bulk_save_objects(notifications)
        db.commit()
    finally:
        db.close()


@celery_app.task(name="notify_grade_posted")
def notify_grade_posted(student_user_id: str, assignment_title: str, score: float):
    """Notify a student when their assignment is graded."""
    db = SessionLocal()
    try:
        notif = Notification(
            user_id=student_user_id,
            type=NotificationType.grade,
            title="Grade Posted",
            message=f'Your submission for "{assignment_title}" has been graded: {score}',
        )
        db.add(notif)
        db.commit()
    finally:
        db.close()


@celery_app.task(name="notify_low_attendance")
def notify_low_attendance(student_user_id: str, course_name: str, percent: float):
    """Alert student when attendance drops below 75%."""
    db = SessionLocal()
    try:
        notif = Notification(
            user_id=student_user_id,
            type=NotificationType.attendance,
            title="Low Attendance Warning",
            message=(
                f'Your attendance in {course_name} is {percent:.1f}%, '
                f'which is below the required 75%.'
            ),
        )
        db.add(notif)
        db.commit()
    finally:
        db.close()


@celery_app.task(name="send_assignment_reminders")
def send_assignment_reminders():
    """Periodic task — remind students of assignments due within 24 hours."""
    from datetime import datetime, timedelta
    from app.models.user import Assignment

    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() + timedelta(hours=24)
        now = datetime.utcnow()

        upcoming = db.query(Assignment).filter(
            Assignment.due_date > now,
            Assignment.due_date <= cutoff,
            Assignment.is_active == True,
        ).all()

        for assignment in upcoming:
            enrollments = db.query(Enrollment).filter(
                Enrollment.course_id == assignment.course_id
            ).all()
            notifications = [
                Notification(
                    user_id=e.student.user_id,
                    type=NotificationType.assignment,
                    title="Assignment Due Soon",
                    message=f'"{assignment.title}" is due in less than 24 hours.',
                    related_id=str(assignment.id),
                )
                for e in enrollments
                if e.student
            ]
            db.bulk_save_objects(notifications)

        db.commit()
    finally:
        db.close()
