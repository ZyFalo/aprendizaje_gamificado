"""
Router de reglas de insignias — CRUD con validacion de coherencia.

Endpoints:
- GET /api/badges/:id/rules (ADM): reglas de una insignia
- POST /api/badges/:id/rules (ADM): crear regla con validacion
- PUT /api/badge-rules/:id (ADM): editar regla
- DELETE /api/badge-rules/:id (ADM): eliminar regla (no revoca insignias)
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_admin
from app.models import Badge, BadgeRule, User
from app.models.enums import RuleType
from app.schemas.badge import BadgeRuleCreate, BadgeRuleResponse, BadgeRuleUpdate

router = APIRouter()


def _validate_rule_coherence(rule_type: RuleType, level_id, category_id, threshold: int):
    """
    Valida coherencia entre rule_type y los campos asociados.

    - level_reached: requiere level_id, no category_id
    - challenges_count: no requiere level_id ni category_id
    - category_completed: requiere category_id, no level_id
    """
    if rule_type == RuleType.level_reached:
        if level_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="rule_type level_reached requiere level_id",
            )
    elif rule_type == RuleType.challenges_count:
        if threshold < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="threshold debe ser mayor a 0 para challenges_count",
            )
    elif rule_type == RuleType.category_completed:
        if category_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="rule_type category_completed requiere category_id",
            )
        if threshold < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="threshold debe ser mayor a 0 para category_completed",
            )


@router.get("/badges/{badge_id}/rules", response_model=list[BadgeRuleResponse])
def list_badge_rules(
    badge_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Obtener reglas de una insignia."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insignia no encontrada",
        )

    rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge_id).all()
    return [BadgeRuleResponse.model_validate(r) for r in rules]


@router.post("/badges/{badge_id}/rules", response_model=BadgeRuleResponse, status_code=status.HTTP_201_CREATED)
def create_badge_rule(
    badge_id: uuid.UUID,
    body: BadgeRuleCreate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Crear regla de insignia con validacion de coherencia."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insignia no encontrada",
        )

    _validate_rule_coherence(body.rule_type, body.level_id, body.category_id, body.threshold)

    rule = BadgeRule(
        badge_id=badge_id,
        rule_type=body.rule_type,
        level_id=body.level_id,
        category_id=body.category_id,
        threshold=body.threshold,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return BadgeRuleResponse.model_validate(rule)


@router.put("/badge-rules/{rule_id}", response_model=BadgeRuleResponse)
def update_badge_rule(
    rule_id: uuid.UUID,
    body: BadgeRuleUpdate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Editar una regla de insignia."""
    rule = db.query(BadgeRule).filter(BadgeRule.id == rule_id).first()
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Regla no encontrada",
        )

    # Aplicar cambios
    new_rule_type = body.rule_type if body.rule_type is not None else rule.rule_type
    new_level_id = body.level_id if body.level_id is not None else rule.level_id
    new_category_id = body.category_id if body.category_id is not None else rule.category_id
    new_threshold = body.threshold if body.threshold is not None else rule.threshold

    _validate_rule_coherence(new_rule_type, new_level_id, new_category_id, new_threshold)

    rule.rule_type = new_rule_type
    rule.level_id = new_level_id
    rule.category_id = new_category_id
    rule.threshold = new_threshold

    db.commit()
    db.refresh(rule)
    return BadgeRuleResponse.model_validate(rule)


@router.delete("/badge-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_badge_rule(
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Eliminar una regla de insignia.

    No revoca insignias ya otorgadas.
    """
    rule = db.query(BadgeRule).filter(BadgeRule.id == rule_id).first()
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Regla no encontrada",
        )

    db.delete(rule)
    db.commit()
