
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role
from app.security import generate_temp_password, hash_password

router = APIRouter(prefix="/users", tags=["Users"])


# ---------------- TEACHER ----------------

class TeacherCreate(BaseModel):
    name: str
    email: str
    phone: str | None = None


@router.post("/teachers")
def create_teacher(
    data: TeacherCreate,
    user: dict = Depends(require_role("admin"))
):
    email = data.email.strip().lower()
    temp_password = generate_temp_password()

    with engine.begin() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM users WHERE email = :email"),
            {"email": email}
        ).first()

        if exists:
            raise HTTPException(
                status_code=400,
                detail="Email already exists"
            )

        new_id = conn.execute(
            text("""
                INSERT INTO users
                (name, email, password_hash, role, phone, must_change_password)
                VALUES
                (:name, :email, :hash, 'teacher', :phone, TRUE)
                RETURNING id
            """),
            {
                "name": data.name.strip(),
                "email": email,
                "hash": hash_password(temp_password),
                "phone": data.phone,
            },
        ).scalar()

    return {
        "id": new_id,
        "name": data.name,
        "email": email,
        "temporary_password": temp_password,
        "note": "Show this password once. The teacher must change it at first login.",
    }


@router.get("/teachers")
def list_teachers(
    user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT id, name, email, phone
                FROM users
                WHERE role = 'teacher'
                ORDER BY id
            """)
        ).mappings().all()

    return list(rows)


# ---------------- STUDENT ----------------

class StudentCreate(BaseModel):
    name: str
    email: str
    roll_no: str
    class_id: int | None = None
    phone: str | None = None


@router.post("/students")
def create_student(
    data: StudentCreate,
    user: dict = Depends(require_role("admin"))
):
    email = data.email.strip().lower()
    roll_no = data.roll_no.strip()
    temp_password = generate_temp_password()

    with engine.begin() as conn:

        exists = conn.execute(
            text("""
                SELECT 1
                FROM users
                WHERE email = :email OR roll_no = :roll_no
            """),
            {
                "email": email,
                "roll_no": roll_no
            }
        ).first()

        if exists:
            raise HTTPException(
                status_code=400,
                detail="Email or roll number already exists"
            )

        if data.class_id is not None:
            class_exists = conn.execute(
                text("SELECT 1 FROM classes WHERE id = :id"),
                {"id": data.class_id}
            ).first()

            if not class_exists:
                raise HTTPException(
                    status_code=404,
                    detail="Class not found"
                )

        new_id = conn.execute(
            text("""
                INSERT INTO users
                (
                    name,
                    email,
                    password_hash,
                    role,
                    roll_no,
                    class_id,
                    phone,
                    must_change_password
                )
                VALUES
                (
                    :name,
                    :email,
                    :hash,
                    'student',
                    :roll_no,
                    :class_id,
                    :phone,
                    TRUE
                )
                RETURNING id
            """),
            {
                "name": data.name.strip(),
                "email": email,
                "hash": hash_password(temp_password),
                "roll_no": roll_no,
                "class_id": data.class_id,
                "phone": data.phone
            }
        ).scalar()

    return {
        "id": new_id,
        "name": data.name,
        "email": email,
        "roll_no": roll_no,
        "class_id": data.class_id,
        "temporary_password": temp_password,
        "message": "Student registered successfully"
    }


@router.get("/students")
def list_students(
    user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    users.id,
                    users.name,
                    users.email,
                    users.roll_no,
                    users.phone,
                    users.class_id,
                    classes.name AS class_name
                FROM users
                LEFT JOIN classes
                    ON users.class_id = classes.id
                WHERE users.role = 'student'
                ORDER BY users.id
            """)
        ).mappings().all()

    return list(rows)
