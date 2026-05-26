"""
Configuracion compartida de tests de integracion E2E.

Provee fixtures reutilizables:
- db_engine: engine SQLite en memoria con create_all
- db_session: sesion transaccional con rollback al final de cada test
- client: TestClient de FastAPI con override de get_db
- auth_headers(user): genera JWT y retorna headers Authorization
- seed_data: ejecuta el seed completo en la BD de test
- student_user, teacher_user, admin_user: usuarios pre-creados con roles

Compatibilidad SQLite:
- Monkeypatch de pg_insert para usar INSERT OR IGNORE de SQLite
- Los ENUMs de PostgreSQL se crean como VARCHAR (nativo de str Enum)
"""

import os
import uuid
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine, event, insert as sa_insert
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# Variables de entorno de test (ANTES de importar app.config)
# ---------------------------------------------------------------------------
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GEMINI_API_KEY"] = "test-gemini-key-fake"
os.environ["JWT_SECRET"] = "test-jwt-secret-super-seguro"
os.environ["JWT_EXPIRATION_MINUTES"] = "1440"
os.environ["ADMIN_EMAIL"] = "admin@test.com"
os.environ["ADMIN_PASSWORD"] = "Admin123!"

from app.database import Base, get_db
from app.models import (
    Badge,
    BadgeRule,
    Category,
    Challenge,
    ChallengeCompletion,
    CodeCompletionDetail,
    FreeCodeDetail,
    Level,
    QuizDetail,
    QuizQuestion,
    User,
    UserBadge,
)
from app.models.enums import (
    BadgeType,
    ChallengeType,
    Difficulty,
    RuleType,
    UserRole,
)
from app.services.auth_service import generate_token, hash_password


# ---------------------------------------------------------------------------
# Monkeypatch de pg_insert para compatibilidad con SQLite
# ---------------------------------------------------------------------------
# challenge_service.py y badge_engine.py usan pg_insert (PostgreSQL)
# con on_conflict_do_nothing(). En SQLite, usamos INSERT OR IGNORE.

class _SQLiteInsertWrapper:
    """
    Wrapper que emula pg_insert(...).values(...).on_conflict_do_nothing()
    usando INSERT OR IGNORE de SQLite via prefix_with.
    """

    def __init__(self, table):
        self._table = table
        self._values = {}

    def values(self, **kwargs):
        self._values = kwargs
        return self

    def on_conflict_do_nothing(self, **kwargs):
        """Ignora los parametros de PostgreSQL y construye INSERT OR IGNORE."""
        return self

    def _compile(self, db_session):
        """Construye el statement real de SQLAlchemy."""
        stmt = sa_insert(self._table).values(**self._values).prefix_with("OR IGNORE")
        return stmt


def _sqlite_insert(table):
    """Reemplazo de pg_insert para SQLite."""
    return _SQLiteInsertWrapper(table)


# Patchear los modulos que usan pg_insert
import app.services.challenge_service as _cs_mod
import app.services.badge_engine as _be_mod

_original_cs_pg_insert = getattr(_cs_mod, "pg_insert", None)
_original_be_pg_insert = getattr(_be_mod, "pg_insert", None)


# Necesitamos un execute wrapper que maneje nuestro _SQLiteInsertWrapper
def _make_patched_session_class():
    """
    No se usa; en su lugar, hacemos monkeypatch de pg_insert en los modulos.
    """
    pass


