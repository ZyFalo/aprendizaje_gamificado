"""
Motor de reglas de insignias (badge engine).

Evalua todas las insignias activas que el usuario no tiene y otorga
automaticamente las que cumplan TODAS sus reglas (logica AND).

Reglas:
- 0 reglas = solo manual, nunca automatica
- level_reached: user.current_level.display_order >= rule.level.display_order
- challenges_count: COUNT(completions) >= threshold
- category_completed: COUNT(completions WHERE challenge.category_id == X) >= threshold
- INSERT ON CONFLICT DO NOTHING para evitar duplicados
"""

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import (
    Badge,
    BadgeRule,
    Challenge,
    ChallengeCompletion,
    Level,
    User,
    UserBadge,
)
from app.models.enums import RuleType


def evaluate(db: Session, user: User) -> list[Badge]:
    """
    Evalua todas las insignias activas que el usuario no tiene.

    Para cada insignia:
    1. Obtener todas sus badge_rules
    2. Si 0 reglas -> skip (solo manual)
    3. Evaluar cada regla con logica AND
    4. Si TODAS cumplen -> INSERT user_badge ON CONFLICT DO NOTHING

    Returns:
        Lista de Badge recien otorgados.
    """
    new_badges = []

    # Obtener IDs de insignias que el usuario ya tiene
    existing_badge_ids = set(
        row[0]
        for row in db.query(UserBadge.badge_id)
        .filter(UserBadge.user_id == user.id)
        .all()
    )

    # Obtener todas las insignias activas que el usuario no tiene
    all_badges = db.query(Badge).filter(Badge.is_active == True).all()
    candidates = [b for b in all_badges if b.id not in existing_badge_ids]

    if not candidates:
        return new_badges

    # Pre-cargar datos necesarios para evaluacion
    user_level = db.query(Level).filter(Level.id == user.current_level_id).first()
    user_level_order = user_level.display_order if user_level else 0

    total_completions = (
        db.query(func.count(ChallengeCompletion.id))
        .filter(ChallengeCompletion.user_id == user.id)
        .scalar()
    ) or 0

    for badge in candidates:
        rules = db.query(BadgeRule).filter(BadgeRule.badge_id == badge.id).all()

        # 0 reglas = solo manual, skip
        if len(rules) == 0:
            continue

        # Evaluar TODAS las reglas (AND)
        all_rules_met = True
        for rule in rules:
            if not _evaluate_rule(db, user, rule, user_level_order, total_completions):
                all_rules_met = False
                break

        if all_rules_met:
            # INSERT ON CONFLICT DO NOTHING
            stmt = (
                pg_insert(UserBadge)
                .values(
                    user_id=user.id,
                    badge_id=badge.id,
                    awarded_by=None,
                )
                .on_conflict_do_nothing(
                    index_elements=["user_id", "badge_id"],
                )
            )
            result = db.execute(stmt)
            if result.rowcount == 1:
                new_badges.append(badge)

    db.flush()
    return new_badges


def _evaluate_rule(
    db: Session,
    user: User,
    rule: BadgeRule,
    user_level_order: int,
    total_completions: int,
) -> bool:
    """
    Evalua una regla individual.

    Returns:
        True si la regla se cumple, False si no.
    """
    if rule.rule_type == RuleType.level_reached:
        # Comparar display_order del nivel del usuario vs el nivel requerido
        rule_level = db.query(Level).filter(Level.id == rule.level_id).first()
        if not rule_level:
            return False
        return user_level_order >= rule_level.display_order

    elif rule.rule_type == RuleType.challenges_count:
        return total_completions >= rule.threshold

    elif rule.rule_type == RuleType.category_completed:
        # Contar completions de la categoria especifica
        category_count = (
            db.query(func.count(ChallengeCompletion.id))
            .join(Challenge, ChallengeCompletion.challenge_id == Challenge.id)
            .filter(
                ChallengeCompletion.user_id == user.id,
                Challenge.category_id == rule.category_id,
            )
            .scalar()
        ) or 0
        return category_count >= rule.threshold

    return False
