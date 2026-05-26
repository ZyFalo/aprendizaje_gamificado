"""
Seed de niveles — crea los 5 niveles iniciales del PRD 12.2.

Usa INSERT ... ON CONFLICT(name) DO NOTHING para idempotencia.
"""

import uuid

from sqlalchemy import insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.level import Level

# Datos de niveles segun PRD 12.2
LEVELS_DATA = [
    {
        "id": uuid.uuid4(),
        "name": "Novato",
        "description": "Nivel inicial para nuevos estudiantes.",
        "display_order": 1,
        "min_points": 0,
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "Aprendiz",
        "description": "Has comenzado tu camino de aprendizaje.",
        "display_order": 2,
        "min_points": 50,
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "Intermedio",
        "description": "Dominas los conceptos basicos.",
        "display_order": 3,
        "min_points": 150,
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "Avanzado",
        "description": "Tienes un conocimiento solido de programacion.",
        "display_order": 4,
        "min_points": 350,
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "Experto",
        "description": "Eres un maestro de la programacion.",
        "display_order": 5,
        "min_points": 600,
        "is_active": True,
    },
]


def seed_levels(db: Session) -> None:
    """Insertar los 5 niveles iniciales. ON CONFLICT DO NOTHING."""
    for level_data in LEVELS_DATA:
        stmt = (
            pg_insert(Level)
            .values(**level_data)
            .on_conflict_do_nothing(index_elements=["display_order"])
        )
        db.execute(stmt)

    db.commit()
    print("  [seed_levels] Niveles insertados correctamente.")