# ---------------------------------------------------------------------------
# Engine SQLite en memoria
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def db_engine():
    """
    Engine SQLite en memoria compartido para toda la sesion de tests.

    Usa StaticPool para que la misma conexion se reutilice (SQLite en memoria
    desaparece cuando la conexion se cierra).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Habilitar claves foraneas en SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Crear todas las tablas
    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """
    Sesion transaccional con cleanup al final de cada test.

    Usa savepoints para aislar cada test.
    """
    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    # Monkeypatch: override de session.execute para manejar _SQLiteInsertWrapper
    _original_execute = session.execute

    def _patched_execute(stmt, *args, **kwargs):
        if isinstance(stmt, _SQLiteInsertWrapper):
            real_stmt = stmt._compile(session)
            return _original_execute(real_stmt, *args, **kwargs)
        return _original_execute(stmt, *args, **kwargs)

    session.execute = _patched_execute

    yield session

    session.close()
    transaction.rollback()
    connection.close()


# ---------------------------------------------------------------------------
# Monkeypatch automatico de pg_insert en todos los tests
# ---------------------------------------------------------------------------

@pytest.fixture()
def _patch_pg_insert(monkeypatch):
    """
    Reemplaza pg_insert de PostgreSQL con una version compatible con SQLite
    en los modulos que lo usan.
    Solo se activa cuando se usa explicitamente o via client/db_session E2E.
    """
    monkeypatch.setattr(_cs_mod, "pg_insert", _sqlite_insert)
    monkeypatch.setattr(_be_mod, "pg_insert", _sqlite_insert)


# ---------------------------------------------------------------------------
# TestClient de FastAPI
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def client(db_session, _patch_pg_insert):
    """
    TestClient de FastAPI con override de get_db para usar la sesion de test.

    Crea una app nueva sin lifespan para evitar el auto_seed contra PostgreSQL.
    Depende de _patch_pg_insert para compatibilidad SQLite con pg_insert.
    """
    from fastapi.testclient import TestClient
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    test_app = FastAPI(
        title="Aprendizaje Gamificado (Test)",
    )

    test_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Importar routers
    from app.routers.auth import router as auth_router
    from app.routers.users import router as users_router
    from app.routers.levels import router as levels_router
    from app.routers.categories import router as categories_router
    from app.routers.challenges import router as challenges_router
    from app.routers.badges import router as badges_router
    from app.routers.badge_rules import router as badge_rules_router
    from app.routers.progress import router as progress_router
    from app.routers.code_review import router as code_review_router

    test_app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
    test_app.include_router(users_router, prefix="/api/users", tags=["users"])
    test_app.include_router(levels_router, prefix="/api/levels", tags=["levels"])
    test_app.include_router(categories_router, prefix="/api/categories", tags=["categories"])
    test_app.include_router(challenges_router, prefix="/api/challenges", tags=["challenges"])
    test_app.include_router(badges_router, prefix="/api/badges", tags=["badges"])
    test_app.include_router(badge_rules_router, prefix="/api", tags=["badge-rules"])
    test_app.include_router(progress_router, prefix="/api/progress", tags=["progress"])
    test_app.include_router(code_review_router, prefix="/api/code-review", tags=["code-review"])

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    test_app.dependency_overrides[get_db] = override_get_db

    with TestClient(test_app) as c:
        yield c


# ---------------------------------------------------------------------------
# Helper para headers de autenticacion
# ---------------------------------------------------------------------------

def auth_headers(user: User) -> dict:
    """
    Genera un JWT valido para el usuario y retorna headers Authorization.
    """
    token = generate_token(user)
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Seed de datos para tests
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def seed_data(db_session):
    """
    Ejecuta el seed completo para poblar la BD de test.

    Inserta directamente via ORM (compatible con SQLite).
    Retorna un dict con los objetos creados.
    """
    data = {}

    # 1. Niveles
    levels = []
    for name, order, min_pts in [
        ("Novato", 1, 0),
        ("Aprendiz", 2, 50),
        ("Intermedio", 3, 150),
        ("Avanzado", 4, 350),
        ("Experto", 5, 600),
    ]:
        level = Level(
            name=name,
            description=f"Nivel {name}",
            display_order=order,
            min_points=min_pts,
            is_active=True,
        )
        db_session.add(level)
        levels.append(level)

    db_session.flush()
    data["levels"] = {l.name: l for l in levels}

    # 2. Categorias
    categories = []
    for name, desc, color in [
        ("HTML", "Lenguaje de marcado", "#E34F26"),
        ("CSS", "Hojas de estilo", "#1572B6"),
        ("JavaScript", "Lenguaje de programacion", "#F7DF1E"),
        ("Python", "Lenguaje versatil", "#3776AB"),
    ]:
        cat = Category(
            name=name,
            description=desc,
            color_hex=color,
            is_active=True,
        )
        db_session.add(cat)
        categories.append(cat)

    db_session.flush()
    data["categories"] = {c.name: c for c in categories}

    # 3. Admin
    novato = data["levels"]["Novato"]
    admin_user = User(
        email="admin@test.com",
        password_hash=hash_password("Admin123!"),
        name="Administrador",
        role=UserRole.admin,
        current_level_id=novato.id,
        total_points=0,
        is_active=True,
    )
    db_session.add(admin_user)
    db_session.flush()
    data["admin"] = admin_user

    # 4. Retos (quiz, code_completion, free_code)
    cat = data["categories"]
    lvl = data["levels"]
    admin_id = admin_user.id

    # Quiz HTML (Novato, easy, 10pts)
    quiz_ch = Challenge(
        title="Quiz basico de HTML",
        description="Preguntas sobre HTML.",
        category_id=cat["HTML"].id,
        level_id=lvl["Novato"].id,
        difficulty=Difficulty.easy,
        challenge_type=ChallengeType.quiz,
        points=10,
        is_active=True,
        created_by=admin_id,
    )
    db_session.add(quiz_ch)
    db_session.flush()

    quiz_detail = QuizDetail(challenge_id=quiz_ch.id)
    db_session.add(quiz_detail)
    db_session.flush()

    q1 = QuizQuestion(
        quiz_id=quiz_detail.id,
        question_text="Cual es la etiqueta para un parrafo?",
        options=["<p>", "<div>", "<span>", "<br>"],
        correct_option_index=0,
        display_order=1,
    )
    q2 = QuizQuestion(
        quiz_id=quiz_detail.id,
        question_text="Que significa HTML?",
        options=[
            "HyperText Markup Language",
            "High Tech Modern Language",
            "HyperText Machine Language",
            "Home Tool Markup Language",
        ],
        correct_option_index=0,
        display_order=2,
    )
    db_session.add_all([q1, q2])
    db_session.flush()

    data["quiz_challenge"] = quiz_ch

    # Code Completion CSS (Novato, medium, 25pts)
    cc_ch = Challenge(
        title="Completar estilos CSS",
        description="Completa propiedades CSS.",
        category_id=cat["CSS"].id,
        level_id=lvl["Novato"].id,
        difficulty=Difficulty.medium,
        challenge_type=ChallengeType.code_completion,
        points=25,
        is_active=True,
        created_by=admin_id,
    )
    db_session.add(cc_ch)
    db_session.flush()

    cc_detail = CodeCompletionDetail(
        challenge_id=cc_ch.id,
        code_template=".titulo {\n  {{1}}: 24px;\n  {{2}}: bold;\n}",
        expected_answers=["font-size", "font-weight"],
        language="css",
    )
    db_session.add(cc_detail)
    db_session.flush()

    data["code_completion_challenge"] = cc_ch

    # Free Code JavaScript (Novato, hard, 50pts)
    fc_ch = Challenge(
        title="Funcion de filtrado JS",
        description="Escribe una funcion que filtre pares.",
        category_id=cat["JavaScript"].id,
        level_id=lvl["Novato"].id,
        difficulty=Difficulty.hard,
        challenge_type=ChallengeType.free_code,
        points=50,
        is_active=True,
        created_by=admin_id,
    )
    db_session.add(fc_ch)
    db_session.flush()

    fc_detail = FreeCodeDetail(
        challenge_id=fc_ch.id,
        instructions="Escribe una funcion filtrarPares que use filter().",
        language="javascript",
        gemini_prompt="Evalua si la funcion usa filter().",
    )
    db_session.add(fc_detail)
    db_session.flush()

    data["free_code_challenge"] = fc_ch

    # Reto de nivel Avanzado (bloqueado para estudiante Novato)
    locked_ch = Challenge(
        title="Reto avanzado Python",
        description="Reto solo para nivel Avanzado.",
        category_id=cat["Python"].id,
        level_id=lvl["Avanzado"].id,
        difficulty=Difficulty.hard,
        challenge_type=ChallengeType.quiz,
        points=100,
        is_active=True,
        created_by=admin_id,
    )
    db_session.add(locked_ch)
    db_session.flush()

    locked_quiz_detail = QuizDetail(challenge_id=locked_ch.id)
    db_session.add(locked_quiz_detail)
    db_session.flush()

    locked_q = QuizQuestion(
        quiz_id=locked_quiz_detail.id,
        question_text="Pregunta avanzada de Python",
        options=["A", "B", "C", "D"],
        correct_option_index=0,
        display_order=1,
    )
    db_session.add(locked_q)
    db_session.flush()

    data["locked_challenge"] = locked_ch

    # 5. Insignias con reglas
    # "Primer paso" (achievement, challenges_count >= 1)
    badge_primer_paso = Badge(
        name="Primer paso",
        description="Completaste tu primer reto.",
        badge_type=BadgeType.achievement,
        is_active=True,
    )
    db_session.add(badge_primer_paso)
    db_session.flush()

    rule_primer_paso = BadgeRule(
        badge_id=badge_primer_paso.id,
        rule_type=RuleType.challenges_count,
        threshold=1,
    )
    db_session.add(rule_primer_paso)
    db_session.flush()
    data["badge_primer_paso"] = badge_primer_paso

    # "Racha de 5" (achievement, challenges_count >= 5)
    badge_racha = Badge(
        name="Racha de 5",
        description="Completaste 5 retos.",
        badge_type=BadgeType.achievement,
        is_active=True,
    )
    db_session.add(badge_racha)
    db_session.flush()

    rule_racha = BadgeRule(
        badge_id=badge_racha.id,
        rule_type=RuleType.challenges_count,
        threshold=5,
    )
    db_session.add(rule_racha)
    db_session.flush()
    data["badge_racha"] = badge_racha

    # Insignias por nivel (level, level_reached)
    for level_name, level_obj in data["levels"].items():
        badge_nivel = Badge(
            name=f"Nivel {level_name}",
            description=f"Alcanzaste el nivel {level_name}.",
            badge_type=BadgeType.level,
            is_active=True,
        )
        db_session.add(badge_nivel)
        db_session.flush()

        rule_nivel = BadgeRule(
            badge_id=badge_nivel.id,
            rule_type=RuleType.level_reached,
            level_id=level_obj.id,
            threshold=0,
        )
        db_session.add(rule_nivel)
        db_session.flush()

    # Insignias por categoria (category, category_completed)
    for cat_name, cat_obj in data["categories"].items():
        badge_cat = Badge(
            name=f"Maestro de {cat_name}",
            description=f"Completaste 5 retos de {cat_name}.",
            badge_type=BadgeType.category,
            is_active=True,
        )
        db_session.add(badge_cat)
        db_session.flush()

        rule_cat = BadgeRule(
            badge_id=badge_cat.id,
            rule_type=RuleType.category_completed,
            category_id=cat_obj.id,
            threshold=5,
        )
        db_session.add(rule_cat)
        db_session.flush()

    # Insignia sin reglas (solo manual)
    badge_manual = Badge(
        name="Estrella del dia",
        description="Otorgada manualmente por un docente.",
        badge_type=BadgeType.achievement,
        is_active=True,
    )
    db_session.add(badge_manual)
    db_session.flush()
    data["badge_manual"] = badge_manual

    db_session.flush()
    return data


# ---------------------------------------------------------------------------
# Usuarios pre-creados
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def student_user(db_session, seed_data):
    """Estudiante pre-creado con nivel Novato."""
    novato = seed_data["levels"]["Novato"]
    user = User(
        email="estudiante@test.com",
        password_hash=hash_password("Student123!"),
        name="Estudiante Test",
        role=UserRole.student,
        current_level_id=novato.id,
        total_points=0,
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture(scope="function")
def teacher_user(db_session, seed_data):
    """Docente pre-creado con nivel Novato."""
    novato = seed_data["levels"]["Novato"]
    user = User(
        email="docente@test.com",
        password_hash=hash_password("Teacher123!"),
        name="Docente Test",
        role=UserRole.teacher,
        current_level_id=novato.id,
        total_points=0,
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture(scope="function")
def admin_user(db_session, seed_data):
    """Admin pre-creado (el mismo del seed)."""
    return seed_data["admin"]
