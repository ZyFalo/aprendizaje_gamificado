"""
Tests unitarios para challenge_service.submit.

Cubre:
- Quiz: exitoso, fallo con question_results
- Code completion: exitoso, fallo con blank_results
- Free code: exitoso, Gemini falla
- ON CONFLICT: first_completion vs previously_completed
- Validacion de nivel (403)
"""

import uuid
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from app.models.enums import ChallengeType, Difficulty
from app.schemas.submit import (
    SubmitCodeCompletionRequest,
    SubmitFreeCodeRequest,
    SubmitQuizRequest,
)


# ---- Helpers ----

def make_challenge(
    challenge_type=ChallengeType.quiz,
    points=10,
    level_id=None,
    is_active=True,
):
    """Crea un mock de Challenge."""
    ch = MagicMock()
    ch.id = uuid.uuid4()
    ch.title = "Test Challenge"
    ch.challenge_type = challenge_type
    ch.points = points
    ch.level_id = level_id or uuid.uuid4()
    ch.is_active = is_active
    return ch


def make_level(display_order=1, min_points=0, name="Novato"):
    """Crea un mock de Level."""
    level = MagicMock()
    level.id = uuid.uuid4()
    level.name = name
    level.display_order = display_order
    level.min_points = min_points
    return level


def make_user(current_level_id=None, total_points=0):
    """Crea un mock de User."""
    user = MagicMock()
    user.id = uuid.uuid4()
    user.total_points = total_points
    user.current_level_id = current_level_id or uuid.uuid4()
    return user


class TestValidateQuiz:
    """Tests para validacion de quiz en submit."""

    def test_quiz_todas_correctas(self):
        """Todas las respuestas correctas retorna completed=True."""
        from app.services.challenge_service import _validate_quiz

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz)

        # Mock quiz_detail y questions
        quiz_detail = MagicMock()
        quiz_detail.id = uuid.uuid4()

        q1 = MagicMock()
        q1.correct_option_index = 2
        q1.display_order = 0

        q2 = MagicMock()
        q2.correct_option_index = 0
        q2.display_order = 1

        db.query.return_value.filter.return_value.first.return_value = quiz_detail
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [q1, q2]

        body = SubmitQuizRequest(answers=[2, 0])
        completed, results = _validate_quiz(db, challenge, body)

        assert completed is True
        assert len(results) == 2
        assert all(r.correct for r in results)

    def test_quiz_fallo_parcial(self):
        """Respuestas parciales retorna completed=False con question_results."""
        from app.services.challenge_service import _validate_quiz

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz)

        quiz_detail = MagicMock()
        quiz_detail.id = uuid.uuid4()

        q1 = MagicMock()
        q1.correct_option_index = 2
        q1.display_order = 0

        q2 = MagicMock()
        q2.correct_option_index = 0
        q2.display_order = 1

        db.query.return_value.filter.return_value.first.return_value = quiz_detail
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [q1, q2]

        body = SubmitQuizRequest(answers=[2, 3])  # segunda incorrecta
        completed, results = _validate_quiz(db, challenge, body)

        assert completed is False
        assert results[0].correct is True
        assert results[1].correct is False

    def test_quiz_numero_respuestas_incorrecto(self):
        """Numero incorrecto de respuestas lanza 422."""
        from app.services.challenge_service import _validate_quiz
        from fastapi import HTTPException

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz)

        quiz_detail = MagicMock()
        quiz_detail.id = uuid.uuid4()

        q1 = MagicMock()
        q1.correct_option_index = 0
        q1.display_order = 0

        db.query.return_value.filter.return_value.first.return_value = quiz_detail
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [q1]

        body = SubmitQuizRequest(answers=[0, 1, 2])  # 3 respuestas para 1 pregunta

        with pytest.raises(HTTPException) as exc_info:
            _validate_quiz(db, challenge, body)
        assert exc_info.value.status_code == 422


