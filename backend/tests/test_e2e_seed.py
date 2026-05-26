"""
Tests E2E de verificacion del seed.

Verifica que el seed (ejecutado via fixture seed_data) crea todos los datos
esperados segun el PRD:
- 1 admin con role=admin
- 5 niveles con nombres y min_points correctos
- 4 categorias con color_hex correctos
- Retos de los 3 tipos con tablas hijas
- Insignias con badge_rules apuntando a niveles/categorias correctos
"""

from app.models import (
    Badge,
    BadgeRule,
    Category,
    Challenge,
    CodeCompletionDetail,
    FreeCodeDetail,
    Level,
    QuizDetail,
    QuizQuestion,
    User,
)
from app.models.enums import (
    BadgeType,
    ChallengeType,
    RuleType,
    UserRole,
)


class TestSeedAdmin:
    """Verificacion del admin creado por el seed."""

    def test_seed_admin_exists(self, db_session, seed_data):
        """El seed crea un admin con role=admin y el email configurado."""
        admin = (
            db_session.query(User)
            .filter(User.role == UserRole.admin)
            .first()
        )

        assert admin is not None
        assert admin.role == UserRole.admin
        assert admin.email == "admin@test.com"
        assert admin.is_active is True
        assert admin.name == "Administrador"

    def test_seed_admin_has_initial_level(self, db_session, seed_data):
        """El admin tiene current_level_id apuntando a un nivel valido."""
        admin = (
            db_session.query(User)
            .filter(User.role == UserRole.admin)
            .first()
        )

        assert admin.current_level_id is not None

        level = (
            db_session.query(Level)
            .filter(Level.id == admin.current_level_id)
            .first()
        )
        assert level is not None
        assert level.min_points == 0  # Nivel Novato


class TestSeedLevels:
    """Verificacion de los niveles creados por el seed."""

    def test_seed_5_niveles(self, db_session, seed_data):
        """El seed crea exactamente 5 niveles activos."""
        levels = db_session.query(Level).filter(Level.is_active == True).all()
        assert len(levels) == 5

    def test_seed_niveles_nombres_correctos(self, db_session, seed_data):
        """Los niveles tienen los nombres esperados."""
        levels = db_session.query(Level).filter(Level.is_active == True).all()
        names = {l.name for l in levels}

        expected_names = {"Novato", "Aprendiz", "Intermedio", "Avanzado", "Experto"}
        assert names == expected_names

    def test_seed_niveles_min_points_correctos(self, db_session, seed_data):
        """Los niveles tienen los min_points esperados."""
        levels = (
            db_session.query(Level)
            .filter(Level.is_active == True)
            .order_by(Level.display_order)
            .all()
        )

        expected_points = {
            "Novato": 0,
            "Aprendiz": 50,
            "Intermedio": 150,
            "Avanzado": 350,
            "Experto": 600,
        }

        for level in levels:
            assert level.min_points == expected_points[level.name], (
                f"Nivel {level.name}: min_points esperado={expected_points[level.name]}, "
                f"actual={level.min_points}"
            )

    def test_seed_niveles_display_order_secuencial(self, db_session, seed_data):
        """Los niveles tienen display_order secuencial 1-5."""
        levels = (
            db_session.query(Level)
            .filter(Level.is_active == True)
            .order_by(Level.display_order)
            .all()
        )

        for i, level in enumerate(levels):
            assert level.display_order == i + 1


