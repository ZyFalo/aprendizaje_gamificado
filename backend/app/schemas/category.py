"""
Schemas Pydantic para categorias.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CategoryCreate(BaseModel):
    """Datos para crear una categoria."""

    name: str
    description: Optional[str] = None
    color_hex: str


class CategoryUpdate(BaseModel):
    """Datos para actualizar una categoria (todos opcionales)."""

    name: Optional[str] = None
    description: Optional[str] = None
    color_hex: Optional[str] = None


class CategoryResponse(BaseModel):
    """Representacion publica de una categoria."""

    id: uuid.UUID
    name: str
    description: Optional[str] = None
    color_hex: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
