"""
Tests unitarios para los modelos SQLAlchemy.

Verifica:
- Que todos los modelos estan registrados en Base.metadata
- Que las tablas tienen los nombres correctos
- Que los ENUMs tienen los valores esperados
- Que los modelos se pueden instanciar con valores por defecto
- Que las columnas criticas existen con los tipos correctos
"""

import uuid

import pytest

from app.database import Base
from app.models import (
    Badge,
    BadgeRule,
    BadgeType,
    Category,
    Challenge,
    ChallengeCompletion,
    ChallengeType,
    CodeCompletionDetail,
    Difficulty,
    FreeCodeDetail,
    Level,
    QuizDetail,
    QuizQuestion,
    RuleType,
    User,
    UserBadge,
    UserRole,
)


class TestMetadataRegistration:
    """Verificar que todos los modelos estan registrados en Base.metadata."""

    EXPECTED_TABLES = {
        "users",
        "levels",
        "categories",
        "challenges",
        "quiz_details",
        "quiz_questions",
        "code_completion_details",
        "free_code_details",
        "challenge_completions",
        "badges",
        "badge_rules",
        "user_badges",
    }

    def test_all_tables_registered(self):
        """Base.metadata debe contener las 12 tablas definidas."""
        registered = set(Base.metadata.tables.keys())
        for table in self.EXPECTED_TABLES:
            assert table in registered, f"Tabla '{table}' no registrada en Base.metadata"

    def test_table_count(self):
        """Debe haber al menos 12 tablas registradas."""
        assert len(Base.metadata.tables) >= len(self.EXPECTED_TABLES)


class TestEnums:
    """Verificar que los ENUMs tienen los valores correctos."""

    def test_user_role_values(self):
        assert set(UserRole) == {UserRole.student, UserRole.teacher, UserRole.admin}
        assert UserRole.student.value == "student"
        assert UserRole.teacher.value == "teacher"
        assert UserRole.admin.value == "admin"

    def test_difficulty_values(self):
        assert set(Difficulty) == {Difficulty.easy, Difficulty.medium, Difficulty.hard}

    def test_challenge_type_values(self):
        assert set(ChallengeType) == {
            ChallengeType.quiz,
            ChallengeType.code_completion,
            ChallengeType.free_code,
        }

    def test_badge_type_values(self):
        assert set(BadgeType) == {
            BadgeType.level,
            BadgeType.achievement,
            BadgeType.category,
        }

    def test_rule_type_values(self):
        assert set(RuleType) == {
            RuleType.level_reached,
            RuleType.challenges_count,
            RuleType.category_completed,
        }


class TestTableColumns:
    """Verificar que las tablas tienen las columnas esperadas."""

    def _get_column_names(self, table_name: str) -> set[str]:
        """Obtener nombres de columnas de una tabla."""
        table = Base.metadata.tables[table_name]
        return {col.name for col in table.columns}

    def test_users_columns(self):
        cols = self._get_column_names("users")
        expected = {
            "id", "email", "password_hash", "name", "role",
            "current_level_id", "total_points", "is_active",
            "created_at", "updated_at",
        }
        assert expected.issubset(cols), f"Columnas faltantes: {expected - cols}"

    def test_levels_columns(self):
        cols = self._get_column_names("levels")
        expected = {
            "id", "name", "description", "display_order", "min_points",
            "is_active", "created_by", "created_at", "updated_at",
        }
        assert expected.issubset(cols), f"Columnas faltantes: {expected - cols}"

    def test_categories_columns(self):
        cols = self._get_column_names("categories")
        expected = {
            "id", "name", "description", "color_hex", "is_active",
            "created_at", "updated_at",
        }
        assert expected.issubset(cols), f"Columnas faltantes: {expected - cols}"

    def test_challenges_columns(self):
        cols = self._get_column_names("challenges")
        expected = {
            "id", "title", "description", "category_id", "level_id",
            "difficulty", "challenge_type", "points", "is_active",
            "created_by", "created_at", "updated_at",
        }
        assert expected.issubset(cols), f"Columnas faltantes: {expected - cols}"

    def test_quiz_details_columns(self):
        cols = self._get_column_names("quiz_details")
        expected = {"id", "challenge_id"}
        assert expected.issubset(cols)

    def test_quiz_questions_columns(self):
        cols = self._get_column_names("quiz_questions")
        expected = {
            "id", "quiz_id", "question_text", "options",
            "correct_option_index", "display_order",
        }
        assert expected.issubset(cols)

    def test_code_completion_details_columns(self):
        cols = self._get_column_names("code_completion_details")
        expected = {
            "id", "challenge_id", "code_template",
            "expected_answers", "language",
        }
        assert expected.issubset(cols)

    def test_free_code_details_columns(self):
        cols = self._get_column_names("free_code_details")
        expected = {
            "id", "challenge_id", "instructions", "language", "gemini_prompt",
        }
        assert expected.issubset(cols)

    def test_challenge_completions_columns(self):
        cols = self._get_column_names("challenge_completions")
        expected = {
            "id", "user_id", "challenge_id", "points_earned", "completed_at",
        }
        assert expected.issubset(cols)

    def test_badges_columns(self):
        cols = self._get_column_names("badges")
        expected = {
            "id", "name", "description", "image_url", "badge_type",
            "is_active", "created_at", "updated_at",
        }
        assert expected.issubset(cols)

    def test_badge_rules_columns(self):
        cols = self._get_column_names("badge_rules")
        expected = {
            "id", "badge_id", "rule_type", "level_id",
            "category_id", "threshold",
        }
        assert expected.issubset(cols)

    def test_user_badges_columns(self):
        cols = self._get_column_names("user_badges")
        expected = {
            "id", "user_id", "badge_id", "awarded_by", "awarded_at",
        }
        assert expected.issubset(cols)


