"""
Seed del administrador — crea el superusuario inicial.

Lee ADMIN_EMAIL y ADMIN_PASSWORD desde las variables de entorno (via settings).
Hashea la contrasena con bcrypt directo.
Asigna current_level_id al nivel con min_points=0 (Novato).
Usa INSERT ... ON CONFLICT(email) DO NOTHING para idempotencia.
"""

import uuid

import bcrypt
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import UserRole
from app.models.level import Level
from app.models.user import User


def seed_admin(db: Session) -> None:
    """Crear el superusuario administrador. ON CONFLICT DO NOTHING."""
    # Buscar el nivel Novato (min_points=0)
    novato = db.query(Level).filter(Level.min_points == 0).first()
    if novato is None:
        print("  [seed_admin] ERROR: No se encontro el nivel con min_points=0.")
        print("  [seed_admin] Ejecuta seed_levels primero.")
        return

    # Hashear la contrasena del admin
    password_hash = bcrypt.hashpw(settings.ADMIN_PASSWORD.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    admin_data = {
        "id": uuid.uuid4(),
        "email": settings.ADMIN_EMAIL,
        "password_hash": password_hash,
        "name": "Administrador",
        "role": UserRole.admin,
        "current_level_id": novato.id,
        "total_points": 0,
        "is_active": True,
    }

    stmt = (
        pg_insert(User)
        .values(**admin_data)
        .on_conflict_do_nothing(index_elements=["email"])
    )
    db.execute(stmt)
    db.commit()
    print(f"  [seed_admin] Admin creado con email: {settings.ADMIN_EMAIL}")
