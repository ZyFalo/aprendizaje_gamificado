"""
Configuracion de Alembic para migraciones de base de datos.

Importa Base.metadata desde app.database para que Alembic detecte
automaticamente los modelos SQLAlchemy al generar migraciones.
La URL de la base de datos se lee desde app.config.settings.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import settings
from app.database import Base

# Importar todos los modelos para que Alembic los detecte via Base.metadata.
import app.models  # noqa: F401 — registra todos los modelos en Base.metadata

# Objeto de configuracion de Alembic (.ini)
config = context.config

# Sobreescribir la URL de la BD con la de las variables de entorno
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Configurar logging desde alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata de los modelos para autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Ejecutar migraciones en modo 'offline'.

    Genera SQL sin conectarse a la base de datos.
    Util para generar scripts de migracion para revision manual.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Ejecutar migraciones en modo 'online'.

    Crea una conexion a la base de datos y ejecuta las migraciones.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
