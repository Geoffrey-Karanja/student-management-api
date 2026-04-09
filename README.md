# Student Management API

A production-ready REST API for managing students, lecturers, attendance, grades, and assignments. Built with FastAPI, PostgreSQL, and Redis.

## Tech Stack

- **FastAPI** — async Python web framework
- **PostgreSQL** — primary database
- **SQLAlchemy 2.0** — ORM with Alembic migrations
- **Redis + Celery** — background task queue (notifications, reminders)
- **JWT** — stateless authentication with role-based access
- **Docker** — containerised local development

---

## Quick Start (Local)

### Prerequisites
- Python 3.12+
- Docker + Docker Compose
- Git

### 1. Clone and configure

```bash
git clone https://github.com/yourusername/student-management-api.git
cd student-management-api

cp .env.example .env
# Edit .env — set your SECRET_KEY, and any external service keys
```

### 2. Start the database and Redis

```bash
docker-compose up db redis -d
```

### 3. Create virtual environment and install deps

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Run database migrations

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

### 5. Start the API

```bash
uvicorn app.main:app --reload
```

API is live at **http://localhost:8000**
Interactive docs at **http://localhost:8000/docs**

### 6. Start the Celery worker (separate terminal)

```bash
celery -A app.core.celery_app worker --loglevel=info
```

---

## Run Everything with Docker

```bash
docker-compose up --build
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## API Overview

| Module | Endpoints | Roles |
|---|---|---|
| Auth | register, login, logout, refresh, forgot/reset password | Public |
| Users | me, update me, list users, delete user | All / Admin |
| Students | create, list, get, update | Admin / Lecturer |
| Departments | create, list | Admin / All |
| Courses | create, list, enroll | Admin / All |
| Attendance | mark, view by course, view by student, update | Lecturer / Admin |
| Assignments | post, list, get, submit, view submissions | Lecturer / Student |
| Grades | post, get by student, get by course, update | Lecturer / Admin |
| Notifications | list, mark read | All |

Base URL: `/api/v1`

Full interactive spec: `/docs` (Swagger UI) or `/redoc`

---

## Project Structure

```
student-management-api/
├── app/
│   ├── api/v1/endpoints/    # Route handlers (one file per module)
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── students.py
│   │   ├── departments.py
│   │   ├── attendance.py
│   │   ├── assignments.py
│   │   ├── grades.py
│   │   └── notifications.py
│   ├── core/
│   │   ├── config.py        # Settings from .env
│   │   ├── security.py      # JWT, hashing, role guards
│   │   └── celery_app.py    # Celery configuration
│   ├── db/
│   │   └── session.py       # SQLAlchemy engine + get_db
│   ├── models/
│   │   └── user.py          # All SQLAlchemy models
│   ├── schemas/
│   │   └── schemas.py       # All Pydantic request/response schemas
│   ├── services/
│   │   └── tasks.py         # Celery background tasks
│   └── main.py              # FastAPI app + CORS + router
├── alembic/                 # Database migrations
├── tests/
│   └── test_api.py          # Pytest test suite
├── docker-compose.yml
├── Dockerfile
├── render.yaml              # One-click Render deployment
├── requirements.txt
└── .env.example
```

---

## Role Permissions

| Action | Admin | Lecturer | Student |
|---|:---:|:---:|:---:|
| Register students | ✓ | | |
| Register lecturers | ✓ | | |
| Manage departments | ✓ | | |
| Enroll students in courses | ✓ | | |
| Mark attendance | ✓ | ✓ | |
| Post assignments | | ✓ | |
| Upload grades | | ✓ | |
| Submit assignments | | | ✓ |
| View own grades | | | ✓ |
| View own attendance | | | ✓ |
| View all students | ✓ | ✓ | |

---

## Deploying to Render

1. Push your code to GitHub
2. Go to [render.com](https://render.com) → New → Blueprint
3. Connect your repo — Render reads `render.yaml` and provisions everything automatically:
   - Web service (FastAPI)
   - Worker service (Celery)
   - PostgreSQL database
   - Redis instance

---

## Environment Variables

| Variable | Description | Required |
|---|---|:---:|
| `DATABASE_URL` | PostgreSQL connection string | ✓ |
| `SECRET_KEY` | JWT signing key (use `openssl rand -hex 32`) | ✓ |
| `REDIS_URL` | Redis connection string | ✓ |
| `ALGORITHM` | JWT algorithm (default: HS256) | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (default: 30) | |
| `CLOUDINARY_CLOUD_NAME` | For file uploads | |
| `RESEND_API_KEY` | For email notifications | |

---

## Roadmap — Phase 2

- [ ] WebSocket endpoint for real-time notifications
- [ ] Presigned URL flow for file uploads (Cloudinary)
- [ ] ML attendance risk detection model
- [ ] Grade prediction endpoint
- [ ] Admin analytics dashboard endpoint
- [ ] SMS notifications via Africa's Talking API
- [ ] Flutter mobile app
