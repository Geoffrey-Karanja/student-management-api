from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, users, students, departments, attendance, assignments, grades, notifications, lecturers
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(students.router)
api_router.include_router(departments.router)
api_router.include_router(attendance.router)
api_router.include_router(assignments.router)
api_router.include_router(grades.router)
api_router.include_router(notifications.router)
api_router.include_router(lecturers.router)
