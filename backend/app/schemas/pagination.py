"""
Schemas y helper de paginacion reutilizable.

Provee PaginatedResponse generico y la funcion paginate() que aplica
offset/limit a un query SQLAlchemy y retorna el dict paginado.
"""

import math
from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Query


class PaginatedResponse(BaseModel):
    """Respuesta paginada generica."""

    items: list[Any]
    total: int
    page: int
    per_page: int
    total_pages: int


def paginate(query: Query, page: int = 1, per_page: int = 20) -> dict:
    """
    Aplica paginacion a un query SQLAlchemy.

    Args:
        query: Query SQLAlchemy sin paginar.
        page: Numero de pagina (minimo 1).
        per_page: Elementos por pagina (maximo 50).

    Returns:
        Dict con items, total, page, per_page, total_pages.
    """
    # Validar y ajustar parametros
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 1
    if per_page > 50:
        per_page = 50

    total = query.count()
    total_pages = math.ceil(total / per_page) if total > 0 else 0

    items = query.offset((page - 1) * per_page).limit(per_page).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }
