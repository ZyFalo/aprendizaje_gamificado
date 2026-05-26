"""
Aplicacion principal de FastAPI — Aprendizaje Gamificado.

Configura:
- CORS middleware (desarrollo: allow all, produccion: dominio configurable)
- Mount de StaticFiles para servir el frontend
- Catch-all route para SPA (retorna index.html para rutas no /api/*)
- Lifespan para startup/shutdown
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Directorio base del backend (donde esta este archivo)
BASE_DIR = Path(__file__).resolve().parent.parent

# Directorio del frontend (relativo al backend en el contenedor)
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan de la aplicacion.

    Startup: se ejecuta al iniciar la app.
    - Ejecuta el seed automatico si la BD esta vacia.
    Shutdown: se ejecuta al detener la app.
    """
    # --- Startup ---
    print("Aprendizaje Gamificado - Iniciando aplicacion...")

    # Crear tablas si no existen (idempotente)
    from app.database import engine, Base
    import app.models
    print("Verificando tablas de la base de datos...")
    Base.metadata.create_all(bind=engine)

    # Ejecutar seed automatico si la BD esta vacia
    from app.database import SessionLocal
    from app.seed.run import auto_seed

    db = SessionLocal()
    try:
        auto_seed(db)
    finally:
        db.close()

    yield
    # --- Shutdown ---
    print("Aprendizaje Gamificado - Deteniendo aplicacion...")


# Crear la aplicacion FastAPI
app = FastAPI(
    title="Aprendizaje Gamificado",
    description="API REST de la plataforma educativa basada en gamificacion.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------
# En desarrollo: permitir todos los origenes.
# En produccion: configurar ALLOWED_ORIGINS como variable de entorno.
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers de la API
# ---------------------------------------------------------------------------
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.levels import router as levels_router
from app.routers.categories import router as categories_router
from app.routers.challenges import router as challenges_router
from app.routers.badges import router as badges_router
from app.routers.badge_rules import router as badge_rules_router
from app.routers.progress import router as progress_router
from app.routers.code_review import router as code_review_router

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/users", tags=["users"])
app.include_router(levels_router, prefix="/api/levels", tags=["levels"])
app.include_router(categories_router, prefix="/api/categories", tags=["categories"])
app.include_router(challenges_router, prefix="/api/challenges", tags=["challenges"])
app.include_router(badges_router, prefix="/api/badges", tags=["badges"])
app.include_router(badge_rules_router, prefix="/api", tags=["badge-rules"])
app.include_router(progress_router, prefix="/api/progress", tags=["progress"])
app.include_router(code_review_router, prefix="/api/code-review", tags=["code-review"])


# ---------------------------------------------------------------------------
# Catch-all SPA: retorna index.html para cualquier ruta que no sea /api/*
# Debe registrarse ANTES del mount de StaticFiles.
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health_check():
    """Endpoint de salud para verificar que la API esta funcionando."""
    return {"status": "ok", "proyecto": "Aprendizaje Gamificado"}


@app.get("/{full_path:path}")
async def serve_spa(request: Request, full_path: str):
    """
    Catch-all route para el SPA.

    - Si la ruta comienza con /api/, FastAPI la maneja normalmente (404 si no existe).
    - Para cualquier otra ruta, retorna index.html para que el router
      del frontend maneje la navegacion client-side.
    - Si el archivo estatico existe en frontend/, lo sirve directamente.
    """
    # No interceptar rutas de API
    if full_path.startswith("api/"):
        return {"detail": "Ruta no encontrada"}

    # Intentar servir archivo estatico si existe
    static_file = FRONTEND_DIR / full_path
    if static_file.is_file():
        return FileResponse(static_file)

    # Para cualquier otra ruta, retornar index.html (SPA)
    index_file = FRONTEND_DIR / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)

    return {"detail": "Frontend no encontrado. Verifica que el directorio frontend/ existe."}