class TestSeedCategories:
    """Verificacion de las categorias creadas por el seed."""

    def test_seed_4_categorias(self, db_session, seed_data):
        """El seed crea exactamente 4 categorias activas."""
        categories = (
            db_session.query(Category)
            .filter(Category.is_active == True)
            .all()
        )
        assert len(categories) == 4

    def test_seed_categorias_nombres_correctos(self, db_session, seed_data):
        """Las categorias tienen los nombres esperados."""
        categories = db_session.query(Category).filter(Category.is_active == True).all()
        names = {c.name for c in categories}

        expected_names = {"HTML", "CSS", "JavaScript", "Python"}
        assert names == expected_names

    def test_seed_categorias_color_hex_correctos(self, db_session, seed_data):
        """Las categorias tienen los color_hex esperados."""
        expected_colors = {
            "HTML": "#E34F26",
            "CSS": "#1572B6",
            "JavaScript": "#F7DF1E",
            "Python": "#3776AB",
        }

        categories = db_session.query(Category).filter(Category.is_active == True).all()

        for cat in categories:
            assert cat.color_hex == expected_colors[cat.name], (
                f"Categoria {cat.name}: color esperado={expected_colors[cat.name]}, "
                f"actual={cat.color_hex}"
            )


class TestSeedChallenges:
    """Verificacion de los retos creados por el seed."""

    def test_seed_retos_quiz_existen(self, db_session, seed_data):
        """El seed crea al menos 1 reto tipo quiz."""
        quiz_count = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.quiz,
                Challenge.is_active == True,
            )
            .count()
        )
        assert quiz_count >= 1

    def test_seed_retos_code_completion_existen(self, db_session, seed_data):
        """El seed crea al menos 1 reto tipo code_completion."""
        cc_count = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.code_completion,
                Challenge.is_active == True,
            )
            .count()
        )
        assert cc_count >= 1

    def test_seed_retos_free_code_existen(self, db_session, seed_data):
        """El seed crea al menos 1 reto tipo free_code."""
        fc_count = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.free_code,
                Challenge.is_active == True,
            )
            .count()
        )
        assert fc_count >= 1

    def test_seed_quiz_tiene_preguntas(self, db_session, seed_data):
        """Los retos quiz tienen quiz_details con preguntas (quiz_questions)."""
        quiz_challenge = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.quiz,
                Challenge.is_active == True,
            )
            .first()
        )
        assert quiz_challenge is not None

        quiz_detail = (
            db_session.query(QuizDetail)
            .filter(QuizDetail.challenge_id == quiz_challenge.id)
            .first()
        )
        assert quiz_detail is not None

        questions = (
            db_session.query(QuizQuestion)
            .filter(QuizQuestion.quiz_id == quiz_detail.id)
            .all()
        )
        assert len(questions) >= 1

        # Verificar estructura de las preguntas
        for q in questions:
            assert q.question_text is not None
            assert q.options is not None
            assert len(q.options) >= 2
            assert q.correct_option_index >= 0

    def test_seed_code_completion_tiene_detalle(self, db_session, seed_data):
        """Los retos code_completion tienen code_completion_details."""
        cc_challenge = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.code_completion,
                Challenge.is_active == True,
            )
            .first()
        )
        assert cc_challenge is not None

        cc_detail = (
            db_session.query(CodeCompletionDetail)
            .filter(CodeCompletionDetail.challenge_id == cc_challenge.id)
            .first()
        )
        assert cc_detail is not None
        assert cc_detail.code_template is not None
        assert cc_detail.expected_answers is not None
        assert len(cc_detail.expected_answers) >= 1

    def test_seed_free_code_tiene_detalle(self, db_session, seed_data):
        """Los retos free_code tienen free_code_details."""
        fc_challenge = (
            db_session.query(Challenge)
            .filter(
                Challenge.challenge_type == ChallengeType.free_code,
                Challenge.is_active == True,
            )
            .first()
        )
        assert fc_challenge is not None

        fc_detail = (
            db_session.query(FreeCodeDetail)
            .filter(FreeCodeDetail.challenge_id == fc_challenge.id)
            .first()
        )
        assert fc_detail is not None
        assert fc_detail.instructions is not None
        assert fc_detail.language is not None

    def test_seed_retos_created_by_admin(self, db_session, seed_data):
        """Todos los retos fueron creados por el admin."""
        admin = (
            db_session.query(User)
            .filter(User.role == UserRole.admin)
            .first()
        )

        challenges = (
            db_session.query(Challenge)
            .filter(Challenge.is_active == True)
            .all()
        )

        for ch in challenges:
            assert ch.created_by == admin.id