class TestConstraints:
    """Verificar constraints UNIQUE y foreign keys en las tablas."""

    def test_users_email_unique(self):
        """La columna email de users debe ser UNIQUE."""
        table = Base.metadata.tables["users"]
        email_col = table.c.email
        assert email_col.unique is True

    def test_levels_display_order_unique(self):
        """La columna display_order de levels debe ser UNIQUE."""
        table = Base.metadata.tables["levels"]
        col = table.c.display_order
        assert col.unique is True

    def test_categories_name_unique(self):
        """La columna name de categories debe ser UNIQUE."""
        table = Base.metadata.tables["categories"]
        col = table.c.name
        assert col.unique is True

    def test_badges_name_unique(self):
        """La columna name de badges debe ser UNIQUE."""
        table = Base.metadata.tables["badges"]
        col = table.c.name
        assert col.unique is True

    def test_quiz_details_challenge_id_unique(self):
        """challenge_id en quiz_details debe ser UNIQUE (relacion 1:1)."""
        table = Base.metadata.tables["quiz_details"]
        col = table.c.challenge_id
        assert col.unique is True

    def test_code_completion_challenge_id_unique(self):
        """challenge_id en code_completion_details debe ser UNIQUE (relacion 1:1)."""
        table = Base.metadata.tables["code_completion_details"]
        col = table.c.challenge_id
        assert col.unique is True

    def test_free_code_challenge_id_unique(self):
        """challenge_id en free_code_details debe ser UNIQUE (relacion 1:1)."""
        table = Base.metadata.tables["free_code_details"]
        col = table.c.challenge_id
        assert col.unique is True

    def test_challenge_completions_unique_constraint(self):
        """challenge_completions debe tener UNIQUE(user_id, challenge_id)."""
        table = Base.metadata.tables["challenge_completions"]
        uq_names = [
            c.name for c in table.constraints
            if hasattr(c, "columns") and len(c.columns) > 1
        ]
        assert "uq_user_challenge" in uq_names

    def test_user_badges_unique_constraint(self):
        """user_badges debe tener UNIQUE(user_id, badge_id)."""
        table = Base.metadata.tables["user_badges"]
        uq_names = [
            c.name for c in table.constraints
            if hasattr(c, "columns") and len(c.columns) > 1
        ]
        assert "uq_user_badge" in uq_names

    def test_users_current_level_id_fk(self):
        """users.current_level_id debe tener FK a levels.id."""
        table = Base.metadata.tables["users"]
        fks = {str(fk.column) for fk in table.c.current_level_id.foreign_keys}
        assert "levels.id" in fks

    def test_challenges_category_id_fk(self):
        """challenges.category_id debe tener FK a categories.id."""
        table = Base.metadata.tables["challenges"]
        fks = {str(fk.column) for fk in table.c.category_id.foreign_keys}
        assert "categories.id" in fks

    def test_challenges_level_id_fk(self):
        """challenges.level_id debe tener FK a levels.id."""
        table = Base.metadata.tables["challenges"]
        fks = {str(fk.column) for fk in table.c.level_id.foreign_keys}
        assert "levels.id" in fks

    def test_levels_created_by_fk(self):
        """levels.created_by debe tener FK a users.id (circular, use_alter)."""
        table = Base.metadata.tables["levels"]
        fks = {str(fk.column) for fk in table.c.created_by.foreign_keys}
        assert "users.id" in fks


