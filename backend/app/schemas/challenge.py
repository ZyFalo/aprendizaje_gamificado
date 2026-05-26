"""
Schemas Pydantic para retos educativos.
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel

from app.models.enums import ChallengeType, Difficulty


class QuestionCreate(BaseModel):
    """Datos para crear una pregunta de quiz."""

    question_text: str
    options: list[str]
    correct_option_index: int
    display_order: int


class QuestionResponse(BaseModel):
    """Representacion publica de una pregunta de quiz."""

    id: uuid.UUID
    question_text: str
    options: list[str]
    correct_option_index: int
    display_order: int

    model_config = {"from_attributes": True}


class ChallengeCreate(BaseModel):
    """
    Datos para crear un reto.

    Campos comunes + campos especificos segun challenge_type:
    - quiz: questions (array anidado)
    - code_completion: code_template, expected_answers, language
    - free_code: instructions, language, gemini_prompt (opcional)
    """

    title: str
    description: str
    category_id: uuid.UUID
    level_id: uuid.UUID
    difficulty: Difficulty
    challenge_type: ChallengeType
    points: int

    # Campos para quiz
    questions: Optional[list[QuestionCreate]] = None

    # Campos para code_completion
    code_template: Optional[str] = None
    expected_answers: Optional[list[str]] = None

    # Campos para free_code
    instructions: Optional[str] = None
    gemini_prompt: Optional[str] = None

    # Compartido por code_completion y free_code
    language: Optional[str] = None


class ChallengeUpdate(BaseModel):
    """
    Datos para actualizar un reto (todos opcionales excepto logica de tipo).
    """

    title: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    level_id: Optional[uuid.UUID] = None
    difficulty: Optional[Difficulty] = None
    challenge_type: Optional[ChallengeType] = None
    points: Optional[int] = None

    # Campos para quiz
    questions: Optional[list[QuestionCreate]] = None

    # Campos para code_completion
    code_template: Optional[str] = None
    expected_answers: Optional[list[str]] = None

    # Campos para free_code
    instructions: Optional[str] = None
    gemini_prompt: Optional[str] = None

    # Compartido
    language: Optional[str] = None


class ChallengeResponse(BaseModel):
    """Representacion publica de un reto en listados."""

    id: uuid.UUID
    title: str
    description: str
    category_id: uuid.UUID
    level_id: uuid.UUID
    difficulty: str
    challenge_type: str
    points: int
    is_active: bool
    created_by: uuid.UUID
    created_at: datetime
    locked: bool = False
    completed: bool = False
    level_name: Optional[str] = None
    level_display_order: Optional[int] = None
    category_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ChallengeDetailResponse(ChallengeResponse):
    """
    Representacion detallada de un reto (con datos especificos por tipo).
    """

    # Quiz
    questions: Optional[list[QuestionResponse]] = None

    # Code completion
    code_template: Optional[str] = None
    expected_answers: Optional[list[str]] = None

    # Free code
    instructions: Optional[str] = None
    gemini_prompt: Optional[str] = None

    # Compartido
    language: Optional[str] = None
