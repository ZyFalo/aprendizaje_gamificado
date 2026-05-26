"""
Router de niveles — CRUD + reordenamiento automatico por min_points.

Endpoints:
- GET /api/levels (Auth): lista paginada ordenada por display_order
- POST /api/levels (ADM): crear nivel
- PUT /api/levels/:id (ADM): editar nivel (recalculo masivo si cambia min_points)
- PATCH /api/levels/reorder (ADM): reordenar en batch
- DELETE /api/levels/:id (ADM): soft delete con 409 si dependencias
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_admin, get_current_user
from app.models import Badge, BadgeRule, Challenge, Level, User
from app.models.enums import BadgeType, RuleType
from app.schemas.level import (
    LevelCreate,
    LevelReorderRequest,
    LevelResponse,
    LevelUpdate,
)
from app.schemas.pagination import PaginatedResponse, paginate

router = APIRouter()


def _recalculate_display_order(db: Session):
    """
    Recalcula display_order de todos los niveles activos
    basandose en min_points ascendente.
    Usa valores negativos temporales para evitar conflictos UNIQUE.
    """
    levels = (
        db.query(Level)
        .filter(Level.is_active == True)
        .order_by(Level.min_points.asc())
        .all()
    )

    # Paso 1: valores negativos temporales
    for i, level in enumerate(levels):
        level.display_order = -(i + 1)
    db.flush()

    # Paso 2: valores finales
    for i, level in enumerate(levels):
        level.display_order = i + 1
    db.flush()


@router.get("", response_model=PaginatedResponse)
def list_levels(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista paginada de niveles activos ordenados por display_order."""
    query = (
        db.query(Level)
        .filter(Level.is_active == True)
        .order_by(Level.display_order)
    )
    result = paginate(query, page, per_page)
    result["items"] = [
        LevelResponse.model_validate(item) for item in result["items"]
    ]
    return result


@router.post("", response_model=LevelResponse, status_code=status.HTTP_201_CREATED)
def create_level(
    body: LevelCreate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Crear un nuevo nivel. Orden automatico por min_points. Crea insignia asociada."""
    existing = db.query(Level).filter(Level.name == body.name, Level.is_active == True).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe un nivel con el nombre '{body.name}'")

    dup_points = db.query(Level).filter(Level.min_points == body.min_points, Level.is_active == True).first()
    if dup_points:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe un nivel con {body.min_points} puntos minimos ({dup_points.name})")

    level = Level(
        name=body.name,
        description=body.description,
        display_order=0,  # temporal, se recalcula abajo
        min_points=body.min_points,
        created_by=current_user.id,
    )
    db.add(level)
    db.flush()

    # Recalcular orden de todos los niveles por min_points
    _recalculate_display_order(db)

    # Crear insignia automatica "Nivel {nombre}"
    badge_name = f"Nivel {body.name}"
    existing_badge = db.query(Badge).filter(Badge.name == badge_name).first()
    if not existing_badge:
        badge = Badge(
            name=badge_name,
            description=f"Alcanzaste el nivel {body.name}. Sigue avanzando.",
            badge_type=BadgeType.level,
        )
        db.add(badge)
        db.flush()

        rule = BadgeRule(
            badge_id=badge.id,
            rule_type=RuleType.level_reached,
            level_id=level.id,
            threshold=0,
        )
        db.add(rule)

    db.commit()
    db.refresh(level)
    return LevelResponse.model_validate(level)


@router.put("/{level_id}", response_model=LevelResponse)
def update_level(
    level_id: uuid.UUID,
    body: LevelUpdate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Editar un nivel. Reordena automaticamente por min_points.
    Si cambia min_points, ejecuta recalculo masivo de usuarios.
    """
    level = db.query(Level).filter(Level.id == level_id, Level.is_active == True).first()
    if not level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nivel no encontrado",
        )

    min_points_changed = False
    if body.name is not None and body.name != level.name:
        dup = db.query(Level).filter(Level.name == body.name, Level.is_active == True, Level.id != level_id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe un nivel con el nombre '{body.name}'")
        level.name = body.name
    if body.description is not None:
        level.description = body.description
    if body.min_points is not None and body.min_points != level.min_points:
        dup_points = db.query(Level).filter(Level.min_points == body.min_points, Level.is_active == True, Level.id != level_id).first()
        if dup_points:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe un nivel con {body.min_points} puntos minimos ({dup_points.name})")
        level.min_points = body.min_points
        min_points_changed = True

    # Flush para que la query vea el nuevo min_points
    db.flush()

    # Recalcular orden por min_points
    _recalculate_display_order(db)

    db.commit()
    db.refresh(level)

    if min_points_changed:
        from app.services.gamification_service import mass_recalculate_levels
        mass_recalculate_levels(db)

    return LevelResponse.model_validate(level)


@router.patch("/reorder", response_model=list[LevelResponse])
def reorder_levels(
    body: LevelReorderRequest,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Reordenar niveles en batch.

    Recibe lista ordenada de UUIDs. Actualiza display_order secuencialmente.
    Usa valores temporales negativos para evitar conflictos UNIQUE.
    Ejecuta un solo recalculo masivo + badge_engine al final.
    """
    level_ids = body.order

    levels = db.query(Level).filter(Level.id.in_(level_ids), Level.is_active == True).all()
    if len(levels) != len(level_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uno o mas IDs de nivel no son validos o no estan activos",
        )

    level_map = {level.id: level for level in levels}

    for i, lid in enumerate(level_ids):
        level_map[lid].display_order = -(i + 1)
    db.flush()

    for i, lid in enumerate(level_ids):
        level_map[lid].display_order = i + 1
    db.commit()

    from app.services.gamification_service import mass_recalculate_levels
    mass_recalculate_levels(db)

    result = []
    for lid in level_ids:
        db.refresh(level_map[lid])
        result.append(LevelResponse.model_validate(level_map[lid]))
    return result


@router.delete("/{level_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_level(
    level_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Soft delete de un nivel. Reordena los restantes automaticamente.
    Retorna 409 si hay dependencias.
    """
    level = db.query(Level).filter(Level.id == level_id, Level.is_active == True).first()
    if not level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nivel no encontrado",
        )

    # Verificar dependencias: retos activos
    active_challenges = (
        db.query(Challenge)
        .filter(Challenge.level_id == level_id, Challenge.is_active == True)
        .count()
    )
    if active_challenges > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar el nivel porque tiene retos activos asociados",
        )

    # Verificar dependencias: usuarios con este nivel
    users_with_level = (
        db.query(User)
        .filter(User.current_level_id == level_id, User.is_active == True)
        .count()
    )
    if users_with_level > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar el nivel porque hay usuarios asignados a el",
        )

    level.is_active = False
    db.flush()

    # Reordenar los niveles restantes por min_points
    _recalculate_display_order(db)

    db.commit()
