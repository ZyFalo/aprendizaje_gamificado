"""
Configuracion de la aplicacion.

Lee las variables de entorno usando Pydantic BaseSettings.
Las variables requeridas (DATABASE_URL, GEMINI_API_KEY, JWT_SECRET)
provocan un error al arrancar si no estan definidas.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuracion del proyecto desde variables de entorno."""

    # --- Base de datos ---
    DATABASE_URL: str

    # --- API de Gemini ---
    GEMINI_API_KEY: str

    # --- Autenticacion JWT ---
    JWT_SECRET: str
    JWT_EXPIRATION_MINUTES: int = 1440  # 24 horas por defecto

    # --- Admin seed ---
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


# Instancia global de configuracion
settings = Settings()
