"""
Enumeraciones compartidas para los modelos del sistema.

Define los ENUMs de Python que se mapean a ENUMs de PostgreSQL
via SQLAlchemy Enum.
"""

import enum


class UserRole(str, enum.Enum):
    """Roles de usuario en la plataforma."""

    student = "student"
    teacher = "teacher"
    admin = "admin"


class Difficulty(str, enum.Enum):
    """Niveles de dificultad de los retos."""

    easy = "easy"
    medium = "medium"
    hard = "hard"


class ChallengeType(str, enum.Enum):
    """Tipos de reto disponibles."""

    quiz = "quiz"
    code_completion = "code_completion"
    free_code = "free_code"


class BadgeType(str, enum.Enum):
    """Tipos de insignia."""

    level = "level"
    achievement = "achievement"
    category = "category"


class RuleType(str, enum.Enum):
    """Tipos de regla para otorgar insignias."""

    level_reached = "level_reached"
    challenges_count = "challenges_count"
    category_completed = "category_completed"
