"""
Servicio de submit de retos — flujo completo segun PRD 9.11.

Implementa los 6 pasos del submit:
1. Validar reto activo
2. Validar nivel (403)
3. Validar respuesta por tipo (quiz/code_completion/free_code)
4. INSERT ON CONFLICT DO NOTHING + rowcount
5. Si first_completion: sumar puntos + recalcular nivel + badge_engine
6. Retornar response completo
"""

import re
import uuid
from typing import Union

from fastapi import HTTPException, status
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import (
    Challenge,
    ChallengeCompletion,
    CodeCompletionDetail,
    FreeCodeDetail,
    Level,
    QuizDetail,
    QuizQuestion,
    User,
)
from app.models.enums import ChallengeType
from app.schemas.submit import (
    BlankResult,
    NewBadgeInfo,
    NewLevelInfo,
    QuestionResult,
    SubmitCodeCompletionRequest,
    SubmitFreeCodeRequest,
    SubmitQuizRequest,
    SubmitResponse,
)
from app.services.badge_engine import evaluate as badge_evaluate
from app.services.gamification_service import recalculate_level


async def submit(
    db: Session,
    user: User,
    challenge_id: uuid.UUID,
    body: Union[SubmitQuizRequest, SubmitCodeCompletionRequest, SubmitFreeCodeRequest],
) -> SubmitResponse:
    """
    Flujo completo de submit de un reto.

    Sigue los 6 pasos del PRD 9.11.
    """
    # --- Paso 1: Validar que el reto existe y esta activo ---
    challenge = (
        db.query(Challenge)
        .filter(Challenge.id == challenge_id, Challenge.is_active == True)
        .first()
    )
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reto no encontrado o inactivo",
        )

    # --- Paso 2: Validar nivel suficiente ---
    challenge_level = db.query(Level).filter(Level.id == challenge.level_id).first()
    user_level = db.query(Level).filter(Level.id == user.current_level_id).first()

    if challenge_level and user_level:
        if challenge_level.display_order > user_level.display_order:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes el nivel suficiente para este reto.",
            )

    # --- Paso 3: Validar respuesta segun tipo ---
    completed = False
    feedback = None
    question_results = None
    blank_results = None

    if challenge.challenge_type == ChallengeType.quiz:
        completed, question_results = _validate_quiz(db, challenge, body)

    elif challenge.challenge_type == ChallengeType.code_completion:
        completed, blank_results = _validate_code_completion(db, challenge, body)

    elif challenge.challenge_type == ChallengeType.free_code:
        completed, feedback = await _validate_free_code(db, challenge, body, user_level, user)

    # --- Paso 4: INSERT ON CONFLICT DO NOTHING + rowcount ---
    first_completion = False
    previously_completed = False
    points_earned = 0
    new_level = None
    new_badges = []

    if completed:
        stmt = (
            pg_insert(ChallengeCompletion)
            .values(
                user_id=user.id,
                challenge_id=challenge.id,
                points_earned=challenge.points,
            )
            .on_conflict_do_nothing(
                index_elements=["user_id", "challenge_id"],
            )
        )
        result = db.execute(stmt)

        if result.rowcount == 1:
            # Primera completion
            first_completion = True
            previously_completed = False
            points_earned = challenge.points

            # --- Paso 5: sumar puntos + recalcular nivel + badge_engine ---
            user.total_points += challenge.points
            db.flush()

            level_result = recalculate_level(db, user)
            if level_result is not None:
                new_level = NewLevelInfo(id=level_result.id, name=level_result.name)

            awarded = badge_evaluate(db, user)
            new_badges = [
                NewBadgeInfo(id=b.id, name=b.name) for b in awarded
            ]

            db.commit()
            db.refresh(user)
        else:
            # Ya completado previamente
            previously_completed = True
            first_completion = False
            points_earned = 0
    else:
        # El intento fallo, verificar si ya fue completado antes
        existing = (
            db.query(ChallengeCompletion)
            .filter(
                ChallengeCompletion.user_id == user.id,
                ChallengeCompletion.challenge_id == challenge.id,
            )
            .first()
        )
        if existing:
            previously_completed = True

    # --- Paso 6: Retornar response completo ---
    return SubmitResponse(
        completed=completed,
        previously_completed=previously_completed,
        first_completion=first_completion,
        points_earned=points_earned,
        new_level=new_level,
        new_badges=new_badges,
        feedback=feedback,
        question_results=question_results,
        blank_results=blank_results,
    )


