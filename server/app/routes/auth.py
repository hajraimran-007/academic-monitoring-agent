import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.security import create_access_token, decode_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["Auth"])
bearer = HTTPBearer()


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(data: LoginRequest):
    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT id, name, password_hash, role, is_active, must_change_password "
                 "FROM users WHERE email = :email"),
            {"email": data.email.strip().lower()},
        ).mappings().first()

    if not user or not user["is_active"] or not verify_password(
        data.password, user["password_hash"]
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {
        "access_token": create_access_token(user["id"], user["role"]),
        "token_type": "bearer",
        "name": user["name"],
        "role": user["role"],
        "must_change_password": user["must_change_password"],
    }


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"id": int(payload["sub"]), "role": payload["role"]}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user
def require_role(*allowed_roles):
    def checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in allowed_roles:
            raise HTTPException(status_code=403, detail="Not allowed for your role")
        return current_user
    return checker
