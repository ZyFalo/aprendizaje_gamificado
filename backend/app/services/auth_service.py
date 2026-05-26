"""
Servicio de autenticacion.

Contiene la logica de negocio para registro, login, generacion/verificacion
de tokens JWT y gestion de contrasenas con bcrypt.
"""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from jose import ExpiredSignatureError, JWTError, jwt
import bcrypt
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import UserRole
from app.models.level import Level
from app.models.user import User

# Algoritmo de firma JWT
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Genera un hash bcrypt de la contrasena en texto plano."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica una contrasena en texto plano contra su hash bcrypt."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def generate_token(user: User) -> str:
    """
    Genera un token JWT para el usuario.

    El payload contiene:
    - sub: ID del usuario como string UUID
    - role: valor del enum del rol del usuario
    - exp: timestamp de expiracion (ahora + JWT_EXPIRATION_MINUTES)
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)

    payload = {
        "sub": str(user.id),
        "role": user.role.value,
        "exp": expire,
    }

    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)
    return token


def decode_token(token: str) -> dict:
    """
    Decodifica y valida un token JWT.

    Retorna el payload decodificado.
    Lanza HTTPException 401 si el token es invalido o ha expirado.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )


def register(db: Session, email: str, password: str, name: str) -> User:
    """
    Registra un nuevo usuario como estudiante.

    - Verifica que el email no este duplicado (400).
    - Hashea la contrasena con bcrypt.
    - Asigna el nivel inicial (min_points=0).
    - Crea el usuario con role=student.
    """
    # Verificar email duplicado
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado",
        )

    # Hashear contrasena
    hashed = hash_password(password)

    # Buscar nivel inicial (min_points=0)
    initial_level = (
        db.query(Level)
        .filter(Level.min_points == 0)
        .order_by(Level.display_order)
        .first()
    )

    if not initial_level:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se encontró un nivel inicial. Ejecute el seed primero.",
        )

    # Crear usuario
    user = User(
        email=email,
        password_hash=hashed,
        name=name,
        role=UserRole.student,
        current_level_id=initial_level.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def login(db: Session, email: str, password: str) -> User:
    """
    Autentica un usuario por email y contrasena.

    - Busca el usuario por email.
    - Verifica que la cuenta este activa (401 "Cuenta desactivada").
    - Verifica la contrasena (401 "Credenciales inválidas").
    """
    user = db.query(User).filter(User.email == email).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cuenta desactivada",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def update_profile(
    db: Session,
    user: User,
    name: str | None = None,
    password: str | None = None,
) -> User:
    """
    Actualiza el perfil del usuario autenticado.

    - Si se proporciona name, actualiza el nombre.
    - Si se proporciona password, hashea y actualiza password_hash.
    """
    if name is not None:
        user.name = name

    if password is not None:
        user.password_hash = hash_password(password)

    db.commit()
    db.refresh(user)

    return user
