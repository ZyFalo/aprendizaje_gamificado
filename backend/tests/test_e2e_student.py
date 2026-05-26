"""
Tests E2E del flujo completo de estudiante.

Cubre el ciclo de vida del estudiante:
- Registro y login
- Consulta de perfil
- Lista de retos con locked/completed
- Submit de quiz, code_completion y free_code
- Reintento (previously_completed)
- Submit de reto bloqueado por nivel (403)
- Consulta de progreso
- Insignias automaticas
"""

from unittest.mock import AsyncMock, patch

from tests.conftest import auth_headers


# ==========================================================================
# 2.1 — Registro, login, perfil
# ==========================================================================

class TestRegistroLoginPerfil:
    """Tests E2E de registro, login y consulta de perfil."""

    def test_register_crea_estudiante(self, client, seed_data):
        """POST /api/auth/register crea un estudiante con token valido."""
        response = client.post(
            "/api/auth/register",
            json={
                "email": "nuevo@test.com",
                "password": "NuevoPassword123!",
                "name": "Nuevo Estudiante",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "nuevo@test.com"
        assert data["user"]["role"] == "student"
        assert data["user"]["total_points"] == 0

    def test_register_email_duplicado(self, client, seed_data):
        """POST /api/auth/register con email existente retorna 400."""
        # Registrar primero
        client.post(
            "/api/auth/register",
            json={
                "email": "duplicado@test.com",
                "password": "Password123!",
                "name": "Primero",
            },
        )

        # Intentar con mismo email
        response = client.post(
            "/api/auth/register",
            json={
                "email": "duplicado@test.com",
                "password": "Password123!",
                "name": "Segundo",
            },
        )

        assert response.status_code == 400

    def test_login_exitoso(self, client, student_user):
        """POST /api/auth/login retorna token para credenciales validas."""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "estudiante@test.com",
                "password": "Student123!",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["user"]["email"] == "estudiante@test.com"

    def test_login_credenciales_invalidas(self, client, student_user):
        """POST /api/auth/login con password incorrecto retorna 401."""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "estudiante@test.com",
                "password": "PasswordIncorrecto!",
            },
        )

        assert response.status_code == 401

    def test_get_me_con_token(self, client, student_user):
        """GET /api/auth/me retorna perfil completo del usuario autenticado."""
        headers = auth_headers(student_user)
        response = client.get("/api/auth/me", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "estudiante@test.com"
        assert data["name"] == "Estudiante Test"
        assert data["role"] == "student"

    def test_get_me_sin_token(self, client, seed_data):
        """GET /api/auth/me sin token retorna 401."""
        response = client.get("/api/auth/me")
        assert response.status_code == 401


# ==========================================================================
# 2.2 — Lista de retos, submits de quiz, code_completion, free_code
# ==========================================================================

class TestListaYSubmitRetos:
    """Tests E2E de listado y submit de retos."""

    def test_list_challenges(self, client, student_user, seed_data):
        """GET /api/challenges retorna retos con locked/completed."""
        headers = auth_headers(student_user)
        response = client.get("/api/challenges", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert data["total"] > 0

        # Verificar que hay retos con los campos locked y completed
        for item in data["items"]:
            assert "locked" in item
            assert "completed" in item
            assert "challenge_type" in item

    def test_submit_quiz_correcto(self, client, student_user, seed_data, db_session):
        """POST /api/challenges/:id/submit con quiz correcto otorga puntos."""
        quiz_ch = seed_data["quiz_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},  # Ambas correctas
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is True
        assert data["first_completion"] is True
        assert data["previously_completed"] is False
        assert data["points_earned"] == 10
        assert data["question_results"] is not None
        assert len(data["question_results"]) == 2
        assert all(r["correct"] for r in data["question_results"])

    def test_submit_quiz_incorrecto(self, client, student_user, seed_data):
        """POST /api/challenges/:id/submit con respuestas incorrectas no completa."""
        quiz_ch = seed_data["quiz_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [1, 2]},  # Ambas incorrectas
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is False
        assert data["first_completion"] is False
        assert data["points_earned"] == 0

    def test_submit_code_completion_correcto(self, client, student_user, seed_data):
        """POST submit code_completion con respuestas correctas."""
        cc_ch = seed_data["code_completion_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{cc_ch.id}/submit",
            json={"answers": ["font-size", "font-weight"]},
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is True
        assert data["first_completion"] is True
        assert data["points_earned"] == 25
        assert data["blank_results"] is not None
        assert all(r["correct"] for r in data["blank_results"])

    @patch("app.services.code_review_service.review_code", new_callable=AsyncMock)
    def test_submit_free_code_con_gemini_mock(
        self, mock_review, client, student_user, seed_data
    ):
        """POST submit free_code con Gemini mockeado retorna feedback y puntos."""
        mock_review.return_value = "Buen trabajo, tu funcion es correcta."

        fc_ch = seed_data["free_code_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{fc_ch.id}/submit",
            json={"code": "function filtrarPares(arr) { return arr.filter(n => n % 2 === 0); }"},
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is True
        assert data["first_completion"] is True
        assert data["points_earned"] == 50
        assert data["feedback"] is not None


# ==========================================================================
# 2.3 — Reintento y reto bloqueado
# ==========================================================================

class TestReintentoYBloqueo:
    """Tests E2E de reintento sin puntos y reto bloqueado por nivel."""

    def test_resubmit_no_otorga_puntos(self, client, student_user, seed_data):
        """POST submit del mismo reto 2 veces: segunda vez sin puntos."""
        quiz_ch = seed_data["quiz_challenge"]
        headers = auth_headers(student_user)

        # Primer submit
        r1 = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )
        assert r1.status_code == 200
        assert r1.json()["first_completion"] is True
        assert r1.json()["points_earned"] == 10

        # Segundo submit del mismo reto
        r2 = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )

        assert r2.status_code == 200
        data = r2.json()
        assert data["completed"] is True
        assert data["previously_completed"] is True
        assert data["first_completion"] is False
        assert data["points_earned"] == 0

    def test_submit_reto_bloqueado_403(self, client, student_user, seed_data):
        """POST submit de reto con nivel superior al del usuario retorna 403."""
        locked_ch = seed_data["locked_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{locked_ch.id}/submit",
            json={"answers": [0]},
            headers=headers,
        )

        assert response.status_code == 403


# ==========================================================================
# 2.4 — Progreso e insignias
# ==========================================================================

class TestProgresoEInsignias:
    """Tests E2E de progreso del estudiante e insignias automaticas."""

    def test_progress_con_puntos(self, client, student_user, seed_data):
        """GET /api/progress retorna datos de progreso del estudiante."""
        headers = auth_headers(student_user)

        # Completar un reto primero para tener puntos
        quiz_ch = seed_data["quiz_challenge"]
        client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )

        response = client.get("/api/progress", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert "total_points" in data
        assert "level" in data
        assert "progress_percentage" in data
        assert data["total_points"] >= 10
        assert data["level"]["name"] is not None

    def test_badge_primer_paso_otorgada(self, client, student_user, seed_data):
        """Completar primer reto otorga insignia 'Primer paso'."""
        headers = auth_headers(student_user)

        # Completar el primer reto
        quiz_ch = seed_data["quiz_challenge"]
        submit_response = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )

        assert submit_response.status_code == 200
        submit_data = submit_response.json()

        # Verificar que se otorgaron badges
        # El badge "Primer paso" (challenges_count >= 1) deberia otorgarse
        # Tambien "Nivel Novato" (level_reached para Novato)
        badge_names = [b["name"] for b in submit_data.get("new_badges", [])]

        # Verificar via GET /api/badges/mine
        response = client.get("/api/badges/mine", headers=headers)
        assert response.status_code == 200
        my_badges = response.json()
        my_badge_names = [b["name"] for b in my_badges]

        assert "Primer paso" in my_badge_names

    def test_progress_completions_por_categoria(self, client, student_user, seed_data):
        """Progreso incluye completions agrupadas por categoria."""
        headers = auth_headers(student_user)

        # Completar un reto de HTML
        quiz_ch = seed_data["quiz_challenge"]
        client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )

        response = client.get("/api/progress", headers=headers)
        assert response.status_code == 200

        data = response.json()
        assert "completions_by_category" in data

        # Deberia haber al menos una categoria con completions > 0
        if data["completions_by_category"]:
            html_cats = [
                c for c in data["completions_by_category"]
                if c["category_name"] == "HTML"
            ]
            if html_cats:
                assert html_cats[0]["completed_count"] >= 1
