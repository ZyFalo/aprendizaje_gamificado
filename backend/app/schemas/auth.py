"""
Schemas Pydantic para autenticacion.

Define los modelos de request/response para registro, login,
perfil de usuario y tokens JWT.
"""

import uuid
from typing import Optional

from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    """Datos requeridos para registrar un nuevo usuario."""

    email: EmailStr
    password: str
    name: str


class LoginRequest(BaseModel):
    """Datos requeridos para iniciar sesion."""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Representacion publica de un usuario."""

    id: uuid.UUID
    email: str
    name: str
    role: str
    current_level_id: uuid.UUID
    total_points: int

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Respuesta de autenticacion con token JWT y datos del usuario."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UpdateProfileRequest(BaseModel):
    """Campos opcionales para actualizar el perfil del usuario."""

    name: Optional[str] = None
    password: Optional[str] = None
