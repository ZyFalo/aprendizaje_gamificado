"""
Router de categorias — CRUD completo.

Endpoints:
- GET /api/categories (Auth): lista paginada
- POST /api/categories (ADM): crear categoria
- PUT /api/categories/:id (ADM): editar categoria
- DELETE /api/categories/:id (ADM): soft delete con 409 si retos activos
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_admin, get_current_user
from app.models import Badge, BadgeRule, Category, Challenge, User
from app.models.enums import BadgeType, RuleType
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.schemas.pagination import PaginatedResponse, paginate

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
def list_categories(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista paginada de categorias activas."""
    query = db.query(Category).filter(Category.is_active == True).order_by(Category.name)
    result = paginate(query, page, per_page)
    result["items"] = [
        CategoryResponse.model_validate(item) for item in result["items"]
    ]
    return result


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    body: CategoryCreate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Crear una nueva categoria. Crea automáticamente una insignia asociada."""
    existing = db.query(Category).filter(Category.name == body.name, Category.is_active == True).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe una categoria con el nombre '{body.name}'")

    category = Category(
        name=body.name,
        description=body.description,
        color_hex=body.color_hex,
    )
    db.add(category)
    db.flush()

    # Crear insignia automática "Maestro de {nombre}"
    badge_name = f"Maestro de {body.name}"
    existing_badge = db.query(Badge).filter(Badge.name == badge_name).first()
    if not existing_badge:
        badge = Badge(
            name=badge_name,
            description=f"Completaste 5 retos de {body.name}. Eres un maestro en esta categoria.",
            badge_type=BadgeType.category,
        )
        db.add(badge)
        db.flush()

        rule = BadgeRule(
            badge_id=badge.id,
            rule_type=RuleType.category_completed,
            category_id=category.id,
            threshold=5,
        )
        db.add(rule)

    db.commit()
    db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: uuid.UUID,
    body: CategoryUpdate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Editar una categoria."""
    category = (
        db.query(Category)
        .filter(Category.id == category_id, Category.is_active == True)
        .first()
    )
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoria no encontrada",
        )

    if body.name is not None and body.name != category.name:
        dup = db.query(Category).filter(Category.name == body.name, Category.is_active == True, Category.id != category_id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Ya existe una categoria con el nombre '{body.name}'")
        category.name = body.name
    if body.description is not None:
        category.description = body.description
    if body.color_hex is not None:
        category.color_hex = body.color_hex

    db.commit()
    db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Soft delete de una categoria (is_active=false).

    Retorna 409 si hay retos activos asociados.
    """
    category = (
        db.query(Category)
        .filter(Category.id == category_id, Category.is_active == True)
        .first()
    )
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoria no encontrada",
        )

    # Verificar retos activos asociados
    active_challenges = (
        db.query(Challenge)
        .filter(Challenge.category_id == category_id, Challenge.is_active == True)
        .count()
    )
    if active_challenges > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar la categoria porque tiene retos activos asociados",
        )

    category.is_active = False
    db.commit()
