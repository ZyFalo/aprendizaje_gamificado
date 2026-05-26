"""
Schemas Pydantic para usuarios (extiende auth.UserResponse).
"""

from typing import Optional

from pydantic import BaseModel, EmailStr

from app.schemas.auth import UserResponse


class UserListResponse(UserResponse):
    """
    Representacion enriquecida de un usuario para listados.

    Incluye campos calculados via JOINs para evitar N+1.
    """

    level_name: Optional[str] = None
    completions_count: int = 0


class CreateTeacherRequest(BaseModel):
    """Datos para crear una cuenta de docente."""

    email: EmailStr
    password: str
    name: str
