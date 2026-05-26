"""
Middleware JWT de autenticacion y autorizacion por roles.

Provee dependencies de FastAPI reutilizables:
- get_current_user: extrae y valida el token JWT, retorna el User
- get_current_student: alias de get_current_user (cualquier rol autenticado)
- get_current_teacher: requiere role teacher o admin
- get_current_admin: requiere role admin
"""

import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.services.auth_service import decode_token

# Esquema OAuth2 con URL del endpoint de login
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
    auto_error=False,
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency que extrae el usuario autenticado del token JWT.

    - Decodifica el token JWT del header Authorization Bearer.
    - Busca el usuario por ID (sub) en la base de datos.
    - Verifica que la cuenta este activa.
    - Retorna el objeto User.
    """
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(token)

    user_id_str = payload.get("sub")
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cuenta desactivada",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


# Alias: cualquier usuario autenticado califica como "estudiante" por herencia
get_current_student = get_current_user


async def get_current_teacher(
    user: User = Depends(get_current_user),
) -> User:
    """
    Dependency que verifica que el usuario tiene rol teacher o admin.

    Herencia de roles: DOC incluye DOC + ADM.
    """
    if user.role not in [UserRole.teacher, UserRole.admin]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permisos insuficientes",
        )
    return user


async def get_current_admin(
    user: User = Depends(get_current_user),
) -> User:
    """
    Dependency que verifica que el usuario tiene rol admin.

    Solo usuarios con role=admin pueden acceder.
    """
    if user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permisos insuficientes",
        )
    return user