class TestModelInstantiation:
    """Verificar que los modelos se pueden instanciar."""

    def test_level_instance(self):
        level = Level(name="Test", display_order=99, min_points=0)
        assert level.name == "Test"
        assert level.display_order == 99
        assert level.min_points == 0

    def test_category_instance(self):
        cat = Category(name="TestCat", color_hex="#FFFFFF")
        assert cat.name == "TestCat"
        assert cat.color_hex == "#FFFFFF"

    def test_user_instance(self):
        user = User(
            email="test@test.com",
            password_hash="hash",
            name="Test",
            current_level_id=uuid.uuid4(),
        )
        assert user.email == "test@test.com"
        assert user.role == UserRole.student
        assert user.total_points == 0
        assert user.is_active is True

    def test_challenge_instance(self):
        ch = Challenge(
            title="Test",
            description="Test desc",
            category_id=uuid.uuid4(),
            level_id=uuid.uuid4(),
            difficulty=Difficulty.easy,
            challenge_type=ChallengeType.quiz,
            points=10,
            created_by=uuid.uuid4(),
        )
        assert ch.title == "Test"
        assert ch.challenge_type == ChallengeType.quiz

    def test_badge_instance(self):
        badge = Badge(
            name="Test Badge",
            description="Test",
            badge_type=BadgeType.achievement,
        )
        assert badge.name == "Test Badge"
        assert badge.badge_type == BadgeType.achievement

    def test_badge_rule_instance(self):
        rule = BadgeRule(
            badge_id=uuid.uuid4(),
            rule_type=RuleType.challenges_count,
            threshold=5,
        )
        assert rule.rule_type == RuleType.challenges_count
        assert rule.threshold == 5

    def test_completion_instance(self):
        comp = ChallengeCompletion(
            user_id=uuid.uuid4(),
            challenge_id=uuid.uuid4(),
            points_earned=10,
        )
        assert comp.points_earned == 10

    def test_user_badge_instance(self):
        ub = UserBadge(
            user_id=uuid.uuid4(),
            badge_id=uuid.uuid4(),
        )
        assert ub.awarded_by is None

    def test_quiz_detail_instance(self):
        qd = QuizDetail(challenge_id=uuid.uuid4())
        assert qd.challenge_id is not None

    def test_quiz_question_instance(self):
        qq = QuizQuestion(
            quiz_id=uuid.uuid4(),
            question_text="Pregunta?",
            options=["A", "B", "C"],
            correct_option_index=0,
            display_order=1,
        )
        assert qq.question_text == "Pregunta?"
        assert qq.correct_option_index == 0

    def test_code_completion_detail_instance(self):
        cc = CodeCompletionDetail(
            challenge_id=uuid.uuid4(),
            code_template="print({{1}})",
            expected_answers=["hello"],
            language="python",
        )
        assert cc.language == "python"

    def test_free_code_detail_instance(self):
        fc = FreeCodeDetail(
            challenge_id=uuid.uuid4(),
            instructions="Escribe codigo",
            language="javascript",
        )
        assert fc.gemini_prompt is None


class TestModelRepr:
    """Verificar que __repr__ funciona en todos los modelos."""

    def test_level_repr(self):
        level = Level(name="Novato", display_order=1, min_points=0)
        assert "Novato" in repr(level)

    def test_user_repr(self):
        user = User(
            email="test@test.com",
            password_hash="h",
            name="Test",
            current_level_id=uuid.uuid4(),
        )
        assert "test@test.com" in repr(user)

    def test_category_repr(self):
        cat = Category(name="HTML", color_hex="#E34F26")
        assert "HTML" in repr(cat)

    def test_challenge_repr(self):
        ch = Challenge(
            title="Quiz",
            description="d",
            category_id=uuid.uuid4(),
            level_id=uuid.uuid4(),
            difficulty=Difficulty.easy,
            challenge_type=ChallengeType.quiz,
            points=10,
            created_by=uuid.uuid4(),
        )
        assert "Quiz" in repr(ch)

    def test_badge_repr(self):
        badge = Badge(name="Primer paso", description="d", badge_type=BadgeType.achievement)
        assert "Primer paso" in repr(badge)
