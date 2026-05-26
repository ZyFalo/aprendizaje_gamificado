"""
Router de autenticacion.

Endpoints publicos:
- POST /register — Registro de nuevos usuarios (estudiantes)
- POST /login — Inicio de sesion con email y contrasena

Endpoints protegidos:
- GET /me — Obtener perfil del usuario autenticado
- PATCH /me — Actualizar perfil del usuario autenticado
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """
    Registra un nuevo usuario como estudiante.

    Retorna el token JWT y los datos del usuario creado.
    """
    user = auth_service.register(
        db=db,
        email=body.email,
        password=body.password,
        name=body.name,
    )
    token = auth_service.generate_token(user)

    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    """
    Inicia sesion con email y contrasena.

    Retorna el token JWT y los datos del usuario autenticado.
    """
    user = auth_service.login(
        db=db,
        email=body.email,
        password=body.password,
    )
    token = auth_service.generate_token(user)

    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Retorna el perfil del usuario autenticado.
    """
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    body: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Actualiza el perfil del usuario autenticado.

    Campos opcionales: name, password.
    """
    updated_user = auth_service.update_profile(
        db=db,
        user=current_user,
        name=body.name,
        password=body.password,
    )
    return UserResponse.model_validate(updated_user)
