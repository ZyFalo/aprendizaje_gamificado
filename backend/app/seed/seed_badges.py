"""
Seed de insignias — crea las insignias del PRD 12.5 con sus badge_rules.

Insignias creadas:
- "Primer paso" (achievement, challenges_count, threshold=1)
- "Racha de 5" (achievement, challenges_count, threshold=5)
- Una insignia por cada nivel (level, level_reached, threshold=0)
- "Maestro de [categoria]" por cada categoria (category, category_completed, threshold=5)

Resuelve FKs de level_id y category_id por query de nombre.
Usa INSERT ... ON CONFLICT DO NOTHING para idempotencia.
"""

import uuid

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.badge import Badge, BadgeRule
from app.models.category import Category
from app.models.enums import BadgeType, RuleType
from app.models.level import Level


def seed_badges(db: Session) -> None:
    """Crear insignias con badge_rules. ON CONFLICT DO NOTHING."""
    # Obtener niveles y categorias por nombre
    levels = {l.name: l.id for l in db.query(Level).all()}
    categories = {c.name: c.id for c in db.query(Category).all()}

    if not levels or not categories:
        print("  [seed_badges] ERROR: Faltan niveles o categorias.")
        return

    # =========================================================================
    # Insignias de achievement
    # =========================================================================
    achievement_badges = [
        {
            "name": "Primer paso",
            "description": "Completaste tu primer reto. El camino del aprendizaje ha comenzado.",
            "badge_type": BadgeType.achievement,
            "rule_type": RuleType.challenges_count,
            "threshold": 1,
            "level_id": None,
            "category_id": None,
        },
        {
            "name": "Racha de 5",
            "description": "Completaste 5 retos. Estas construyendo un habito de aprendizaje.",
            "badge_type": BadgeType.achievement,
            "rule_type": RuleType.challenges_count,
            "threshold": 5,
            "level_id": None,
            "category_id": None,
        },
    ]

    for ab in achievement_badges:
        badge_id = uuid.uuid4()
        stmt_badge = (
            pg_insert(Badge)
            .values(
                id=badge_id,
                name=ab["name"],
                description=ab["description"],
                badge_type=ab["badge_type"],
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["name"])
        )
        result = db.execute(stmt_badge)

        if result.rowcount > 0:
            stmt_rule = (
                pg_insert(BadgeRule)
                .values(
                    id=uuid.uuid4(),
                    badge_id=badge_id,
                    rule_type=ab["rule_type"],
                    level_id=ab["level_id"],
                    category_id=ab["category_id"],
                    threshold=ab["threshold"],
                )
                .on_conflict_do_nothing()
            )
            db.execute(stmt_rule)

    db.commit()

    # =========================================================================
    # Insignias por nivel
    # =========================================================================
    for level_name, level_id in levels.items():
        badge_id = uuid.uuid4()
        badge_name = f"Nivel {level_name}"

        stmt_badge = (
            pg_insert(Badge)
            .values(
                id=badge_id,
                name=badge_name,
                description=f"Alcanzaste el nivel {level_name}. Sigue avanzando.",
                badge_type=BadgeType.level,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["name"])
        )
        result = db.execute(stmt_badge)

        if result.rowcount > 0:
            stmt_rule = (
                pg_insert(BadgeRule)
                .values(
                    id=uuid.uuid4(),
                    badge_id=badge_id,
                    rule_type=RuleType.level_reached,
                    level_id=level_id,
                    category_id=None,
                    threshold=0,
                )
                .on_conflict_do_nothing()
            )
            db.execute(stmt_rule)

    db.commit()

    # =========================================================================
    # Insignias por categoria ("Maestro de [categoria]")
    # =========================================================================
    for cat_name, cat_id in categories.items():
        badge_id = uuid.uuid4()
        badge_name = f"Maestro de {cat_name}"

        stmt_badge = (
            pg_insert(Badge)
            .values(
                id=badge_id,
                name=badge_name,
                description=f"Completaste 5 retos de {cat_name}. Eres un maestro de esta tecnologia.",
                badge_type=BadgeType.category,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["name"])
        )
        result = db.execute(stmt_badge)

        if result.rowcount > 0:
            stmt_rule = (
                pg_insert(BadgeRule)
                .values(
                    id=uuid.uuid4(),
                    badge_id=badge_id,
                    rule_type=RuleType.category_completed,
                    level_id=None,
                    category_id=cat_id,
                    threshold=5,
                )
                .on_conflict_do_nothing()
            )
            db.execute(stmt_rule)

    db.commit()
    print("  [seed_badges] Insignias y reglas insertadas correctamente.")
