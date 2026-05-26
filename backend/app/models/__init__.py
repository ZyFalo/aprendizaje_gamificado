"""
Registro central de modelos SQLAlchemy.

Importa todos los modelos y ENUMs para que:
1. Alembic detecte todas las tablas via Base.metadata
2. Otros modulos puedan importar desde app.models directamente
"""

# ENUMs
from app.models.enums import (
    BadgeType,
    ChallengeType,
    Difficulty,
    RuleType,
    UserRole,
)

# Modelos base
from app.models.level import Level
from app.models.user import User
from app.models.category import Category

# Modelos de challenges
from app.models.challenge import (
    Challenge,
    CodeCompletionDetail,
    FreeCodeDetail,
    QuizDetail,
    QuizQuestion,
)

# Modelos de gamificacion
from app.models.completion import ChallengeCompletion
from app.models.badge import Badge, BadgeRule, UserBadge

__all__ = [
    # ENUMs
    "UserRole",
    "Difficulty",
    "ChallengeType",
    "BadgeType",
    "RuleType",
    # Modelos
    "User",
    "Level",
    "Category",
    "Challenge",
    "QuizDetail",
    "QuizQuestion",
    "CodeCompletionDetail",
    "FreeCodeDetail",
    "ChallengeCompletion",
    "Badge",
    "BadgeRule",
    "UserBadge",
]
