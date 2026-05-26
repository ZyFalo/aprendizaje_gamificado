"""
Router de progreso del estudiante.

Endpoints:
- GET /api/progress (STU): progreso del usuario autenticado
- GET /api/progress/:user_id (DOC): progreso de un estudiante especifico
- GET /api/users/:user_id/completions (DOC): lista paginada de completions
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_teacher, get_current_user
from app.models import (
    Badge,
    BadgeRule,
    Category,
    Challenge,
    ChallengeCompletion,
    Level,
    User,
    UserBadge,
)
from app.models.enums import RuleType
from app.schemas.badge import BadgeResponse
from app.schemas.level import LevelResponse
from app.schemas.pagination import PaginatedResponse, paginate
from app.schemas.progress import (
    CategoryProgress,
    CompletionResponse,
    ProgressResponse,
)

router = APIRouter()


def _build_progress(db: Session, user: User) -> ProgressResponse:
    """
    Construye el objeto de progreso completo de un usuario.

    - Puntos totales
    - Nivel actual y siguiente
    - Porcentaje de progreso (100 si nivel maximo, next_level null)
    - Completions por categoria
    - Insignias obtenidas
    """
    # Nivel actual
    current_level = db.query(Level).filter(Level.id == user.current_level_id).first()
    level_response = LevelResponse.model_validate(current_level) if current_level else None

    # Siguiente nivel (siguiente display_order mayor)
    next_level = None
    progress_percentage = 100

    if current_level:
        next_lvl = (
            db.query(Level)
            .filter(
                Level.is_active == True,
                Level.display_order > current_level.display_order,
            )
            .order_by(Level.display_order)
            .first()
        )

        if next_lvl:
            next_level = LevelResponse.model_validate(next_lvl)
            # Calcular porcentaje
            points_range = next_lvl.min_points - current_level.min_points
            if points_range > 0:
                points_in_range = user.total_points - current_level.min_points
                progress_percentage = min(
                    int((points_in_range / points_range) * 100), 99
                )
            else:
                progress_percentage = 100
        else:
            # Nivel maximo
            progress_percentage = 100
            next_level = None

    # Completions por categoria: total de retos activos + completados por el usuario
    all_categories = (
        db.query(
            Category.id,
            Category.name,
            func.count(Challenge.id).label("total"),
        )
        .join(Challenge, Challenge.category_id == Category.id)
        .filter(Challenge.is_active == True)
        .filter(Category.is_active == True)
        .group_by(Category.id, Category.name)
        .all()
    )

    # Completados por el usuario por categoría
    user_completions = (
        db.query(
            Category.id,
            func.count(ChallengeCompletion.id).label("count"),
        )
        .join(Challenge, Challenge.category_id == Category.id)
        .join(ChallengeCompletion, ChallengeCompletion.challenge_id == Challenge.id)
        .filter(ChallengeCompletion.user_id == user.id)
        .group_by(Category.id)
        .all()
    )
    completed_map = {row[0]: row[1] for row in user_completions}

    completions_by_category = [
        CategoryProgress(
            category_id=row[0],
            category_name=row[1],
            total_count=row[2],
            completed_count=completed_map.get(row[0], 0),
        )
        for row in all_categories
    ]

    # Insignias obtenidas
    user_badges = (
        db.query(UserBadge)
        .filter(UserBadge.user_id == user.id)
        .all()
    )
    badge_ids = [ub.badge_id for ub in user_badges]

    badges_list = []
    if badge_ids:
        badges = db.query(Badge).filter(Badge.id.in_(badge_ids)).all()
        for badge in badges:
            rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge.id).all()
            hint = _generate_hint(rules, db)
            badge_data = BadgeResponse.model_validate(badge)
            badge_data.hint = hint
            badges_list.append(badge_data)

    return ProgressResponse(
        total_points=user.total_points,
        level=level_response,
        next_level=next_level,
        progress_percentage=progress_percentage,
        completions_by_category=completions_by_category,
        badges=badges_list,
    )


def _generate_hint(rules: list[BadgeRule], db: Session) -> str | None:
    """Genera un hint legible desde las reglas de una insignia."""
    if not rules:
        return None

    hints = []
    for rule in rules:
        if rule.rule_type == RuleType.level_reached:
            level = db.query(Level).filter(Level.id == rule.level_id).first()
            level_name = level.name if level else "desconocido"
            hints.append(f"Alcanza el nivel {level_name}")
        elif rule.rule_type == RuleType.challenges_count:
            hints.append(f"Completa {rule.threshold} retos")
        elif rule.rule_type == RuleType.category_completed:
            category = db.query(Category).filter(Category.id == rule.category_id).first()
            cat_name = category.name if category else "desconocida"
            hints.append(f"Completa {rule.threshold} retos de {cat_name}")

    return " y ".join(hints) if hints else None


@router.get("", response_model=ProgressResponse)
def get_my_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Progreso del usuario autenticado."""
    return _build_progress(db, current_user)


@router.get("/{user_id}", response_model=ProgressResponse)
def get_user_progress(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Progreso de un estudiante especifico (vista docente)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )
    return _build_progress(db, user)
