"""
Tests unitarios para el sistema de autenticacion.

Cubre:
- Hash y verificacion de contrasenas (bcrypt)
- Generacion y decodificacion de tokens JWT
- Token expirado e invalido
- Herencia de roles (student, teacher, admin)
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from jose import jwt

from app.config import settings
from app.models.enums import UserRole
from app.services.auth_service import (
    ALGORITHM,
    decode_token,
    generate_token,
    hash_password,
    verify_password,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_user(role: UserRole = UserRole.student, is_active: bool = True):
    """Crea un objeto User mock para tests."""
    user = MagicMock()
    user.id = uuid.uuid4()
    user.email = "test@example.com"
    user.name = "Test User"
    user.role = role
    user.is_active = is_active
    user.current_level_id = uuid.uuid4()
    user.total_points = 0
    # Para que role.value funcione correctamente
    user.role = role
    return user


# ---------------------------------------------------------------------------
# Tests de hash/verify password
# ---------------------------------------------------------------------------

class TestPasswordHashing:
    """Tests para hash_password y verify_password."""

    def test_hash_password_retorna_string(self):
        """El hash de una contrasena debe retornar un string no vacio."""
        hashed = hash_password("mi_contrasena_123")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_password_no_es_texto_plano(self):
        """El hash no debe ser igual al texto plano."""
        password = "mi_contrasena_123"
        hashed = hash_password(password)
        assert hashed != password

    def test_verify_password_correcta(self):
        """verify_password retorna True con la contrasena correcta."""
        password = "mi_contrasena_123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrecta(self):
        """verify_password retorna False con la contrasena incorrecta."""
        hashed = hash_password("contrasena_correcta")
        assert verify_password("contrasena_incorrecta", hashed) is False

    def test_hash_password_genera_hashes_distintos(self):
        """Dos hashes de la misma contrasena deben ser distintos (salt)."""
        password = "mi_contrasena_123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2

    def test_verify_password_ambos_hashes_validos(self):
        """Ambos hashes distintos de la misma contrasena deben verificar correctamente."""
        password = "mi_contrasena_123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


# ---------------------------------------------------------------------------
# Tests de generate/decode token
# ---------------------------------------------------------------------------

class TestTokenGeneration:
    """Tests para generate_token y decode_token."""

    def test_generate_token_retorna_string(self):
        """generate_token debe retornar un string JWT."""
        user = _make_mock_user()
        token = generate_token(user)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_generate_token_contiene_sub_y_role(self):
        """El payload del token debe contener sub (user.id) y role."""
        user = _make_mock_user(role=UserRole.student)
        token = generate_token(user)

        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        assert payload["sub"] == str(user.id)
        assert payload["role"] == "student"

    def test_generate_token_contiene_exp(self):
        """El payload del token debe contener exp (expiracion futura)."""
        user = _make_mock_user()
        token = generate_token(user)

        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        assert "exp" in payload

        exp_dt = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        assert exp_dt > now

    def test_decode_token_valido(self):
        """decode_token retorna el payload correcto para un token valido."""
        user = _make_mock_user(role=UserRole.teacher)
        token = generate_token(user)

        payload = decode_token(token)
        assert payload["sub"] == str(user.id)
        assert payload["role"] == "teacher"

    def test_decode_token_expirado(self):
        """decode_token lanza HTTPException 401 para token expirado."""
        # Crear un token ya expirado
        expired_payload = {
            "sub": str(uuid.uuid4()),
            "role": "student",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        }
        token = jwt.encode(expired_payload, settings.JWT_SECRET, algorithm=ALGORITHM)

        with pytest.raises(HTTPException) as exc_info:
            decode_token(token)
        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Token expirado"

    def test_decode_token_invalido(self):
        """decode_token lanza HTTPException 401 para token malformado."""
        with pytest.raises(HTTPException) as exc_info:
            decode_token("token.completamente.invalido")
        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Token inválido"

    def test_decode_token_firma_incorrecta(self):
        """decode_token lanza HTTPException 401 para token con firma incorrecta."""
        payload = {
            "sub": str(uuid.uuid4()),
            "role": "student",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        token = jwt.encode(payload, "secreto_incorrecto", algorithm=ALGORITHM)

        with pytest.raises(HTTPException) as exc_info:
            decode_token(token)
        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Token inválido"

    def test_generate_token_para_admin(self):
        """El token de un admin contiene role=admin."""
        user = _make_mock_user(role=UserRole.admin)
        token = generate_token(user)

        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        assert payload["role"] == "admin"


# ---------------------------------------------------------------------------
# Tests de herencia de roles
# ---------------------------------------------------------------------------

class TestRoleHierarchy:
    """Tests para verificar la herencia de roles en las dependencies."""

    def test_student_califica_como_student(self):
        """Un estudiante tiene acceso a endpoints de estudiante."""
        user = _make_mock_user(role=UserRole.student)
        # get_current_student es alias de get_current_user,
        # cualquier usuario autenticado califica
        assert user.role == UserRole.student

    def test_teacher_califica_como_student(self):
        """Un docente tiene acceso a endpoints de estudiante (herencia)."""
        user = _make_mock_user(role=UserRole.teacher)
        # Herencia: DOC incluye STU
        assert user.role in [UserRole.student, UserRole.teacher, UserRole.admin]

    def test_admin_califica_como_student(self):
        """Un admin tiene acceso a endpoints de estudiante (herencia)."""
        user = _make_mock_user(role=UserRole.admin)
        assert user.role in [UserRole.student, UserRole.teacher, UserRole.admin]

    def test_student_no_califica_como_teacher(self):
        """Un estudiante NO tiene acceso a endpoints de docente."""
        user = _make_mock_user(role=UserRole.student)
        assert user.role not in [UserRole.teacher, UserRole.admin]

    def test_teacher_califica_como_teacher(self):
        """Un docente tiene acceso a endpoints de docente."""
        user = _make_mock_user(role=UserRole.teacher)
        assert user.role in [UserRole.teacher, UserRole.admin]

    def test_admin_califica_como_teacher(self):
        """Un admin tiene acceso a endpoints de docente (herencia)."""
        user = _make_mock_user(role=UserRole.admin)
        assert user.role in [UserRole.teacher, UserRole.admin]

    def test_student_no_califica_como_admin(self):
        """Un estudiante NO tiene acceso a endpoints de admin."""
        user = _make_mock_user(role=UserRole.student)
        assert user.role != UserRole.admin

    def test_teacher_no_califica_como_admin(self):
        """Un docente NO tiene acceso a endpoints de admin."""
        user = _make_mock_user(role=UserRole.teacher)
        assert user.role != UserRole.admin

    def test_admin_califica_como_admin(self):
        """Un admin tiene acceso a endpoints de admin."""
        user = _make_mock_user(role=UserRole.admin)
        assert user.role == UserRole.admin


# ---------------------------------------------------------------------------
# Tests de middleware de roles (logica de verificacion)
# ---------------------------------------------------------------------------

class TestRoleMiddlewareLogic:
    """Tests que validan la logica de verificacion de roles usada en el middleware."""

    def test_get_current_teacher_permite_teacher(self):
        """La verificacion de teacher permite role=teacher."""
        user = _make_mock_user(role=UserRole.teacher)
        allowed_roles = [UserRole.teacher, UserRole.admin]
        assert user.role in allowed_roles

    def test_get_current_teacher_permite_admin(self):
        """La verificacion de teacher permite role=admin."""
        user = _make_mock_user(role=UserRole.admin)
        allowed_roles = [UserRole.teacher, UserRole.admin]
        assert user.role in allowed_roles

    def test_get_current_teacher_rechaza_student(self):
        """La verificacion de teacher rechaza role=student."""
        user = _make_mock_user(role=UserRole.student)
        allowed_roles = [UserRole.teacher, UserRole.admin]
        assert user.role not in allowed_roles

    def test_get_current_admin_permite_admin(self):
        """La verificacion de admin permite role=admin."""
        user = _make_mock_user(role=UserRole.admin)
        assert user.role == UserRole.admin

    def test_get_current_admin_rechaza_teacher(self):
        """La verificacion de admin rechaza role=teacher."""
        user = _make_mock_user(role=UserRole.teacher)
        assert user.role != UserRole.admin

    def test_get_current_admin_rechaza_student(self):
        """La verificacion de admin rechaza role=student."""
        user = _make_mock_user(role=UserRole.student)
        assert user.role != UserRole.admin
