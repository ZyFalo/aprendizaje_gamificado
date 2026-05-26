"""
Schemas Pydantic para progreso del estudiante.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.badge import BadgeResponse
from app.schemas.level import LevelResponse


class CategoryProgress(BaseModel):
    """Progreso por categoria."""

    category_id: uuid.UUID
    category_name: str
    completed_count: int
    total_count: int


class ProgressResponse(BaseModel):
    """Progreso completo del estudiante."""

    total_points: int
    level: LevelResponse
    next_level: Optional[LevelResponse] = None
    progress_percentage: int
    completions_by_category: list[CategoryProgress]
    badges: list[BadgeResponse]


class CompletionResponse(BaseModel):
    """Registro de un reto completado."""

    challenge_id: uuid.UUID
    title: str
    category: str
    difficulty: str
    points_earned: int
    completed_at: datetime

    model_config = {"from_attributes": True}
