"""
Router de retos — CRUD completo con quiz anidado, locked/completed, submit.

Endpoints:
- GET /api/challenges (Auth): lista con locked/completed calculados
- GET /api/challenges/:id (Auth): detalle con preguntas/template segun tipo
- POST /api/challenges (DOC): crear reto con quiz anidado
- PUT /api/challenges/:id (DOC): editar reto (type inmutable si completions)
- DELETE /api/challenges/:id (ADM): soft delete preserva completions
- POST /api/challenges/:id/submit (STU): enviar respuesta
"""

import uuid
from typing import Union

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.middleware.auth import (
    get_current_admin,
    get_current_teacher,
    get_current_user,
)
from app.models import (
    Category,
    Challenge,
    ChallengeCompletion,
    CodeCompletionDetail,
    FreeCodeDetail,
    Level,
    QuizDetail,
    QuizQuestion,
    User,
)
from app.models.enums import ChallengeType, Difficulty
from app.schemas.challenge import (
    ChallengeCreate,
    ChallengeDetailResponse,
    ChallengeResponse,
    ChallengeUpdate,
    QuestionResponse,
)
from app.schemas.pagination import PaginatedResponse, paginate
from app.schemas.submit import (
    SubmitCodeCompletionRequest,
    SubmitFreeCodeRequest,
    SubmitQuizRequest,
    SubmitResponse,
)

router = APIRouter()


def _calc_locked_completed(challenge: Challenge, user: User, db: Session) -> tuple[bool, bool]:
    """Calcula locked y completed para un reto respecto a un usuario."""
    # locked: challenge.level.display_order > user.current_level.display_order
    challenge_level = db.query(Level).filter(Level.id == challenge.level_id).first()
    user_level = db.query(Level).filter(Level.id == user.current_level_id).first()

    locked = False
    if challenge_level and user_level:
        locked = challenge_level.display_order > user_level.display_order

    # completed: existe completion para este user+challenge
    completed = (
        db.query(ChallengeCompletion)
        .filter(
            ChallengeCompletion.user_id == user.id,
            ChallengeCompletion.challenge_id == challenge.id,
        )
        .first()
        is not None
    )

    return locked, completed


@router.get("", response_model=PaginatedResponse)
def list_challenges(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    category_id: uuid.UUID | None = Query(None),
    level_id: uuid.UUID | None = Query(None),
    difficulty: str | None = Query(None),
    type: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista paginada de retos activos con locked/completed calculados."""
    query = db.query(Challenge).filter(Challenge.is_active == True)

    # Filtros opcionales
    if category_id is not None:
        query = query.filter(Challenge.category_id == category_id)
    if level_id is not None:
        query = query.filter(Challenge.level_id == level_id)
    if difficulty is not None:
        try:
            diff_enum = Difficulty(difficulty)
            query = query.filter(Challenge.difficulty == diff_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Dificultad invalida: {difficulty}",
            )
    if type is not None:
        try:
            type_enum = ChallengeType(type)
            query = query.filter(Challenge.challenge_type == type_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tipo invalido: {type}",
            )

    query = query.order_by(Challenge.created_at.desc())
    result = paginate(query, page, per_page)

    items = []
    for challenge in result["items"]:
        locked, completed = _calc_locked_completed(challenge, current_user, db)
        level = db.query(Level).filter(Level.id == challenge.level_id).first()
        category = db.query(Category).filter(Category.id == challenge.category_id).first()
        ch_data = ChallengeResponse(
            id=challenge.id,
            title=challenge.title,
            description=challenge.description,
            category_id=challenge.category_id,
            level_id=challenge.level_id,
            difficulty=challenge.difficulty.value,
            challenge_type=challenge.challenge_type.value,
            points=challenge.points,
            is_active=challenge.is_active,
            created_by=challenge.created_by,
            created_at=challenge.created_at,
            locked=locked,
            completed=completed,
            level_name=level.name if level else None,
            level_display_order=level.display_order if level else None,
            category_name=category.name if category else None,
        )
        items.append(ch_data)

    result["items"] = items
    return result


@router.get("/{challenge_id}", response_model=ChallengeDetailResponse)
def get_challenge(
    challenge_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Detalle completo de un reto con datos especificos segun tipo."""
    challenge = (
        db.query(Challenge)
        .filter(Challenge.id == challenge_id, Challenge.is_active == True)
        .first()
    )
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reto no encontrado",
        )

    locked, completed = _calc_locked_completed(challenge, current_user, db)

    detail = ChallengeDetailResponse(
        id=challenge.id,
        title=challenge.title,
        description=challenge.description,
        category_id=challenge.category_id,
        level_id=challenge.level_id,
        difficulty=challenge.difficulty.value,
        challenge_type=challenge.challenge_type.value,
        points=challenge.points,
        is_active=challenge.is_active,
        created_by=challenge.created_by,
        created_at=challenge.created_at,
        locked=locked,
        completed=completed,
    )

    # Cargar datos especificos segun tipo
    if challenge.challenge_type == ChallengeType.quiz:
        quiz_detail = (
            db.query(QuizDetail)
            .filter(QuizDetail.challenge_id == challenge.id)
            .first()
        )
        if quiz_detail:
            questions = (
                db.query(QuizQuestion)
                .filter(QuizQuestion.quiz_id == quiz_detail.id)
                .order_by(QuizQuestion.display_order)
                .all()
            )
            detail.questions = [QuestionResponse.model_validate(q) for q in questions]

    elif challenge.challenge_type == ChallengeType.code_completion:
        cc_detail = (
            db.query(CodeCompletionDetail)
            .filter(CodeCompletionDetail.challenge_id == challenge.id)
            .first()
        )
        if cc_detail:
            detail.code_template = cc_detail.code_template
            detail.expected_answers = cc_detail.expected_answers
            detail.language = cc_detail.language

    elif challenge.challenge_type == ChallengeType.free_code:
        fc_detail = (
            db.query(FreeCodeDetail)
            .filter(FreeCodeDetail.challenge_id == challenge.id)
            .first()
        )
        if fc_detail:
            detail.instructions = fc_detail.instructions
            detail.language = fc_detail.language
            detail.gemini_prompt = fc_detail.gemini_prompt

    return detail


