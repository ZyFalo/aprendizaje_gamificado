"""
Router de usuarios — lista enriquecida, detalle, crear docente, activar/desactivar, completions.

Endpoints:
- GET /api/users (DOC): lista paginada con level_name, total_points, completions_count
- GET /api/users/:id (DOC): detalle de un usuario
- POST /api/users/teachers (ADM): crear cuenta de docente
- PATCH /api/users/:id/deactivate (ADM): desactivar usuario
- PATCH /api/users/:id/activate (ADM): reactivar usuario
- GET /api/users/:user_id/completions (DOC): lista paginada de completions
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_admin, get_current_teacher
from app.models import Challenge, Category, ChallengeCompletion, Level, User
from app.models.enums import UserRole
from app.schemas.pagination import PaginatedResponse, paginate
from app.schemas.progress import CompletionResponse
from app.schemas.user import CreateTeacherRequest, UserListResponse
from app.services.auth_service import hash_password

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
def list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    role: str | None = Query(None),
    is_active: bool | None = Query(None),
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """
    Lista paginada de usuarios con campos enriquecidos.

    Usa JOINs y subqueries para obtener level_name y completions_count
    sin N+1 queries.
    """
    # Subquery para contar completions
    completions_subq = (
        db.query(
            ChallengeCompletion.user_id,
            func.count(ChallengeCompletion.id).label("completions_count"),
        )
        .group_by(ChallengeCompletion.user_id)
        .subquery()
    )

    query = (
        db.query(
            User,
            Level.name.label("level_name"),
            func.coalesce(completions_subq.c.completions_count, 0).label("completions_count"),
        )
        .join(Level, User.current_level_id == Level.id)
        .outerjoin(completions_subq, User.id == completions_subq.c.user_id)
    )

    # Docentes solo ven estudiantes, admins ven todo
    if current_user.role == UserRole.teacher:
        query = query.filter(User.role == UserRole.student)

    # Filtros opcionales
    if role is not None:
        try:
            role_enum = UserRole(role)
            query = query.filter(User.role == role_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rol invalido: {role}",
            )

    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    # Excluir al usuario actual de la lista
    query = query.filter(User.id != current_user.id)

    query = query.order_by(User.created_at.desc())

    # Paginacion manual porque tenemos tuplas
    total = query.count()
    if per_page > 50:
        per_page = 50
    if per_page < 1:
        per_page = 1
    if page < 1:
        page = 1

    import math
    total_pages = math.ceil(total / per_page) if total > 0 else 0
    rows = query.offset((page - 1) * per_page).limit(per_page).all()

    items = []
    for user_obj, level_name, comp_count in rows:
        user_data = UserListResponse(
            id=user_obj.id,
            email=user_obj.email,
            name=user_obj.name,
            role=user_obj.role.value,
            current_level_id=user_obj.current_level_id,
            total_points=user_obj.total_points,
            level_name=level_name,
            completions_count=comp_count,
        )
        items.append(user_data)

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }


@router.get("/{user_id}", response_model=UserListResponse)
def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Detalle de un usuario con campos enriquecidos."""
    completions_count = (
        db.query(func.count(ChallengeCompletion.id))
        .filter(ChallengeCompletion.user_id == user_id)
        .scalar()
    )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    level = db.query(Level).filter(Level.id == user.current_level_id).first()
    level_name = level.name if level else None

    return UserListResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value,
        current_level_id=user.current_level_id,
        total_points=user.total_points,
        level_name=level_name,
        completions_count=completions_count or 0,
    )


@router.post("/teachers", response_model=UserListResponse, status_code=status.HTTP_201_CREATED)
def create_teacher(
    body: CreateTeacherRequest,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Crear cuenta de docente."""
    # Verificar email duplicado
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya esta registrado",
        )

    # Buscar nivel inicial (min_points=0, Novato)
    initial_level = (
        db.query(Level)
        .filter(Level.min_points == 0, Level.is_active == True)
        .order_by(Level.display_order)
        .first()
    )
    if not initial_level:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se encontro un nivel inicial. Ejecute el seed primero.",
        )

    hashed = hash_password(body.password)

    user = User(
        email=body.email,
        password_hash=hashed,
        name=body.name,
        role=UserRole.teacher,
        current_level_id=initial_level.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return UserListResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value,
        current_level_id=user.current_level_id,
        total_points=user.total_points,
        level_name=initial_level.name,
        completions_count=0,
    )


@router.patch("/{user_id}/deactivate", response_model=UserListResponse)
def deactivate_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Desactivar un usuario (soft delete)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    user.is_active = False
    db.commit()
    db.refresh(user)

    level = db.query(Level).filter(Level.id == user.current_level_id).first()
    completions_count = (
        db.query(func.count(ChallengeCompletion.id))
        .filter(ChallengeCompletion.user_id == user_id)
        .scalar()
    )

    return UserListResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value,
        current_level_id=user.current_level_id,
        total_points=user.total_points,
        level_name=level.name if level else None,
        completions_count=completions_count or 0,
    )


@router.patch("/{user_id}/activate", response_model=UserListResponse)
def activate_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Reactivar un usuario."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    user.is_active = True
    db.commit()
    db.refresh(user)

    level = db.query(Level).filter(Level.id == user.current_level_id).first()
    completions_count = (
        db.query(func.count(ChallengeCompletion.id))
        .filter(ChallengeCompletion.user_id == user_id)
        .scalar()
    )

    return UserListResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value,
        current_level_id=user.current_level_id,
        total_points=user.total_points,
        level_name=level.name if level else None,
        completions_count=completions_count or 0,
    )


@router.get("/{user_id}/completions", response_model=PaginatedResponse)
def get_user_completions(
    user_id: uuid.UUID,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """
    Lista paginada de retos completados por un estudiante.

    Retorna challenge_id, title, category, difficulty, points_earned, completed_at.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    query = (
        db.query(
            ChallengeCompletion.challenge_id,
            Challenge.title,
            Category.name.label("category"),
            Challenge.difficulty,
            ChallengeCompletion.points_earned,
            ChallengeCompletion.completed_at,
        )
        .join(Challenge, ChallengeCompletion.challenge_id == Challenge.id)
        .join(Category, Challenge.category_id == Category.id)
        .filter(ChallengeCompletion.user_id == user_id)
        .order_by(ChallengeCompletion.completed_at.desc())
    )

    # Paginacion manual porque tenemos tuplas
    total = query.count()
    if per_page > 50:
        per_page = 50
    if per_page < 1:
        per_page = 1
    if page < 1:
        page = 1

    import math
    total_pages = math.ceil(total / per_page) if total > 0 else 0
    rows = query.offset((page - 1) * per_page).limit(per_page).all()

    items = []
    for row in rows:
        items.append(CompletionResponse(
            challenge_id=row[0],
            title=row[1],
            category=row[2],
            difficulty=row[3].value if hasattr(row[3], 'value') else str(row[3]),
            points_earned=row[4],
            completed_at=row[5],
        ))

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }
