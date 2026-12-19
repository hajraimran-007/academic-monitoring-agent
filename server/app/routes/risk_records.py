
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(
    prefix="/risk-records",
    tags=["Risk Records"]
)


class RiskRecordCreate(BaseModel):
    student_id: int
    risk_level: Literal["low", "medium", "high"]
    reasons: str | None = None


@router.post("/")
def create_risk_record(
    data: RiskRecordCreate,
    user: dict = Depends(require_role("admin"))
):
    with engine.begin() as conn:
        student = conn.execute(
            text("""
                SELECT id FROM users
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

        new_id = conn.execute(
            text("""
                INSERT INTO risk_records
                (student_id, risk_level, reasons, calculated_on)
                VALUES
                (:student_id, :risk_level, :reasons, CURRENT_TIMESTAMP)
                RETURNING id
            """),
            {
                "student_id": data.student_id,
                "risk_level": data.risk_level,
                "reasons": data.reasons
            }
        ).scalar()

    return {
        "id": new_id,
        "message": "Risk record created successfully"
    }


@router.get("/")
def list_risk_records(
    user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    risk_records.*,
                    users.name AS student_name
                FROM risk_records
                JOIN users
                    ON risk_records.student_id = users.id
                ORDER BY risk_records.id
            """)
        ).mappings().all()

    return list(rows)
