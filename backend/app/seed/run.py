"""
Runner de seed — ejecuta todos los seeds en orden.

Orden de ejecucion (respetando dependencias FK):
1. levels
2. categories
3. admin
4. challenges
5. badges (con badge_rules)

Modos de ejecucion:
- Automatico: se ejecuta al arrancar la app si la tabla users esta vacia.
- Manual: python -m app.seed.run --force
"""

import sys

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.user import User
from app.seed.seed_badges import seed_badges
from app.seed.seed_categories import seed_categories
from app.seed.seed_challenges import seed_challenges
from app.seed.seed_admin import seed_admin
from app.seed.seed_levels import seed_levels


def run_seed(db: Session, force: bool = False) -> None:
    """
    Ejecutar todos los seeds en orden.

    Args:
        db: Sesion de base de datos.
        force: Si True, ejecuta aunque ya existan datos.
    """
    # Verificar si ya existen usuarios (indicador de BD con datos)
    user_count = db.query(User).count()
    if user_count > 0 and not force:
        print("[seed] La base de datos ya tiene usuarios. Seed omitido.")
        print("[seed] Usa --force para re-ejecutar: python -m app.seed.run --force")
        return

    if force:
        print("[seed] Modo --force activado. Ejecutando seeds (ON CONFLICT DO NOTHING)...")
    else:
        print("[seed] Primera ejecucion detectada. Insertando datos iniciales...")

    try:
        # 1. Niveles (sin dependencias)
        seed_levels(db)

        # 2. Categorias (sin dependencias)
        seed_categories(db)

        # 3. Admin (depende de levels para current_level_id)
        seed_admin(db)

        # 4. Retos demo (depende de categories, levels y admin)
        seed_challenges(db)

        # 5. Insignias con reglas (depende de levels y categories)
        seed_badges(db)

        print("[seed] Todos los datos iniciales insertados correctamente.")

    except Exception as e:
        db.rollback()
        print(f"[seed] ERROR durante la ejecucion del seed: {e}")
        raise


def auto_seed(db: Session) -> None:
    """
    Ejecutar seed automaticamente si la tabla users esta vacia.

    Se llama desde el lifespan de FastAPI al arrancar la app.
    """
    try:
        run_seed(db, force=False)
    except Exception as e:
        print(f"[seed] Error en auto_seed: {e}")


# Ejecucion directa: python -m app.seed.run [--force]
if __name__ == "__main__":
    force = "--force" in sys.argv
    db = SessionLocal()
    try:
        run_seed(db, force=force)
    finally:
        db.close()