@router.post("", response_model=ChallengeDetailResponse, status_code=status.HTTP_201_CREATED)
def create_challenge(
    body: ChallengeCreate,
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """
    Crear un reto.

    Para quiz: questions como array anidado en el body.
    """
    # Validar que categoria y nivel existen
    category = db.query(Category).filter(Category.id == body.category_id, Category.is_active == True).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")

    level = db.query(Level).filter(Level.id == body.level_id, Level.is_active == True).first()
    if not level:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nivel no encontrado")

    # Crear challenge base
    challenge = Challenge(
        title=body.title,
        description=body.description,
        category_id=body.category_id,
        level_id=body.level_id,
        difficulty=body.difficulty,
        challenge_type=body.challenge_type,
        points=body.points,
        created_by=current_user.id,
    )
    db.add(challenge)
    db.flush()  # Obtener ID sin commit

    # Crear tabla hija segun tipo
    if body.challenge_type == ChallengeType.quiz:
        if not body.questions or len(body.questions) == 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Los retos tipo quiz requieren al menos una pregunta",
            )
        quiz_detail = QuizDetail(challenge_id=challenge.id)
        db.add(quiz_detail)
        db.flush()

        for q in body.questions:
            question = QuizQuestion(
                quiz_id=quiz_detail.id,
                question_text=q.question_text,
                options=q.options,
                correct_option_index=q.correct_option_index,
                display_order=q.display_order,
            )
            db.add(question)

    elif body.challenge_type == ChallengeType.code_completion:
        if not body.code_template or not body.expected_answers:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Los retos tipo code_completion requieren code_template y expected_answers",
            )
        cc_detail = CodeCompletionDetail(
            challenge_id=challenge.id,
            code_template=body.code_template,
            expected_answers=body.expected_answers,
            language=body.language or "javascript",
        )
        db.add(cc_detail)

    elif body.challenge_type == ChallengeType.free_code:
        if not body.instructions:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Los retos tipo free_code requieren instructions",
            )
        fc_detail = FreeCodeDetail(
            challenge_id=challenge.id,
            instructions=body.instructions,
            language=body.language or "javascript",
            gemini_prompt=body.gemini_prompt,
        )
        db.add(fc_detail)

    db.commit()
    db.refresh(challenge)

    # Retornar detalle completo
    return get_challenge(challenge.id, current_user, db)


