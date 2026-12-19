
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(prefix="/guardians", tags=["Guardians"])


class GuardianCreate(BaseModel):
    student_id: int
    name: str
    relation: str | None = None
    phone: str | None = None
    email: str | None = None
    whatsapp_consent: bool = False


@router.post("/")
def create_guardian(
    data: GuardianCreate,
    user: dict = Depends(require_role("admin"))
):
    with engine.begin() as conn:

        student = conn.execute(
            text("""
                SELECT id
                FROM users
                WHERE id = :student_id AND role = 'student'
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
                INSERT INTO guardians
                (student_id, name, relation, phone, email, whatsapp_consent)
                VALUES
                (:student_id, :name, :relation, :phone, :email, :whatsapp_consent)
                RETURNING id
            """),
            {
                "student_id": data.student_id,
                "name": data.name.strip(),
                "relation": data.relation,
                "phone": data.phone,
                "email": data.email,
                "whatsapp_consent": data.whatsapp_consent
            }
        ).scalar()

    return {
        "id": new_id,
        "student_id": data.student_id,
        "name": data.name,
        "message": "Guardian registered successfully"
    }


@router.get("/")
def list_guardians(
    user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    guardians.id,
                    guardians.student_id,
                    users.name AS student_name,
                    guardians.name AS guardian_name,
                    guardians.relation,
                    guardians.phone,
                    guardians.email,
                    guardians.whatsapp_consent
                FROM guardians
                JOIN users ON guardians.student_id = users.id
                ORDER BY guardians.id
            """)
        ).mappings().all()

    return list(rows)
