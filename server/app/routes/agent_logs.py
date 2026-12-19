
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from sqlalchemy import text

from app.database import engine
from app.routes.auth import get_current_user, require_role


router = APIRouter(prefix="/agent-logs", tags=["Agent Logs"])


class AgentLogCreate(BaseModel):
    request_text: str
    tool_used: str | None = None
    result: str | None = None


@router.post("/")
def create_agent_log(
    data: AgentLogCreate,
    current_user: dict = Depends(get_current_user)
):
    with engine.begin() as conn:
        result = conn.execute(
            text("""
                INSERT INTO agent_logs
                (user_id, request_text, tool_used, result, created_at)
                VALUES (
                    :user_id,
                    :request_text,
                    :tool_used,
                    :result,
                    CURRENT_TIMESTAMP
                )
                RETURNING id, user_id, request_text,
                          tool_used, result, created_at
            """),
            {
                "user_id": current_user["id"],
                "request_text": data.request_text,
                "tool_used": data.tool_used,
                "result": data.result
            }
        ).mappings().first()

    return {
        "message": "Agent log created successfully",
        "agent_log": dict(result)
    }


@router.get("/")
def get_agent_logs(
    current_user: dict = Depends(require_role("admin"))
):
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT al.id, al.user_id, u.name AS user_name,
                       al.request_text, al.tool_used,
                       al.result, al.created_at
                FROM agent_logs al
                LEFT JOIN users u ON al.user_id = u.id
                ORDER BY al.created_at DESC
            """)
        ).mappings().all()

    return [dict(row) for row in result]
