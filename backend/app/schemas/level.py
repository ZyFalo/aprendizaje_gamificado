"""
Schemas Pydantic para niveles.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class LevelCreate(BaseModel):
    """Datos para crear un nivel."""

    name: str
    description: Optional[str] = None
    display_order: Optional[int] = None
    min_points: int


class LevelUpdate(BaseModel):
    """Datos para actualizar un nivel (todos opcionales)."""

    name: Optional[str] = None
    description: Optional[str] = None
    display_order: Optional[int] = None
    min_points: Optional[int] = None


class LevelResponse(BaseModel):
    """Representacion publica de un nivel."""

    id: uuid.UUID
    name: str
    description: Optional[str] = None
    display_order: int
    min_points: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class LevelReorderRequest(BaseModel):
    """Body para reordenar niveles en batch."""

    order: list[uuid.UUID]