class TestValidateCodeCompletion:
    """Tests para validacion de code_completion en submit."""

    def test_code_completion_exitoso(self):
        """Todos los blanks correctos retorna completed=True."""
        from app.services.challenge_service import _validate_code_completion

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.code_completion)

        cc_detail = MagicMock()
        cc_detail.expected_answers = ["print", "Hello"]

        db.query.return_value.filter.return_value.first.return_value = cc_detail

        body = SubmitCodeCompletionRequest(answers=["print", "Hello"])
        completed, results = _validate_code_completion(db, challenge, body)

        assert completed is True
        assert all(r.correct for r in results)

    def test_code_completion_fallo(self):
        """Blanks incorrectos retorna completed=False con blank_results."""
        from app.services.challenge_service import _validate_code_completion

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.code_completion)

        cc_detail = MagicMock()
        cc_detail.expected_answers = ["print", "Hello"]

        db.query.return_value.filter.return_value.first.return_value = cc_detail

        body = SubmitCodeCompletionRequest(answers=["print", "World"])
        completed, results = _validate_code_completion(db, challenge, body)

        assert completed is False
        assert results[0].correct is True
        assert results[1].correct is False

    def test_code_completion_trim_whitespace(self):
        """El trim de espacios se aplica en la comparacion."""
        from app.services.challenge_service import _validate_code_completion

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.code_completion)

        cc_detail = MagicMock()
        cc_detail.expected_answers = ["print"]

        db.query.return_value.filter.return_value.first.return_value = cc_detail

        body = SubmitCodeCompletionRequest(answers=["  print  "])
        completed, results = _validate_code_completion(db, challenge, body)

        assert completed is True


class TestValidateFreeCode:
    """Tests para validacion de free_code en submit."""

    @pytest.mark.asyncio
    async def test_free_code_exitoso(self):
        """Codigo valido con Gemini exitoso retorna completed=True con feedback."""
        from app.services.challenge_service import _validate_free_code

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.free_code)
        user_level = make_level()

        fc_detail = MagicMock()
        fc_detail.instructions = "Escribe un hola mundo"
        fc_detail.language = "python"
        db.query.return_value.filter.return_value.first.return_value = fc_detail

        body = SubmitFreeCodeRequest(code="print('Hello World')")

        with patch("app.services.challenge_service.review_code", new_callable=AsyncMock) as mock_review:
            mock_review.return_value = "Buen trabajo, tu codigo es correcto."
            completed, feedback = await _validate_free_code(db, challenge, body, user_level)

        assert completed is True
        assert "Buen trabajo" in feedback

    @pytest.mark.asyncio
    async def test_free_code_gemini_falla(self):
        """Si Gemini falla, retorna completed=True con mensaje de error."""
        from app.services.challenge_service import _validate_free_code

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.free_code)
        user_level = make_level()

        fc_detail = MagicMock()
        fc_detail.instructions = "Escribe algo"
        fc_detail.language = "python"
        db.query.return_value.filter.return_value.first.return_value = fc_detail

        body = SubmitFreeCodeRequest(code="print('Hello World')")

        with patch("app.services.challenge_service.review_code", new_callable=AsyncMock) as mock_review:
            mock_review.side_effect = Exception("Gemini error")
            completed, feedback = await _validate_free_code(db, challenge, body, user_level)

        assert completed is True
        assert "no esta disponible" in feedback

    @pytest.mark.asyncio
    async def test_free_code_codigo_insuficiente(self):
        """Codigo < 10 chars no-whitespace lanza 422."""
        from app.services.challenge_service import _validate_free_code
        from fastapi import HTTPException

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.free_code)
        user_level = make_level()

        body = SubmitFreeCodeRequest(code="hi")

        with pytest.raises(HTTPException) as exc_info:
            await _validate_free_code(db, challenge, body, user_level)
        assert exc_info.value.status_code == 422


