"""
Schemas Pydantic para insignias y reglas de insignias.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.enums import BadgeType, RuleType


class BadgeCreate(BaseModel):
    """Datos para crear una insignia."""

    name: str
    description: str
    image_url: Optional[str] = None
    badge_type: BadgeType


class BadgeUpdate(BaseModel):
    """Datos para actualizar una insignia (todos opcionales)."""

    name: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    badge_type: Optional[BadgeType] = None


class BadgeResponse(BaseModel):
    """Representacion publica de una insignia."""

    id: uuid.UUID
    name: str
    description: str
    image_url: Optional[str] = None
    badge_type: str
    is_active: bool
    created_at: datetime
    hint: Optional[str] = None

    model_config = {"from_attributes": True}


class BadgeRuleCreate(BaseModel):
    """Datos para crear una regla de insignia."""

    rule_type: RuleType
    level_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    threshold: int


class BadgeRuleUpdate(BaseModel):
    """Datos para actualizar una regla de insignia (todos opcionales)."""

    rule_type: Optional[RuleType] = None
    level_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    threshold: Optional[int] = None


class BadgeRuleResponse(BaseModel):
    """Representacion publica de una regla de insignia."""

    id: uuid.UUID
    badge_id: uuid.UUID
    rule_type: str
    level_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    threshold: int

    model_config = {"from_attributes": True}
