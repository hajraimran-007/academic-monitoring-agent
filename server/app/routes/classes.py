from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import get_current_user, require_role

router = APIRouter(prefix="/classes", tags=["Classes"])


class ClassCreate(BaseModel):
    name: str
    section: str | None = None


@router.post("/")
def create_class(data: ClassCreate, user: dict = Depends(require_role("admin"))):
    with engine.begin() as conn:
        new_id = conn.execute(
            text("INSERT INTO classes (name, section) VALUES (:name, :section) RETURNING id"),
            {"name": data.name.strip(), "section": data.section},
        ).scalar()
    return {"id": new_id, "name": data.name, "section": data.section}


@router.get("/")
def list_classes(user: dict = Depends(get_current_user)):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, name, section FROM classes ORDER BY id")
        ).mappings().all()
    return list(rows)