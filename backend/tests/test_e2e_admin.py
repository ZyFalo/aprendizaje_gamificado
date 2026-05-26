"""
Tests E2E del flujo completo de administrador.

Cubre:
- Editar puntos de reto con cascada retroactiva
- Editar min_points de nivel con recalculo masivo
- Reordenar niveles
- Soft delete con 409 (niveles, categorias)
- challenge_type inmutable con completions (409)
- Crear docente
- Deactivate/activate usuario
"""

from tests.conftest import auth_headers


# ==========================================================================
# 4.1 — Cascadas y reordenamiento
# ==========================================================================

class TestAdminCascadas:
    """Tests E2E de cascadas al editar puntos y niveles."""

    def test_edit_challenge_points_cascade(
        self, client, admin_user, student_user, seed_data, db_session
    ):
        """PUT /api/challenges/:id cambiando puntos recalcula completions y total_points."""
        quiz_ch = seed_data["quiz_challenge"]
        admin_headers = auth_headers(admin_user)
        student_headers = auth_headers(student_user)

        # Estudiante completa el reto (10 pts)
        submit_resp = client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=student_headers,
        )
        assert submit_resp.status_code == 200
        assert submit_resp.json()["points_earned"] == 10

        # Verificar puntos del estudiante antes del cambio
        progress_before = client.get("/api/progress", headers=student_headers)
        assert progress_before.status_code == 200
        points_before = progress_before.json()["total_points"]
        assert points_before >= 10

        # Admin cambia puntos del reto de 10 a 30
        update_resp = client.put(
            f"/api/challenges/{quiz_ch.id}",
            json={"points": 30},
            headers=admin_headers,
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["points"] == 30

        # Verificar que total_points del estudiante se recalculo
        progress_after = client.get("/api/progress", headers=student_headers)
        assert progress_after.status_code == 200
        points_after = progress_after.json()["total_points"]

        # Los puntos deben haberse actualizado (antes tenia 10, ahora 30)
        assert points_after >= 30

    def test_edit_level_minpoints_cascade(
        self, client, admin_user, student_user, seed_data
    ):
        """PUT /api/levels/:id cambiando min_points ejecuta recalculo masivo."""
        admin_headers = auth_headers(admin_user)
        student_headers = auth_headers(student_user)

        # Completar un reto para tener puntos (10 pts)
        quiz_ch = seed_data["quiz_challenge"]
        client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=student_headers,
        )

        # Verificar nivel actual
        progress_before = client.get("/api/progress", headers=student_headers)
        assert progress_before.status_code == 200

        # Admin cambia min_points de Aprendiz de 50 a 5
        # Con 10 puntos, el estudiante deberia subir a Aprendiz
        aprendiz = seed_data["levels"]["Aprendiz"]
        update_resp = client.put(
            f"/api/levels/{aprendiz.id}",
            json={"min_points": 5},
            headers=admin_headers,
        )
        assert update_resp.status_code == 200

        # Verificar que el nivel del estudiante cambio
        progress_after = client.get("/api/progress", headers=student_headers)
        assert progress_after.status_code == 200
        new_level = progress_after.json()["level"]["name"]

        # Con 10 puntos y Aprendiz a min_points=5, deberia ser al menos Aprendiz
        assert new_level in ["Aprendiz", "Intermedio", "Avanzado", "Experto"]

    def test_reorder_levels(self, client, admin_user, seed_data):
        """PATCH /api/levels/reorder actualiza display_order de los niveles."""
        admin_headers = auth_headers(admin_user)

        levels = seed_data["levels"]
        # Nuevo orden: invertir los primeros 3 niveles
        new_order = [
            str(levels["Intermedio"].id),
            str(levels["Aprendiz"].id),
            str(levels["Novato"].id),
            str(levels["Avanzado"].id),
            str(levels["Experto"].id),
        ]

        response = client.patch(
            "/api/levels/reorder",
            json={"order": new_order},
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5

        # Verificar que display_order se actualizo
        for i, level in enumerate(data):
            assert level["display_order"] == i + 1

        # El primero ahora deberia ser Intermedio
        assert data[0]["name"] == "Intermedio"
        assert data[2]["name"] == "Novato"


# ==========================================================================
# 4.2 — Soft delete, inmutabilidad, crear docente, deactivate
# ==========================================================================

class TestAdminSoftDelete:
    """Tests E2E de soft delete con validacion 409."""

    def test_delete_level_con_dependencias_409(
        self, client, admin_user, seed_data
    ):
        """DELETE /api/levels/:id con usuarios asociados retorna 409."""
        admin_headers = auth_headers(admin_user)

        # El admin esta en nivel Novato, tiene current_level_id = Novato
        novato = seed_data["levels"]["Novato"]

        response = client.delete(
            f"/api/levels/{novato.id}",
            headers=admin_headers,
        )

        assert response.status_code == 409

    def test_delete_category_con_retos_409(
        self, client, admin_user, seed_data
    ):
        """DELETE /api/categories/:id con retos activos retorna 409."""
        admin_headers = auth_headers(admin_user)

        # HTML tiene retos asociados
        html_cat = seed_data["categories"]["HTML"]

        response = client.delete(
            f"/api/categories/{html_cat.id}",
            headers=admin_headers,
        )

        assert response.status_code == 409

    def test_challenge_type_inmutable_409(
        self, client, admin_user, student_user, seed_data
    ):
        """PUT /api/challenges/:id cambiando type con completions retorna 409."""
        admin_headers = auth_headers(admin_user)
        student_headers = auth_headers(student_user)

        # Completar quiz primero
        quiz_ch = seed_data["quiz_challenge"]
        client.post(
            f"/api/challenges/{quiz_ch.id}/submit",
            json={"answers": [0, 0]},
            headers=student_headers,
        )

        # Intentar cambiar tipo con completions
        response = client.put(
            f"/api/challenges/{quiz_ch.id}",
            json={"challenge_type": "code_completion"},
            headers=admin_headers,
        )

        assert response.status_code == 409


class TestAdminGestionUsuarios:
    """Tests E2E de gestion de usuarios por admin."""

    def test_create_teacher(self, client, admin_user, seed_data):
        """POST /api/users/teachers crea un docente con role=teacher."""
        admin_headers = auth_headers(admin_user)

        response = client.post(
            "/api/users/teachers",
            json={
                "email": "nuevodocente@test.com",
                "password": "Docente123!",
                "name": "Nuevo Docente",
            },
            headers=admin_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "nuevodocente@test.com"
        assert data["role"] == "teacher"
        assert data["level_name"] == "Novato"

    def test_create_teacher_email_duplicado(self, client, admin_user, seed_data):
        """POST /api/users/teachers con email existente retorna 400."""
        admin_headers = auth_headers(admin_user)

        # Crear primero
        client.post(
            "/api/users/teachers",
            json={
                "email": "docente_dup@test.com",
                "password": "Pass123!",
                "name": "Docente 1",
            },
            headers=admin_headers,
        )

        # Intentar duplicar
        response = client.post(
            "/api/users/teachers",
            json={
                "email": "docente_dup@test.com",
                "password": "Pass123!",
                "name": "Docente 2",
            },
            headers=admin_headers,
        )

        assert response.status_code == 400

    def test_deactivate_activate_user(
        self, client, admin_user, student_user, seed_data
    ):
        """PATCH deactivate + activate cambia is_active correctamente."""
        admin_headers = auth_headers(admin_user)

        # Desactivar
        deact_resp = client.patch(
            f"/api/users/{student_user.id}/deactivate",
            headers=admin_headers,
        )
        assert deact_resp.status_code == 200

        # Verificar que no puede hacer login
        login_resp = client.post(
            "/api/auth/login",
            json={
                "email": "estudiante@test.com",
                "password": "Student123!",
            },
        )
        assert login_resp.status_code == 401

        # Reactivar
        act_resp = client.patch(
            f"/api/users/{student_user.id}/activate",
            headers=admin_headers,
        )
        assert act_resp.status_code == 200

        # Verificar que puede hacer login nuevamente
        login_resp2 = client.post(
            "/api/auth/login",
            json={
                "email": "estudiante@test.com",
                "password": "Student123!",
            },
        )
        assert login_resp2.status_code == 200

    def test_student_no_puede_crear_docente(self, client, student_user, seed_data):
        """Un estudiante no puede crear docentes (403)."""
        headers = auth_headers(student_user)

        response = client.post(
            "/api/users/teachers",
            json={
                "email": "intento@test.com",
                "password": "Pass123!",
                "name": "Intento",
            },
            headers=headers,
        )

        assert response.status_code == 403

    def test_teacher_no_puede_crear_docente(self, client, teacher_user, seed_data):
        """Un docente no puede crear otros docentes (403)."""
        headers = auth_headers(teacher_user)

        response = client.post(
            "/api/users/teachers",
            json={
                "email": "intento2@test.com",
                "password": "Pass123!",
                "name": "Intento 2",
            },
            headers=headers,
        )

        assert response.status_code == 403

    def test_delete_category_sin_retos(self, client, admin_user, seed_data, db_session):
        """DELETE /api/categories/:id sin retos activos funciona (204)."""
        admin_headers = auth_headers(admin_user)

        # Crear una categoria nueva sin retos
        create_resp = client.post(
            "/api/categories",
            json={
                "name": "Ruby",
                "description": "Lenguaje Ruby",
                "color_hex": "#CC342D",
            },
            headers=admin_headers,
        )
        assert create_resp.status_code == 201
        cat_id = create_resp.json()["id"]

        # Eliminar
        del_resp = client.delete(
            f"/api/categories/{cat_id}",
            headers=admin_headers,
        )
        assert del_resp.status_code == 204
