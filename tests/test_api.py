import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import Base, get_db

# ── In-memory SQLite for tests ──────────────────────────────────────────────
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


# ── Helpers ────────────────────────────────────────────────────────────────

def register_user(email="admin@test.com", password="Admin1234", role="admin"):
    return client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "first_name": "Test",
        "last_name": "User",
        "role": role,
    })


def login_user(email="admin@test.com", password="Admin1234"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]


# ── Auth tests ─────────────────────────────────────────────────────────────

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_success():
    res = register_user()
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "admin@test.com"
    assert data["role"] == "admin"
    assert "password_hash" not in data


def test_register_duplicate_email():
    register_user()
    res = register_user()
    assert res.status_code == 400
    assert "already registered" in res.json()["detail"]


def test_register_weak_password():
    res = client.post("/api/v1/auth/register", json={
        "email": "weak@test.com",
        "password": "short",
        "first_name": "Weak",
        "last_name": "Pass",
        "role": "student",
    })
    assert res.status_code == 422


def test_login_success():
    register_user()
    res = client.post("/api/v1/auth/login", json={
        "email": "admin@test.com",
        "password": "Admin1234",
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password():
    register_user()
    res = client.post("/api/v1/auth/login", json={
        "email": "admin@test.com",
        "password": "WrongPass1",
    })
    assert res.status_code == 401


def test_get_me():
    register_user()
    token = login_user()
    res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "admin@test.com"


def test_get_me_no_token():
    res = client.get("/api/v1/users/me")
    assert res.status_code == 401


def test_refresh_token():
    register_user()
    login_res = client.post("/api/v1/auth/login", json={
        "email": "admin@test.com", "password": "Admin1234"
    })
    refresh_token = login_res.json()["refresh_token"]
    res = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    assert "access_token" in res.json()


# ── Role access tests ──────────────────────────────────────────────────────

def test_student_cannot_list_users():
    register_user(email="student@test.com", role="student")
    token = login_user(email="student@test.com")
    res = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403


def test_admin_can_list_users():
    register_user()
    token = login_user()
    res = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "total" in data


# ── Department tests ───────────────────────────────────────────────────────

def test_create_department():
    register_user()
    token = login_user()
    res = client.post("/api/v1/departments", json={
        "name": "Computer Science",
        "code": "CS",
    }, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 201
    assert res.json()["code"] == "CS"


def test_list_departments():
    register_user()
    token = login_user()
    client.post("/api/v1/departments", json={"name": "Engineering", "code": "ENG"},
                headers={"Authorization": f"Bearer {token}"})
    res = client.get("/api/v1/departments", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert len(res.json()) >= 1
