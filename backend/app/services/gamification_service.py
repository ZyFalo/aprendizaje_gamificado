"""
Servicio de gamificacion — recalculo de niveles y cascada retroactiva.

Funciones:
- recalculate_level: recalcula current_level_id de un usuario individual
- mass_recalculate_levels: recalcula niveles de todos los usuarios activos
- retroactive_points_update: cascada al editar puntos de un reto
"""

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Badge,
    Challenge,
    ChallengeCompletion,
    Level,
    User,
)


def recalculate_level(db: Session, user: User) -> Optional[Level]:
    """
    Recalcula current_level_id del usuario.

    Asigna el nivel activo con mayor min_points <= total_points del usuario.

    Returns:
        El nuevo Level si cambio, None si no cambio.
    """
    old_level_id = user.current_level_id

    # Buscar el nivel con mayor min_points que sea <= total_points
    new_level = (
        db.query(Level)
        .filter(Level.is_active == True, Level.min_points <= user.total_points)
        .order_by(Level.min_points.desc())
        .first()
    )

    if new_level and new_level.id != old_level_id:
        user.current_level_id = new_level.id
        db.flush()
        return new_level

    return None


def mass_recalculate_levels(db: Session) -> None:
    """
    Recalcula current_level_id para todos los usuarios activos.

    Ejecuta badge_engine.evaluate() para cada usuario cuyo nivel cambie.
    Se usa al editar min_points de un nivel o al reordenar niveles.
    """
    from app.services.badge_engine import evaluate

    active_users = db.query(User).filter(User.is_active == True).all()

    for user in active_users:
        new_level = recalculate_level(db, user)
        if new_level is not None:
            evaluate(db, user)

    db.commit()


def retroactive_points_update(db: Session, challenge: Challenge) -> None:
    """
    Cascada retroactiva al editar puntos de un reto con completions.

    1. UPDATE challenge_completions SET points_earned = challenge.points
    2. Recalcular total_points de cada usuario afectado
    3. Recalcular nivel de cada usuario
    4. badge_engine.evaluate() para usuarios cuyo nivel cambie
    """
    from app.services.badge_engine import evaluate

    new_points = challenge.points

    # Paso 1: actualizar points_earned en todas las completions de este reto
    completions = (
        db.query(ChallengeCompletion)
        .filter(ChallengeCompletion.challenge_id == challenge.id)
        .all()
    )

    affected_user_ids = set()
    for completion in completions:
        completion.points_earned = new_points
        affected_user_ids.add(completion.user_id)

    db.flush()

    # Paso 2 y 3: recalcular total_points y nivel de cada usuario afectado
    for user_id in affected_user_ids:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            continue

        # Recalcular total_points como SUM de todas las completions
        total = (
            db.query(func.coalesce(func.sum(ChallengeCompletion.points_earned), 0))
            .filter(ChallengeCompletion.user_id == user_id)
            .scalar()
        )
        user.total_points = total

        # Recalcular nivel
        new_level = recalculate_level(db, user)
        if new_level is not None:
            # Paso 4: badge_engine para usuarios cuyo nivel cambio
            evaluate(db, user)

    db.commit()
