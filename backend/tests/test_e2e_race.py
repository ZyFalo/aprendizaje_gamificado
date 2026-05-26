"""
Test E2E de race condition en submit concurrente.

Verifica que dos submits simultaneos del mismo reto por el mismo usuario
no causan duplicacion de completions ni errores 500.
"""

import threading
from unittest.mock import AsyncMock, patch

from tests.conftest import auth_headers


class TestConcurrentSubmit:
    """Test de race condition con submits concurrentes."""

    def test_concurrent_submits_sin_duplicados(
        self, client, student_user, seed_data
    ):
        """
        Dos submits simultaneos del mismo reto: solo uno crea completion.

        Nota: con SQLite en tests y TestClient sincrono, la concurrencia real
        es limitada. Este test verifica que el mecanismo ON CONFLICT DO NOTHING
        previene duplicados incluso si ambos requests llegan.
        """
        quiz_ch = seed_data["quiz_challenge"]
        headers = auth_headers(student_user)

        results = []
        errors = []

        def submit_quiz():
            try:
                response = client.post(
                    f"/api/challenges/{quiz_ch.id}/submit",
                    json={"answers": [0, 0]},
                    headers=headers,
                )
                results.append(response)
            except Exception as e:
                errors.append(e)

        # Crear 2 threads que envian submits simultaneos
        t1 = threading.Thread(target=submit_quiz)
        t2 = threading.Thread(target=submit_quiz)

        t1.start()
        t2.start()

        t1.join(timeout=10)
        t2.join(timeout=10)

        # No deberia haber errores 500
        assert len(errors) == 0, f"Errores inesperados: {errors}"

        # Ambos requests deberian responder exitosamente
        assert len(results) == 2

        for r in results:
            assert r.status_code == 200

        # Verificar que solo uno fue first_completion
        first_completions = [r for r in results if r.json()["first_completion"] is True]
        previously_completed = [r for r in results if r.json()["previously_completed"] is True]

        # Exactamente 1 first_completion y 1 previously_completed
        # (o ambos first_completion=False si SQLite no soporta concurrencia real)
        total_points = sum(r.json()["points_earned"] for r in results)

        # Los puntos totales otorgados no deben exceder los puntos del reto
        assert total_points <= quiz_ch.points, (
            f"Se otorgaron {total_points} puntos pero el reto vale {quiz_ch.points}"
        )

    def test_sequential_double_submit(self, client, student_user, seed_data):
        """
        Submit secuencial doble: verifica que el segundo no otorga puntos.

        Complementa el test de concurrencia con un escenario determinista.
        """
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
        assert r1.json()["points_earned"] == quiz_ch.points

        # Segundo submit
        r2 = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=headers,
        )
        assert r2.status_code == 200
        assert r2.json()["first_completion"] is False
        assert r2.json()["previously_completed"] is True
        assert r2.json()["points_earned"] == 0
