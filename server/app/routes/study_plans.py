
import json
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from sqlalchemy import text

from app.database import engine
from app.routes.auth import get_current_user, require_role


router = APIRouter(prefix="/study-plans", tags=["Study Plans"])


class StudyPlanCreate(BaseModel):
    student_id: int
    subject_id: int
    tasks: dict[str, Any] | list[Any]
    status: Literal["draft", "approved", "completed"] = "draft"
    reviewed_by: int | None = None


@router.post("/")
def create_study_plan(
    data: StudyPlanCreate,
    current_user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.begin() as conn:

        student = conn.execute(
            text("""
                SELECT id FROM users
                WHERE id = :student_id AND role = 'student'
            """),
            {"student_id": data.student_id}
        ).fetchone()

        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        subject = conn.execute(
            text("SELECT id, teacher_id FROM subjects WHERE id = :subject_id"),
            {"subject_id": data.subject_id}
        ).fetchone()

        if not subject:
            raise HTTPException(status_code=404, detail="Subject not found")

        if current_user["role"] == "teacher":
            if subject.teacher_id != current_user["id"]:
                raise HTTPException(
                    status_code=403,
                    detail="You can only create plans for your own subjects"
                )

        if data.reviewed_by is not None:
            reviewer = conn.execute(
                text("""
                    SELECT id FROM users
                    WHERE id = :reviewed_by AND role = 'teacher'
                """),
                {"reviewed_by": data.reviewed_by}
            ).fetchone()

            if not reviewer:
                raise HTTPException(
                    status_code=404,
                    detail="Reviewing teacher not found"
                )

        result = conn.execute(
            text("""
                INSERT INTO study_plans
                (student_id, subject_id, tasks, status, reviewed_by, created_at)
                VALUES (
                    :student_id,
                    :subject_id,
                    CAST(:tasks AS jsonb),
                    :status,
                    :reviewed_by,
                    CURRENT_TIMESTAMP
                )
                RETURNING id, student_id, subject_id, tasks,
                          status, reviewed_by, created_at
            """),
            {
                "student_id": data.student_id,
                "subject_id": data.subject_id,
                "tasks": json.dumps(data.tasks),
                "status": data.status,
                "reviewed_by": data.reviewed_by
            }
        ).mappings().first()

    return {
        "message": "Study plan created successfully",
        "study_plan": dict(result)
    }


@router.get("/")
def get_study_plans(
    current_user: dict = Depends(require_role("admin", "teacher"))
):
    query = """
        SELECT sp.id, sp.student_id, u.name AS student_name,
               sp.subject_id, s.name AS subject_name,
               sp.tasks, sp.status, sp.reviewed_by, sp.created_at
        FROM study_plans sp
        JOIN users u ON sp.student_id = u.id
        JOIN subjects s ON sp.subject_id = s.id
    """

    params = {}

    if current_user["role"] == "teacher":
        query += " WHERE s.teacher_id = :teacher_id"
        params["teacher_id"] = current_user["id"]

    query += " ORDER BY sp.created_at DESC"

    with engine.connect() as conn:
        result = conn.execute(text(query), params).mappings().all()

    return [dict(row) for row in result]
