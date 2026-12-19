
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"]
)


class NotificationCreate(BaseModel):
    student_id: int
    recipient_type: Literal["guardian", "teacher"]
    recipient_id: int
    type: Literal["attendance", "marks", "assignment", "fee"]
    channel: Literal["email", "whatsapp"]
    message: str
    status: Literal["pending", "sent", "failed"] = "pending"


@router.post("/")
def create_notification(
    data: NotificationCreate,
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
            raise HTTPException(404, "Student not found")

        if data.recipient_type == "guardian":
            recipient = conn.execute(
                text("""
                    SELECT id FROM guardians
                    WHERE id = :recipient_id
                    AND student_id = :student_id
                """),
                {
                    "recipient_id": data.recipient_id,
                    "student_id": data.student_id
                }
            ).first()
        else:
            recipient = conn.execute(
                text("""
                    SELECT id FROM users
                    WHERE id = :recipient_id
                    AND role = 'teacher'
                """),
                {"recipient_id": data.recipient_id}
            ).first()

        if not recipient:
            raise HTTPException(404, "Recipient not found")

        new_id = conn.execute(
            text("""
                INSERT INTO notifications
                (student_id, recipient_type, recipient_id,
                 type, channel, message, status, created_at)
                VALUES
                (:student_id, :recipient_type, :recipient_id,
                 :type, :channel, :message, :status, CURRENT_TIMESTAMP)
                RETURNING id
            """),
            data.model_dump()
        ).scalar()

    return {
        "id": new_id,
        "message": "Notification created successfully"
    }


@router.get("/")
def list_notifications(
    user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT *
                FROM notifications
                ORDER BY id
            """)
        ).mappings().all()

    return list(rows)
