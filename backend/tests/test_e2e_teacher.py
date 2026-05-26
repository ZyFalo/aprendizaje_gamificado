"""
Tests E2E del flujo completo de docente.

Cubre:
- Crear reto quiz con preguntas anidadas
- Listar estudiantes con datos enriquecidos
- Ver progreso de un estudiante
- Ver completions de un estudiante
- Otorgar insignia manualmente
"""

from tests.conftest import auth_headers


class TestDocenteCreaReto:
    """Tests E2E de creacion de retos por un docente."""

    def test_create_quiz_challenge(self, client, teacher_user, seed_data):
        """POST /api/challenges crea quiz con preguntas anidadas."""
        headers = auth_headers(teacher_user)

        html_cat = seed_data["categories"]["HTML"]
        novato = seed_data["levels"]["Novato"]

        response = client.post(
            "/api/challenges",
            json={
                "title": "Quiz de listas HTML",
                "description": "Preguntas sobre listas en HTML.",
                "category_id": str(html_cat.id),
                "level_id": str(novato.id),
                "difficulty": "easy",
                "challenge_type": "quiz",
                "points": 15,
                "questions": [
                    {
                        "question_text": "Cual etiqueta crea una lista ordenada?",
                        "options": ["<ol>", "<ul>", "<li>", "<dl>"],
                        "correct_option_index": 0,
                        "display_order": 1,
                    },
                    {
                        "question_text": "Cual etiqueta crea un elemento de lista?",
                        "options": ["<li>", "<il>", "<list>", "<item>"],
                        "correct_option_index": 0,
                        "display_order": 2,
                    },
                ],
            },
            headers=headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Quiz de listas HTML"
        assert data["challenge_type"] == "quiz"
        assert data["points"] == 15
        assert data["questions"] is not None
        assert len(data["questions"]) == 2

    def test_create_code_completion_challenge(self, client, teacher_user, seed_data):
        """POST /api/challenges crea reto code_completion."""
        headers = auth_headers(teacher_user)

        js_cat = seed_data["categories"]["JavaScript"]
        novato = seed_data["levels"]["Novato"]

        response = client.post(
            "/api/challenges",
            json={
                "title": "Completar funcion JS",
                "description": "Completa los blancos.",
                "category_id": str(js_cat.id),
                "level_id": str(novato.id),
                "difficulty": "medium",
                "challenge_type": "code_completion",
                "points": 20,
                "code_template": "{{1}}.log('Hola');",
                "expected_answers": ["console"],
                "language": "javascript",
            },
            headers=headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["challenge_type"] == "code_completion"
        assert data["code_template"] is not None

    def test_create_quiz_sin_preguntas_422(self, client, teacher_user, seed_data):
        """POST /api/challenges tipo quiz sin preguntas retorna 422."""
        headers = auth_headers(teacher_user)

        html_cat = seed_data["categories"]["HTML"]
        novato = seed_data["levels"]["Novato"]

        response = client.post(
            "/api/challenges",
            json={
                "title": "Quiz sin preguntas",
                "description": "No tiene preguntas.",
                "category_id": str(html_cat.id),
                "level_id": str(novato.id),
                "difficulty": "easy",
                "challenge_type": "quiz",
                "points": 10,
                "questions": [],
            },
            headers=headers,
        )

        assert response.status_code == 422

    def test_student_no_puede_crear_reto(self, client, student_user, seed_data):
        """Un estudiante no puede crear retos (403)."""
        headers = auth_headers(student_user)

        html_cat = seed_data["categories"]["HTML"]
        novato = seed_data["levels"]["Novato"]

        response = client.post(
            "/api/challenges",
            json={
                "title": "Intento de estudiante",
                "description": "No deberia funcionar.",
                "category_id": str(html_cat.id),
                "level_id": str(novato.id),
                "difficulty": "easy",
                "challenge_type": "quiz",
                "points": 10,
                "questions": [
                    {
                        "question_text": "Pregunta?",
                        "options": ["A", "B"],
                        "correct_option_index": 0,
                        "display_order": 1,
                    }
                ],
            },
            headers=headers,
        )

        assert response.status_code == 403


class TestDocenteVeEstudiantes:
    """Tests E2E de consulta de estudiantes por un docente."""

    def test_list_students(self, client, teacher_user, student_user, seed_data):
        """GET /api/users?role=student retorna estudiantes con datos enriquecidos."""
        headers = auth_headers(teacher_user)

        response = client.get(
            "/api/users?role=student",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data

        # Deberia haber al menos un estudiante
        assert data["total"] >= 1

        for item in data["items"]:
            assert "level_name" in item
            assert "total_points" in item
            assert "completions_count" in item
            assert item["role"] == "student"

    def test_student_progress(self, client, teacher_user, student_user, seed_data):
        """GET /api/progress/:user_id retorna progreso de un estudiante."""
        headers = auth_headers(teacher_user)

        response = client.get(
            f"/api/progress/{student_user.id}",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_points" in data
        assert "level" in data
        assert "progress_percentage" in data
        assert "completions_by_category" in data
        assert "badges" in data

    def test_student_completions(self, client, teacher_user, student_user, seed_data):
        """GET /api/users/:id/completions retorna completions de un estudiante."""
        # Primero, el estudiante completa un reto
        student_headers = auth_headers(student_user)
        quiz_ch = seed_data["quiz_challenge"]
        client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=student_headers,
        )

        # El docente consulta completions
        teacher_headers = auth_headers(teacher_user)
        response = client.get(
            f"/api/users/{student_user.id}/completions",
            headers=teacher_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert data["total"] >= 1

        if data["items"]:
            completion = data["items"][0]
            assert "challenge_id" in completion
            assert "title" in completion
            assert "points_earned" in completion

    def test_student_no_puede_ver_otros_estudiantes(self, client, student_user, seed_data):
        """Un estudiante no puede listar usuarios (403)."""
        headers = auth_headers(student_user)
        response = client.get("/api/users", headers=headers)
        assert response.status_code == 403


class TestDocenteOtorgaInsignia:
    """Tests E2E de otorgamiento manual de insignias."""

    def test_award_badge_manually(self, client, teacher_user, student_user, seed_data):
        """POST /api/badges/:id/award/:user_id otorga insignia manualmente."""
        headers = auth_headers(teacher_user)
        badge = seed_data["badge_manual"]

        response = client.post(
            f"/api/badges/{badge.id}/award/{student_user.id}",
            headers=headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert "detail" in data

        # Verificar que el estudiante ahora tiene la insignia
        student_headers = auth_headers(student_user)
        badges_response = client.get("/api/badges/mine", headers=student_headers)
        assert badges_response.status_code == 200

        my_badges = badges_response.json()
        badge_names = [b["name"] for b in my_badges]
        assert "Estrella del dia" in badge_names

    def test_award_badge_duplicado_409(self, client, teacher_user, student_user, seed_data):
        """POST /api/badges/:id/award/:user_id duplicado retorna 409."""
        headers = auth_headers(teacher_user)
        badge = seed_data["badge_manual"]

        # Primera vez
        r1 = client.post(
            f"/api/badges/{badge.id}/award/{student_user.id}",
            headers=headers,
        )
        assert r1.status_code == 201

        # Segunda vez
        r2 = client.post(
            f"/api/badges/{badge.id}/award/{student_user.id}",
            headers=headers,
        )
        assert r2.status_code == 409

    def test_student_no_puede_otorgar_insignia(self, client, student_user, seed_data):
        """Un estudiante no puede otorgar insignias (403)."""
        headers = auth_headers(student_user)
        badge = seed_data["badge_manual"]

        response = client.post(
            f"/api/badges/{badge.id}/award/{student_user.id}",
            headers=headers,
        )

        assert response.status_code == 403