class TestSubmitOnConflict:
    """Tests para logica ON CONFLICT en submit."""

    @pytest.mark.asyncio
    async def test_first_completion_otorga_puntos(self):
        """Primera completion: first_completion=True, puntos otorgados."""
        from app.services.challenge_service import submit

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz, points=25)
        user_level = make_level(display_order=5)
        challenge_level = make_level(display_order=1)
        user = make_user(total_points=100, current_level_id=user_level.id)

        # Mock queries
        # query(Challenge).filter(...).first() -> challenge
        # query(Level).filter(Level.id == challenge.level_id) -> challenge_level
        # query(Level).filter(Level.id == user.current_level_id) -> user_level
        def side_effect_query(model):
            mock_q = MagicMock()
            return mock_q

        db.query.side_effect = side_effect_query
        db.query.return_value.filter.return_value.first.side_effect = [
            challenge,        # challenge lookup
            challenge_level,  # challenge level
            user_level,       # user level
        ]

        # Mock quiz validation
        quiz_detail = MagicMock()
        quiz_detail.id = uuid.uuid4()
        q1 = MagicMock()
        q1.correct_option_index = 0
        q1.display_order = 0

        # Mock ON CONFLICT result
        mock_result = MagicMock()
        mock_result.rowcount = 1
        db.execute.return_value = mock_result

        body = SubmitQuizRequest(answers=[0])

        with patch("app.services.challenge_service._validate_quiz") as mock_vq, \
             patch("app.services.challenge_service.recalculate_level") as mock_recalc, \
             patch("app.services.challenge_service.badge_evaluate") as mock_badge:

            mock_vq.return_value = (True, [])
            mock_recalc.return_value = None
            mock_badge.return_value = []

            result = await submit(db, user, challenge.id, body)

        assert result.completed is True
        assert result.first_completion is True
        assert result.points_earned == 25

    @pytest.mark.asyncio
    async def test_previously_completed_sin_puntos(self):
        """Reto ya completado: first_completion=False, puntos=0."""
        from app.services.challenge_service import submit

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz, points=25)
        user_level = make_level(display_order=5)
        challenge_level = make_level(display_order=1)
        user = make_user(total_points=100, current_level_id=user_level.id)

        db.query.return_value.filter.return_value.first.side_effect = [
            challenge,
            challenge_level,
            user_level,
        ]

        # ON CONFLICT: rowcount=0 (ya existe)
        mock_result = MagicMock()
        mock_result.rowcount = 0
        db.execute.return_value = mock_result

        body = SubmitQuizRequest(answers=[0])

        with patch("app.services.challenge_service._validate_quiz") as mock_vq:
            mock_vq.return_value = (True, [])

            result = await submit(db, user, challenge.id, body)

        assert result.completed is True
        assert result.previously_completed is True
        assert result.first_completion is False
        assert result.points_earned == 0


class TestSubmitNivelValidation:
    """Tests para validacion de nivel en submit."""

    @pytest.mark.asyncio
    async def test_nivel_insuficiente_403(self):
        """Reto bloqueado por nivel retorna 403."""
        from app.services.challenge_service import submit
        from fastapi import HTTPException

        db = MagicMock()
        challenge = make_challenge(challenge_type=ChallengeType.quiz)
        challenge_level = make_level(display_order=5)  # Nivel alto
        user_level = make_level(display_order=1)        # Nivel bajo
        user = make_user(current_level_id=user_level.id)

        db.query.return_value.filter.return_value.first.side_effect = [
            challenge,
            challenge_level,
            user_level,
        ]

        body = SubmitQuizRequest(answers=[0])

        with pytest.raises(HTTPException) as exc_info:
            await submit(db, user, challenge.id, body)

        assert exc_info.value.status_code == 403
        assert "nivel suficiente" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_reto_no_encontrado_404(self):
        """Reto inexistente retorna 404."""
        from app.services.challenge_service import submit
        from fastapi import HTTPException

        db = MagicMock()
        user = make_user()

        db.query.return_value.filter.return_value.first.return_value = None

        body = SubmitQuizRequest(answers=[0])

        with pytest.raises(HTTPException) as exc_info:
            await submit(db, user, uuid.uuid4(), body)

        assert exc_info.value.status_code == 404
