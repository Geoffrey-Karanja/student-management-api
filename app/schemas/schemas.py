from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime
from app.models.user import RoleEnum, AttendanceStatus, NotificationType


# ── Shared ─────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    total: int
    page: int
    pages: int
    limit: int


# ── Auth ───────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    role: RoleEnum

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


# ── User ───────────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: str
    role: RoleEnum
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None


class UserListResponse(PaginatedResponse):
    items: List[UserOut]


# ── Department ─────────────────────────────────────────────────────────────

class DepartmentCreate(BaseModel):
    name: str
    code: str = Field(max_length=20)
    head_lecturer_id: Optional[UUID] = None


class DepartmentOut(BaseModel):
    id: UUID
    name: str
    code: str

    model_config = {"from_attributes": True}


# ── Lecturer ───────────────────────────────────────────────────────────────

class LecturerCreate(BaseModel):
    user_id: UUID
    staff_number: str
    specialization: Optional[str] = None


class LecturerOut(BaseModel):
    id: UUID
    staff_number: str
    specialization: Optional[str]
    user: UserOut

    model_config = {"from_attributes": True}


# ── Student ────────────────────────────────────────────────────────────────

class StudentCreate(BaseModel):
    user_id: UUID
    reg_number: str
    department_id: UUID
    year_of_study: int = Field(ge=1, le=8)
    date_of_birth: Optional[date] = None


class StudentOut(BaseModel):
    id: UUID
    reg_number: str
    year_of_study: int
    user: UserOut
    department: DepartmentOut

    model_config = {"from_attributes": True}


class StudentUpdate(BaseModel):
    year_of_study: Optional[int] = Field(default=None, ge=1, le=8)
    department_id: Optional[UUID] = None


class StudentListResponse(PaginatedResponse):
    items: List[StudentOut]


# ── Course ─────────────────────────────────────────────────────────────────

class CourseCreate(BaseModel):
    name: str
    code: str = Field(max_length=20)
    department_id: UUID
    lecturer_id: UUID
    credits: int = Field(default=3, ge=1, le=10)
    description: Optional[str] = None


class CourseOut(BaseModel):
    id: UUID
    name: str
    code: str
    credits: int
    department: DepartmentOut
    lecturer: LecturerOut

    model_config = {"from_attributes": True}


class EnrollRequest(BaseModel):
    student_id: UUID


# ── Attendance ─────────────────────────────────────────────────────────────

class AttendanceEntry(BaseModel):
    student_id: UUID
    status: AttendanceStatus


class AttendanceCreate(BaseModel):
    course_id: UUID
    date: date
    records: List[AttendanceEntry]


class AttendanceSessionOut(BaseModel):
    session_id: UUID
    recorded: int
    date: date


class AttendanceSummary(BaseModel):
    course: CourseOut
    percent: float
    sessions: int
    present: int
    absent: int
    late: int


class StudentAttendanceOut(BaseModel):
    overall_percent: float
    by_course: List[AttendanceSummary]


class AttendanceUpdate(BaseModel):
    status: AttendanceStatus


# ── Assignment ─────────────────────────────────────────────────────────────

class AssignmentCreate(BaseModel):
    course_id: UUID
    title: str
    description: Optional[str] = None
    due_date: datetime
    max_score: float = Field(default=100.0, ge=0)
    attachment_url: Optional[str] = None


class AssignmentOut(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    due_date: datetime
    max_score: float
    attachment_url: Optional[str]
    course: CourseOut

    model_config = {"from_attributes": True}


class SubmissionCreate(BaseModel):
    file_url: Optional[str] = None
    notes: Optional[str] = None


class SubmissionOut(BaseModel):
    id: UUID
    student: StudentOut
    submitted_at: datetime
    file_url: Optional[str]
    notes: Optional[str]
    score: Optional[float] = None

    model_config = {"from_attributes": True}


# ── Grades ─────────────────────────────────────────────────────────────────

class GradeCreate(BaseModel):
    submission_id: UUID
    score: float = Field(ge=0)
    feedback: Optional[str] = None


class GradeOut(BaseModel):
    id: UUID
    score: float
    feedback: Optional[str]
    graded_at: datetime

    model_config = {"from_attributes": True}


class GradeEntry(BaseModel):
    course: CourseOut
    assignment_title: str
    score: float
    max_score: float
    percentage: float


class StudentGradesOut(BaseModel):
    gpa: float
    grades: List[GradeEntry]


class CourseGradeSummary(BaseModel):
    average: float
    highest: float
    lowest: float
    pass_rate: float
    total_graded: int


class GradeUpdate(BaseModel):
    score: Optional[float] = Field(default=None, ge=0)
    feedback: Optional[str] = None


# ── Notifications ──────────────────────────────────────────────────────────

class NotificationOut(BaseModel):
    id: UUID
    type: NotificationType
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
