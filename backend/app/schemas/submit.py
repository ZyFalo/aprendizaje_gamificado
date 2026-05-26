"""
Schemas Pydantic para el flujo de submit de retos.
"""

import uuid
from typing import Optional

from pydantic import BaseModel


class SubmitQuizRequest(BaseModel):
    """Body para enviar respuestas de quiz."""

    answers: list[int]


class SubmitCodeCompletionRequest(BaseModel):
    """Body para enviar respuestas de code_completion (blanks)."""

    answers: list[str]


class SubmitFreeCodeRequest(BaseModel):
    """Body para enviar codigo libre."""

    code: str


class QuestionResult(BaseModel):
    """Resultado de una pregunta individual del quiz."""

    question_index: int
    correct: bool


class BlankResult(BaseModel):
    """Resultado de un blank individual de code_completion."""

    blank_index: int
    correct: bool


class NewLevelInfo(BaseModel):
    """Informacion del nuevo nivel alcanzado."""

    id: uuid.UUID
    name: str


class NewBadgeInfo(BaseModel):
    """Informacion de una insignia recien otorgada."""

    id: uuid.UUID
    name: str


class SubmitResponse(BaseModel):
    """
    Respuesta completa del flujo de submit.

    Campos segun PRD 9.11:
    - completed: resultado de este intento
    - previously_completed: si ya fue completado antes
    - first_completion: true solo cuando completed=true Y previously_completed=false
    - points_earned: puntos otorgados (0 si no es first_completion)
    - new_level: solo si el usuario subio de nivel
    - new_badges: insignias otorgadas en este submit
    - feedback: solo para free_code
    - question_results: solo para quiz
    - blank_results: solo para code_completion
    """

    completed: bool
    previously_completed: bool
    first_completion: bool
    points_earned: int
    new_level: Optional[NewLevelInfo] = None
    new_badges: list[NewBadgeInfo] = []
    feedback: Optional[str] = None
    question_results: Optional[list[QuestionResult]] = None
    blank_results: Optional[list[BlankResult]] = None
