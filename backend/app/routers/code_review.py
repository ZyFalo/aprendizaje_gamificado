"""
Router de revision de codigo — endpoint independiente con Gemini.

Endpoints:
- POST /api/code-review (Auth): enviar codigo para revision
"""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import Level, User
from app.schemas.code_review import CodeReviewRequest, CodeReviewResponse
from app.services.code_review_service import review_code

router = APIRouter()


@router.post("", response_model=CodeReviewResponse)
async def submit_code_review(
    body: CodeReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Enviar codigo para revision por Gemini.

    Valida >= 10 chars no-whitespace. No persiste.
    """
    # Validar >= 10 chars no-whitespace
    non_whitespace = re.sub(r"\s", "", body.code)
    if len(non_whitespace) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El codigo debe contener al menos 10 caracteres no-whitespace",
        )

    # Obtener nivel del usuario para el prompt
    user_level = db.query(Level).filter(Level.id == current_user.current_level_id).first()
    level_name = user_level.name if user_level else "Novato"

    feedback = await review_code(
        code=body.code,
        language=body.language,
        user_level_name=level_name,
        instructions=None,  # Revision libre
    )

    return CodeReviewResponse(feedback=feedback)
