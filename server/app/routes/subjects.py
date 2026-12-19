
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role, get_current_user

router = APIRouter(prefix="/subjects", tags=["Subjects"])


class SubjectCreate(BaseModel):
    name: str
    class_id: int
    teacher_id: int


@router.post("/")
def create_subject(
    data: SubjectCreate,
    user: dict = Depends(require_role("admin"))
):
    with engine.begin() as conn:

        class_exists = conn.execute(
            text("SELECT 1 FROM classes WHERE id = :id"),
            {"id": data.class_id}
        ).first()

        if not class_exists:
            raise HTTPException(
                status_code=404,
                detail="Class not found"
            )

        teacher = conn.execute(
            text("SELECT id FROM users WHERE id = :id AND role = 'teacher'"),
            {"id": data.teacher_id}
        ).first()

        if not teacher:
            raise HTTPException(
                status_code=404,
                detail="Teacher not found"
            )

        new_id = conn.execute(
            text("""
                INSERT INTO subjects (name, class_id, teacher_id)
                VALUES (:name, :class_id, :teacher_id)
                RETURNING id
            """),
            {
                "name": data.name.strip(),
                "class_id": data.class_id,
                "teacher_id": data.teacher_id
            }
        ).scalar()

    return {
        "id": new_id,
        "name": data.name,
        "class_id": data.class_id,
        "teacher_id": data.teacher_id,
        "message": "Subject created successfully"
    }


@router.get("/")
def list_subjects(
    user: dict = Depends(get_current_user)
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    subjects.id,
                    subjects.name,
                    classes.name AS class_name,
                    users.name AS teacher_name
                FROM subjects
                JOIN classes ON subjects.class_id = classes.id
                LEFT JOIN users ON subjects.teacher_id = users.id
                ORDER BY subjects.id
            """)
        ).mappings().all()

    return list(rows)
