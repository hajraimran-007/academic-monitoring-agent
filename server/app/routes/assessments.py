
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(prefix="/assessments", tags=["Assessments"])


class AssessmentCreate(BaseModel):
    subject_id: int
    title: str
    type: Literal["assignment", "quiz", "mid", "final"]
    total_marks: float = Field(gt=0)
    weightage_percent: float = Field(ge=0, le=100)
    due_date: date | None = None


@router.post("/")
def create_assessment(
    data: AssessmentCreate,
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.begin() as conn:

        subject = conn.execute(
            text("""
                SELECT id, teacher_id
                FROM subjects
                WHERE id = :subject_id
            """),
            {"subject_id": data.subject_id}
        ).mappings().first()

        if not subject:
            raise HTTPException(
                status_code=404,
                detail="Subject not found"
            )

        if user["role"] == "teacher" and subject["teacher_id"] != user["id"]:
            raise HTTPException(
                status_code=403,
                detail="You can only create assessments for your own subjects"
            )

        new_id = conn.execute(
            text("""
                INSERT INTO assessments
                (
                    subject_id,
                    title,
                    type,
                    total_marks,
                    weightage_percent,
                    due_date
                )
                VALUES
                (
                    :subject_id,
                    :title,
                    :type,
                    :total_marks,
                    :weightage_percent,
                    :due_date
                )
                RETURNING id
            """),
            {
                "subject_id": data.subject_id,
                "title": data.title.strip(),
                "type": data.type,
                "total_marks": data.total_marks,
                "weightage_percent": data.weightage_percent,
                "due_date": data.due_date
            }
        ).scalar()

    return {
        "id": new_id,
        "subject_id": data.subject_id,
        "title": data.title,
        "type": data.type,
        "total_marks": data.total_marks,
        "weightage_percent": data.weightage_percent,
        "due_date": data.due_date,
        "message": "Assessment created successfully"
    }


@router.get("/")
def list_assessments(
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.connect() as conn:

        if user["role"] == "admin":
            rows = conn.execute(
                text("""
                    SELECT
                        assessments.id,
                        assessments.subject_id,
                        subjects.name AS subject_name,
                        assessments.title,
                        assessments.type,
                        assessments.total_marks,
                        assessments.weightage_percent,
                        assessments.due_date
                    FROM assessments
                    JOIN subjects
                        ON assessments.subject_id = subjects.id
                    ORDER BY assessments.id
                """)
            ).mappings().all()

        else:
            rows = conn.execute(
                text("""
                    SELECT
                        assessments.id,
                        assessments.subject_id,
                        subjects.name AS subject_name,
                        assessments.title,
                        assessments.type,
                        assessments.total_marks,
                        assessments.weightage_percent,
                        assessments.due_date
                    FROM assessments
                    JOIN subjects
                        ON assessments.subject_id = subjects.id
                    WHERE subjects.teacher_id = :teacher_id
                    ORDER BY assessments.id
                """),
                {"teacher_id": user["id"]}
            ).mappings().all()

    return list(rows)
