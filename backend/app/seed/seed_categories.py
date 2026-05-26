"""
Seed de categorias — crea las 4 categorias iniciales del PRD 12.3.

Usa INSERT ... ON CONFLICT(name) DO NOTHING para idempotencia.
"""

import uuid

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.category import Category

# Datos de categorias segun PRD 12.3
CATEGORIES_DATA = [
    {
        "id": uuid.uuid4(),
        "name": "HTML",
        "description": "Lenguaje de marcado para estructurar paginas web.",
        "color_hex": "#E34F26",
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "CSS",
        "description": "Hojas de estilo para disenar la presentacion de paginas web.",
        "color_hex": "#1572B6",
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "JavaScript",
        "description": "Lenguaje de programacion para interactividad en la web.",
        "color_hex": "#F7DF1E",
        "is_active": True,
    },
    {
        "id": uuid.uuid4(),
        "name": "Python",
        "description": "Lenguaje de programacion versatil y facil de aprender.",
        "color_hex": "#3776AB",
        "is_active": True,
    },
]


def seed_categories(db: Session) -> None:
    """Insertar las 4 categorias iniciales. ON CONFLICT DO NOTHING."""
    for cat_data in CATEGORIES_DATA:
        stmt = (
            pg_insert(Category)
            .values(**cat_data)
            .on_conflict_do_nothing(index_elements=["name"])
        )
        db.execute(stmt)

    db.commit()
    print("  [seed_categories] Categorias insertadas correctamente.")
