
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(prefix="/marks", tags=["Marks"])


class MarksCreate(BaseModel):
    assessment_id: int
    student_id: int
    obtained_marks: float | None = Field(default=None, ge=0)
    status: Literal["graded", "submitted", "missing"] = "missing"


@router.post("/")
def create_marks(
    data: MarksCreate,
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.begin() as conn:

        student = conn.execute(
            text("""
                SELECT id
                FROM users
                WHERE id = :student_id
                AND role = 'student'
            """),
            {"student_id": data.student_id}
        ).first()

        if not student:
            raise HTTPException(
                status_code=404,
                detail="Student not found"
            )

        assessment = conn.execute(
            text("""
                SELECT
                    assessments.id,
                    subjects.teacher_id
                FROM assessments
                JOIN subjects
                    ON assessments.subject_id = subjects.id
                WHERE assessments.id = :assessment_id
            """),
            {"assessment_id": data.assessment_id}
        ).mappings().first()

        if not assessment:
            raise HTTPException(
                status_code=404,
                detail="Assessment not found"
            )

        if (
            user["role"] == "teacher"
            and assessment["teacher_id"] != user["id"]
        ):
            raise HTTPException(
                status_code=403,
                detail="You can only manage marks for your own subjects"
            )

        existing = conn.execute(
            text("""
                SELECT id
                FROM marks
                WHERE assessment_id = :assessment_id
                AND student_id = :student_id
            """),
            {
                "assessment_id": data.assessment_id,
                "student_id": data.student_id
            }
        ).first()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Marks record already exists for this student and assessment"
            )

        new_id = conn.execute(
            text("""
                INSERT INTO marks
                (
                    assessment_id,
                    student_id,
                    obtained_marks,
                    status
                )
                VALUES
                (
                    :assessment_id,
                    :student_id,
                    :obtained_marks,
                    :status
                )
                RETURNING id
            """),
            {
                "assessment_id": data.assessment_id,
                "student_id": data.student_id,
                "obtained_marks": data.obtained_marks,
                "status": data.status
            }
        ).scalar()

    return {
        "id": new_id,
        "assessment_id": data.assessment_id,
        "student_id": data.student_id,
        "obtained_marks": data.obtained_marks,
        "status": data.status,
        "message": "Marks record created successfully"
    }


@router.get("/")
def list_marks(
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.connect() as conn:

        if user["role"] == "admin":
            rows = conn.execute(
                text("""
                    SELECT
                        marks.id,
                        marks.assessment_id,
                        assessments.title AS assessment_title,
                        marks.student_id,
                        users.name AS student_name,
                        marks.obtained_marks,
                        marks.status
                    FROM marks
                    JOIN assessments
                        ON marks.assessment_id = assessments.id
                    JOIN users
                        ON marks.student_id = users.id
                    ORDER BY marks.id
                """)
            ).mappings().all()

        else:
            rows = conn.execute(
                text("""
                    SELECT
                        marks.id,
                        marks.assessment_id,
                        assessments.title AS assessment_title,
                        marks.student_id,
                        users.name AS student_name,
                        marks.obtained_marks,
                        marks.status
                    FROM marks
                    JOIN assessments
                        ON marks.assessment_id = assessments.id
                    JOIN users
                        ON marks.student_id = users.id
                    JOIN subjects
                        ON assessments.subject_id = subjects.id
                    WHERE subjects.teacher_id = :teacher_id
                    ORDER BY marks.id
                """),
                {"teacher_id": user["id"]}
            ).mappings().all()

    return list(rows)