def _validate_quiz(
    db: Session,
    challenge: Challenge,
    body: Union[SubmitQuizRequest, SubmitCodeCompletionRequest, SubmitFreeCodeRequest],
) -> tuple[bool, list[QuestionResult]]:
    """
    Valida respuestas de quiz.

    Compara respuestas con correct_option_index. TODAS deben ser correctas.

    Returns:
        (completed, question_results)
    """
    if not isinstance(body, SubmitQuizRequest):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El body debe ser de tipo SubmitQuizRequest para retos quiz",
        )

    quiz_detail = (
        db.query(QuizDetail)
        .filter(QuizDetail.challenge_id == challenge.id)
        .first()
    )
    if not quiz_detail:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Configuracion de quiz no encontrada",
        )

    questions = (
        db.query(QuizQuestion)
        .filter(QuizQuestion.quiz_id == quiz_detail.id)
        .order_by(QuizQuestion.display_order)
        .all()
    )

    if len(body.answers) != len(questions):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Se esperan {len(questions)} respuestas, se recibieron {len(body.answers)}",
        )

    all_correct = True
    results = []
    for i, question in enumerate(questions):
        correct = body.answers[i] == question.correct_option_index
        if not correct:
            all_correct = False
        results.append(QuestionResult(question_index=i, correct=correct))

    return all_correct, results


def _validate_code_completion(
    db: Session,
    challenge: Challenge,
    body: Union[SubmitQuizRequest, SubmitCodeCompletionRequest, SubmitFreeCodeRequest],
) -> tuple[bool, list[BlankResult]]:
    """
    Valida respuestas de code_completion.

    Compara cada blank con expected_answers (trim, case-sensitive).

    Returns:
        (completed, blank_results)
    """
    if not isinstance(body, SubmitCodeCompletionRequest):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El body debe ser de tipo SubmitCodeCompletionRequest para retos code_completion",
        )

    cc_detail = (
        db.query(CodeCompletionDetail)
        .filter(CodeCompletionDetail.challenge_id == challenge.id)
        .first()
    )
    if not cc_detail:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Configuracion de code_completion no encontrada",
        )

    expected = cc_detail.expected_answers

    if len(body.answers) != len(expected):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Se esperan {len(expected)} respuestas, se recibieron {len(body.answers)}",
        )

    all_correct = True
    results = []
    for i, expected_answer in enumerate(expected):
        correct = body.answers[i].strip() == expected_answer.strip()
        if not correct:
            all_correct = False
        results.append(BlankResult(blank_index=i, correct=correct))

    return all_correct, results


async def _validate_free_code(
    db: Session,
    challenge: Challenge,
    body: Union[SubmitQuizRequest, SubmitCodeCompletionRequest, SubmitFreeCodeRequest],
    user_level: Level | None,
    user: User,
) -> tuple[bool, str | None]:
    """
    Valida codigo libre y envia a Gemini.

    - Valida >= 10 chars no-whitespace (422)
    - Envia a Gemini con nivel PRE-recalculo
    - Se considera completado al enviar
    - Si Gemini falla: feedback de error, puntos se otorgan igualmente

    Returns:
        (completed, feedback)
    """
    if not isinstance(body, SubmitFreeCodeRequest):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El body debe ser de tipo SubmitFreeCodeRequest para retos free_code",
        )

    # Validar >= 10 chars no-whitespace
    non_whitespace = re.sub(r"\s", "", body.code)
    if len(non_whitespace) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El codigo debe contener al menos 10 caracteres no-whitespace",
        )

    # Obtener detalle free_code para instructions y language
    fc_detail = (
        db.query(FreeCodeDetail)
        .filter(FreeCodeDetail.challenge_id == challenge.id)
        .first()
    )

    # Gemini recibe nivel PRE-recalculo
    level_name = user_level.name if user_level else "Novato"
    instructions = fc_detail.instructions if fc_detail else None
    language = fc_detail.language if fc_detail else "javascript"

    # Llamar a Gemini con veredicto estructurado
    try:
        from app.services.code_review_service import review_code_with_verdict
        completed, feedback = await review_code_with_verdict(
            code=body.code,
            language=language,
            user_name=user.name,
            user_level_name=level_name,
            instructions=instructions or "",
        )
    except Exception:
        completed = False
        feedback = (
            "El servicio de revision no esta disponible en este momento. "
            "Intenta nuevamente en unos minutos."
        )

    return completed, feedback
