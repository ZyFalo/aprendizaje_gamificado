"""
Router de insignias — CRUD + hint + mine + award.

Endpoints:
- GET /api/badges (Auth): lista con hint generado desde badge_rules
- GET /api/badges/mine (STU): insignias del usuario autenticado
- POST /api/badges (ADM): crear insignia
- PUT /api/badges/:id (ADM): editar insignia
- POST /api/badges/:id/award/:user_id (DOC): otorgar manualmente
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_admin, get_current_teacher, get_current_user
from app.models import Badge, BadgeRule, Level, Category, User, UserBadge
from app.models.enums import RuleType
from app.schemas.badge import BadgeCreate, BadgeResponse, BadgeUpdate
from app.schemas.pagination import PaginatedResponse, paginate

router = APIRouter()


def _generate_hint(rules: list[BadgeRule], db: Session) -> str | None:
    """
    Genera un hint legible desde las reglas de una insignia.

    Retorna None si no hay reglas (insignia solo manual).
    """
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


@router.get("", response_model=PaginatedResponse)
def list_badges(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista paginada de insignias activas con hint generado."""
    query = db.query(Badge).filter(Badge.is_active == True).order_by(Badge.name)
    result = paginate(query, page, per_page)

    items = []
    for badge in result["items"]:
        rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge.id).all()
        hint = _generate_hint(rules, db)
        badge_data = BadgeResponse.model_validate(badge)
        badge_data.hint = hint
        items.append(badge_data)

    result["items"] = items
    return result


@router.get("/mine", response_model=list[BadgeResponse])
def my_badges(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Insignias obtenidas por el usuario autenticado."""
    user_badges = (
        db.query(UserBadge)
        .filter(UserBadge.user_id == current_user.id)
        .all()
    )

    badge_ids = [ub.badge_id for ub in user_badges]
    if not badge_ids:
        return []

    badges = db.query(Badge).filter(Badge.id.in_(badge_ids)).all()

    result = []
    for badge in badges:
        rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge.id).all()
        hint = _generate_hint(rules, db)
        badge_data = BadgeResponse.model_validate(badge)
        badge_data.hint = hint
        result.append(badge_data)

    return result


@router.post("", response_model=BadgeResponse, status_code=status.HTTP_201_CREATED)
def create_badge(
    body: BadgeCreate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Crear una nueva insignia."""
    badge = Badge(
        name=body.name,
        description=body.description,
        image_url=body.image_url,
        badge_type=body.badge_type,
    )
    db.add(badge)
    db.commit()
    db.refresh(badge)

    badge_data = BadgeResponse.model_validate(badge)
    badge_data.hint = None
    return badge_data


@router.put("/{badge_id}", response_model=BadgeResponse)
def update_badge(
    badge_id: uuid.UUID,
    body: BadgeUpdate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Editar una insignia."""
    badge = db.query(Badge).filter(Badge.id == badge_id, Badge.is_active == True).first()
    if not badge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insignia no encontrada",
        )

    if body.name is not None:
        badge.name = body.name
    if body.description is not None:
        badge.description = body.description
    if body.image_url is not None:
        badge.image_url = body.image_url
    if body.badge_type is not None:
        badge.badge_type = body.badge_type

    db.commit()
    db.refresh(badge)

    rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge.id).all()
    hint = _generate_hint(rules, db)
    badge_data = BadgeResponse.model_validate(badge)
    badge_data.hint = hint
    return badge_data


@router.post("/{badge_id}/award/{user_id}", status_code=status.HTTP_201_CREATED)
def award_badge(
    badge_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Otorgar una insignia manualmente a un usuario."""
    badge = db.query(Badge).filter(Badge.id == badge_id, Badge.is_active == True).first()
    if not badge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insignia no encontrada",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    # Verificar si ya la tiene
    existing = (
        db.query(UserBadge)
        .filter(UserBadge.user_id == user_id, UserBadge.badge_id == badge_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El usuario ya tiene esta insignia",
        )

    user_badge = UserBadge(
        user_id=user_id,
        badge_id=badge_id,
        awarded_by=current_user.id,
    )
    db.add(user_badge)
    db.commit()

    return {"detail": "Insignia otorgada exitosamente"}
