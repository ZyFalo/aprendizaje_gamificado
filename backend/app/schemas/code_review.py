"""
Schemas Pydantic para revision de codigo con Gemini.
"""

from pydantic import BaseModel


class CodeReviewRequest(BaseModel):
    """Datos para solicitar revision de codigo."""

    code: str
    language: str


class CodeReviewResponse(BaseModel):
    """Respuesta con la retroalimentacion de Gemini."""

    feedback: str