class TestSeedBadges:
    """Verificacion de las insignias creadas por el seed."""

    def test_seed_insignia_primer_paso(self, db_session, seed_data):
        """Existe insignia 'Primer paso' con regla challenges_count >= 1."""
        badge = (
            db_session.query(Badge)
            .filter(Badge.name == "Primer paso")
            .first()
        )
        assert badge is not None
        assert badge.badge_type == BadgeType.achievement
        assert badge.is_active is True

        rules = (
            db_session.query(BadgeRule)
            .filter(BadgeRule.badge_id == badge.id)
            .all()
        )
        assert len(rules) >= 1
        assert rules[0].rule_type == RuleType.challenges_count
        assert rules[0].threshold == 1

    def test_seed_insignia_racha(self, db_session, seed_data):
        """Existe insignia 'Racha de 5' con regla challenges_count >= 5."""
        badge = (
            db_session.query(Badge)
            .filter(Badge.name == "Racha de 5")
            .first()
        )
        assert badge is not None
        assert badge.badge_type == BadgeType.achievement

        rules = (
            db_session.query(BadgeRule)
            .filter(BadgeRule.badge_id == badge.id)
            .all()
        )
        assert len(rules) >= 1
        assert rules[0].rule_type == RuleType.challenges_count
        assert rules[0].threshold == 5

    def test_seed_insignias_por_nivel(self, db_session, seed_data):
        """Existen insignias de tipo level para cada nivel."""
        level_badges = (
            db_session.query(Badge)
            .filter(Badge.badge_type == BadgeType.level)
            .all()
        )

        level_badge_names = {b.name for b in level_badges}

        # Deberia haber "Nivel Novato", "Nivel Aprendiz", etc.
        expected_names = {
            "Nivel Novato",
            "Nivel Aprendiz",
            "Nivel Intermedio",
            "Nivel Avanzado",
            "Nivel Experto",
        }

        assert expected_names == level_badge_names

        # Verificar que cada una tiene una regla level_reached
        for badge in level_badges:
            rules = (
                db_session.query(BadgeRule)
                .filter(BadgeRule.badge_id == badge.id)
                .all()
            )
            assert len(rules) >= 1
            assert rules[0].rule_type == RuleType.level_reached
            assert rules[0].level_id is not None

            # El level_id debe ser un nivel existente
            level = (
                db_session.query(Level)
                .filter(Level.id == rules[0].level_id)
                .first()
            )
            assert level is not None

    def test_seed_insignias_por_categoria(self, db_session, seed_data):
        """Existen insignias de tipo category para cada categoria."""
        cat_badges = (
            db_session.query(Badge)
            .filter(Badge.badge_type == BadgeType.category)
            .all()
        )

        cat_badge_names = {b.name for b in cat_badges}

        expected_names = {
            "Maestro de HTML",
            "Maestro de CSS",
            "Maestro de JavaScript",
            "Maestro de Python",
        }

        assert expected_names == cat_badge_names

        # Verificar que cada una tiene una regla category_completed
        for badge in cat_badges:
            rules = (
                db_session.query(BadgeRule)
                .filter(BadgeRule.badge_id == badge.id)
                .all()
            )
            assert len(rules) >= 1
            assert rules[0].rule_type == RuleType.category_completed
            assert rules[0].category_id is not None
            assert rules[0].threshold == 5

            # El category_id debe ser una categoria existente
            category = (
                db_session.query(Category)
                .filter(Category.id == rules[0].category_id)
                .first()
            )
            assert category is not None

    def test_seed_total_insignias(self, db_session, seed_data):
        """El seed crea el numero correcto de insignias."""
        total_badges = db_session.query(Badge).count()

        # 2 achievement + 5 level + 4 category + 1 manual = 12
        assert total_badges >= 12