@router.put("/{challenge_id}", response_model=ChallengeDetailResponse)
def update_challenge(
    challenge_id: uuid.UUID,
    body: ChallengeUpdate,
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """
    Editar un reto.

    - challenge_type inmutable si existen completions (409)
    - quiz questions: reemplazo completo (delete all + insert)
    - Si cambia points: cascada retroactiva
    """
    challenge = (
        db.query(Challenge)
        .filter(Challenge.id == challenge_id, Challenge.is_active == True)
        .first()
    )
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reto no encontrado",
        )

    completions_count = (
        db.query(ChallengeCompletion)
        .filter(ChallengeCompletion.challenge_id == challenge_id)
        .count()
    )

    # Verificar cambio de tipo con completions
    if body.challenge_type is not None and body.challenge_type != challenge.challenge_type:
        if completions_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede cambiar el tipo de reto porque existen completions",
            )
        # Si no hay completions, se puede cambiar tipo: borrar tabla hija anterior
        _delete_child_tables(db, challenge)
        challenge.challenge_type = body.challenge_type

    # Actualizar campos comunes
    if body.title is not None:
        challenge.title = body.title
    if body.description is not None:
        challenge.description = body.description
    if body.category_id is not None:
        challenge.category_id = body.category_id
    if body.level_id is not None:
        challenge.level_id = body.level_id
    if body.difficulty is not None:
        challenge.difficulty = body.difficulty

    points_changed = False
    old_points = challenge.points
    if body.points is not None and body.points != challenge.points:
        challenge.points = body.points
        points_changed = True

    # Actualizar tabla hija segun tipo actual
    current_type = challenge.challenge_type

    if current_type == ChallengeType.quiz and body.questions is not None:
        # Reemplazo completo de preguntas
        quiz_detail = (
            db.query(QuizDetail)
            .filter(QuizDetail.challenge_id == challenge.id)
            .first()
        )
        if not quiz_detail:
            quiz_detail = QuizDetail(challenge_id=challenge.id)
            db.add(quiz_detail)
            db.flush()
        else:
            # Borrar preguntas existentes
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz_detail.id).delete()

        for q in body.questions:
            question = QuizQuestion(
                quiz_id=quiz_detail.id,
                question_text=q.question_text,
                options=q.options,
                correct_option_index=q.correct_option_index,
                display_order=q.display_order,
            )
            db.add(question)

    elif current_type == ChallengeType.code_completion:
        cc_detail = (
            db.query(CodeCompletionDetail)
            .filter(CodeCompletionDetail.challenge_id == challenge.id)
            .first()
        )
        if not cc_detail:
            cc_detail = CodeCompletionDetail(
                challenge_id=challenge.id,
                code_template=body.code_template or "",
                expected_answers=body.expected_answers or [],
                language=body.language or "javascript",
            )
            db.add(cc_detail)
        else:
            if body.code_template is not None:
                cc_detail.code_template = body.code_template
            if body.expected_answers is not None:
                cc_detail.expected_answers = body.expected_answers
            if body.language is not None:
                cc_detail.language = body.language

    elif current_type == ChallengeType.free_code:
        fc_detail = (
            db.query(FreeCodeDetail)
            .filter(FreeCodeDetail.challenge_id == challenge.id)
            .first()
        )
        if not fc_detail:
            fc_detail = FreeCodeDetail(
                challenge_id=challenge.id,
                instructions=body.instructions or "",
                language=body.language or "javascript",
                gemini_prompt=body.gemini_prompt,
            )
            db.add(fc_detail)
        else:
            if body.instructions is not None:
                fc_detail.instructions = body.instructions
            if body.language is not None:
                fc_detail.language = body.language
            if body.gemini_prompt is not None:
                fc_detail.gemini_prompt = body.gemini_prompt

    db.commit()
    db.refresh(challenge)

    # Cascada retroactiva si cambiaron los puntos
    if points_changed and completions_count > 0:
        from app.services.gamification_service import retroactive_points_update
        retroactive_points_update(db, challenge)

    return get_challenge(challenge.id, current_user, db)


@router.delete("/{challenge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_challenge(
    challenge_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Soft delete de un reto (is_active=false).

    Los challenge_completions y puntos existentes se preservan intactos.
    """
    challenge = (
        db.query(Challenge)
        .filter(Challenge.id == challenge_id, Challenge.is_active == True)
        .first()
    )
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reto no encontrado",
        )

    challenge.is_active = False
    db.commit()


@router.post("/{challenge_id}/submit", response_model=SubmitResponse)
async def submit_challenge(
    challenge_id: uuid.UUID,
    body: Union[SubmitQuizRequest, SubmitCodeCompletionRequest, SubmitFreeCodeRequest],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Enviar respuesta a un reto.

    Flujo completo segun PRD 9.11.
    """
    from app.services.challenge_service import submit
    return await submit(db, current_user, challenge_id, body)


def _delete_child_tables(db: Session, challenge: Challenge):
    """Borra las tablas hijas de un challenge (para cambio de tipo)."""
    if challenge.challenge_type == ChallengeType.quiz:
        quiz_detail = (
            db.query(QuizDetail)
            .filter(QuizDetail.challenge_id == challenge.id)
            .first()
        )
        if quiz_detail:
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz_detail.id).delete()
            db.delete(quiz_detail)
    elif challenge.challenge_type == ChallengeType.code_completion:
        cc = (
            db.query(CodeCompletionDetail)
            .filter(CodeCompletionDetail.challenge_id == challenge.id)
            .first()
        )
        if cc:
            db.delete(cc)
    elif challenge.challenge_type == ChallengeType.free_code:
        fc = (
            db.query(FreeCodeDetail)
            .filter(FreeCodeDetail.challenge_id == challenge.id)
            .first()
        )
        if fc:
            db.delete(fc)
    db.flush()
