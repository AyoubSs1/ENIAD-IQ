"""
backend/routes/auth.py — authentification de démo pour le PFA

  POST /auth/login

Pas de JWT, pas de base de données : deux utilisateurs codés en dur, et un
"token" qui est juste {"email":..., "role":...} encodé en base64. Suffisant
pour la démo PFA — get_current_user_role() dans routes/documents.py décode
ce même format.
"""

import base64
import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from models import UserRole

router = APIRouter(tags=["auth"])

DEMO_USERS = {
    "admin@eniad.ma": {"password": "admin2026", "role": UserRole.ADMIN},
    "prof@eniad.ma":  {"password": "prof2026",  "role": UserRole.PROFESSOR},
}


class LoginRequest(BaseModel):
    email:    str
    password: str
    role:     str


class LoginResponse(BaseModel):
    token: str
    role:  str
    email: str


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest):
    user = DEMO_USERS.get(body.email)
    if not user or user["password"] != body.password or user["role"] != body.role:
        raise HTTPException(401, "Email, mot de passe ou rôle incorrect")

    token = base64.b64encode(
        json.dumps({"email": body.email, "role": user["role"]}).encode("utf-8")
    ).decode("utf-8")

    return LoginResponse(token=token, role=user["role"], email=body.email)
