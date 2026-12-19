
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(prefix="/fees", tags=["Fees"])


class FeeCreate(BaseModel):
    student_id: int
    amount: float = Field(gt=0)
    due_date: date
    paid_date: date | None = None
    status: str = "unpaid"


@router.post("/")
def create_fee(
    data: FeeCreate,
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
                INSERT INTO fees
                (student_id, amount, due_date, paid_date, status)
                VALUES
                (:student_id, :amount, :due_date, :paid_date, :status)
                RETURNING id
            """),
            {
                "student_id": data.student_id,
                "amount": data.amount,
                "due_date": data.due_date,
                "paid_date": data.paid_date,
                "status": data.status
            }
        ).scalar()

    return {
        "id": new_id,
        "message": "Fee record created successfully"
    }


@router.get("/")
def list_fees(
    user: dict = Depends(require_role("admin", "student"))
):
    with engine.connect() as conn:
        if user["role"] == "admin":
            rows = conn.execute(
                text("""
                    SELECT fees.*, users.name AS student_name
                    FROM fees
                    JOIN users ON fees.student_id = users.id
                    ORDER BY fees.id
                """)
            ).mappings().all()
        else:
            rows = conn.execute(
                text("""
                    SELECT fees.*, users.name AS student_name
                    FROM fees
                    JOIN users ON fees.student_id = users.id
                    WHERE fees.student_id = :student_id
                    ORDER BY fees.id
                """),
                {"student_id": user["id"]}
            ).mappings().all()

    return list(rows)
