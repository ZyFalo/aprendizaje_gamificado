"""
Configuracion de la base de datos.

Define el engine de SQLAlchemy, la sesion y la clase Base declarativa.
Provee la dependency get_db para inyeccion en los endpoints de FastAPI.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# Railway (y otros hosts) a veces entregan el esquema legacy "postgres://".
# SQLAlchemy 2.0 requiere "postgresql://".
_database_url = settings.DATABASE_URL
if _database_url.startswith("postgres://"):
    _database_url = _database_url.replace("postgres://", "postgresql://", 1)

# Engine de SQLAlchemy
engine = create_engine(
    _database_url,
    pool_pre_ping=True,  # Verificar conexion antes de usarla
)

# Fabrica de sesiones
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    """Clase base para todos los modelos SQLAlchemy del proyecto."""

    pass


def get_db() -> Generator[Session, None, None]:
    """
    Dependency de FastAPI que provee una sesion de base de datos.

    Uso en endpoints:
        @router.get("/ejemplo")
        def ejemplo(db: Session = Depends(get_db)):
            ...

    La sesion se cierra automaticamente al finalizar el request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
