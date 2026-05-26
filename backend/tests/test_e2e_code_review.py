"""
Tests E2E de revision de codigo con Gemini mockeado.

Cubre:
- Revision exitosa con mock de Gemini
- Codigo <10 chars retorna 422
- Gemini falla retorna 503
- Submit free_code con Gemini mockeado
"""

from unittest.mock import AsyncMock, patch

from tests.conftest import auth_headers


class TestCodeReviewEndpoint:
    """Tests E2E del endpoint /api/code-review."""

    @patch("app.routers.code_review.review_code", new_callable=AsyncMock)
    def test_review_success(self, mock_review, client, student_user, seed_data):
        """POST /api/code-review con Gemini mockeado retorna feedback."""
        mock_review.return_value = (
            "Tu codigo es claro y funcional. "
            "Considera usar nombres de variables mas descriptivos."
        )

        headers = auth_headers(student_user)
        response = client.post(
            "/api/code-review",
            json={
                "code": "function sumar(a, b) { return a + b; }",
                "language": "javascript",
            },
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "feedback" in data
        assert len(data["feedback"]) > 0
        assert "Tu codigo" in data["feedback"]

    def test_review_short_code_422(self, client, student_user, seed_data):
        """POST /api/code-review con codigo <10 chars retorna 422."""
        headers = auth_headers(student_user)

        response = client.post(
            "/api/code-review",
            json={
                "code": "x = 1",
                "language": "python",
            },
            headers=headers,
        )

        assert response.status_code == 422

    @patch("app.routers.code_review.review_code", new_callable=AsyncMock)
    def test_review_gemini_fail_503(self, mock_review, client, student_user, seed_data):
        """POST /api/code-review cuando Gemini falla retorna 503."""
        from fastapi import HTTPException, status

        mock_review.side_effect = HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de revision no esta disponible en este momento.",
        )

        headers = auth_headers(student_user)
        response = client.post(
            "/api/code-review",
            json={
                "code": "function calcular(a, b) { return a * b + a / b; }",
                "language": "javascript",
            },
            headers=headers,
        )

        assert response.status_code == 503

    def test_review_sin_auth_401(self, client, seed_data):
        """POST /api/code-review sin autenticacion retorna 401."""
        response = client.post(
            "/api/code-review",
            json={
                "code": "print('Hello World desde Python')",
                "language": "python",
            },
        )

        assert response.status_code == 401


class TestFreeCodeSubmitConGemini:
    """Tests E2E de submit free_code con Gemini mockeado."""

    @patch("app.services.code_review_service.review_code", new_callable=AsyncMock)
    def test_free_code_submit_with_gemini(
        self, mock_review, client, student_user, seed_data
    ):
        """POST submit free_code con Gemini mockeado retorna feedback + puntos."""
        mock_review.return_value = (
            "Excelente implementacion del filtrado. "
            "Tu funcion usa filter() correctamente."
        )

        fc_ch = seed_data["free_code_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{fc_ch.id}/submit",
            json={
                "code": "function filtrarPares(arr) { return arr.filter(n => n % 2 === 0); }",
            },
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is True
        assert data["first_completion"] is True
        assert data["points_earned"] == 50
        assert data["feedback"] is not None
        assert "Excelente" in data["feedback"]

    @patch("app.services.code_review_service.review_code", new_callable=AsyncMock)
    def test_free_code_submit_gemini_falla_aun_otorga_puntos(
        self, mock_review, client, student_user, seed_data
    ):
        """Si Gemini falla, free_code aun otorga puntos (con feedback de error)."""
        mock_review.side_effect = Exception("Gemini timeout")

        fc_ch = seed_data["free_code_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{fc_ch.id}/submit",
            json={
                "code": "function filtrarPares(arr) { return arr.filter(n => n % 2 === 0); }",
            },
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["completed"] is True
        assert data["first_completion"] is True
        assert data["points_earned"] == 50
        # Feedback deberia contener mensaje de error generico
        assert data["feedback"] is not None
        assert "no esta disponible" in data["feedback"]

    def test_free_code_submit_codigo_corto_422(
        self, client, student_user, seed_data
    ):
        """POST submit free_code con codigo <10 chars retorna 422."""
        fc_ch = seed_data["free_code_challenge"]
        headers = auth_headers(student_user)

        response = client.post(
            f"/api/challenges/{fc_ch.id}/submit",
            json={"code": "x=1"},
            headers=headers,
        )

        assert response.status_code == 422
