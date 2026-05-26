# =============================================================================
# Aprendizaje Gamificado - Dockerfile single-stage
# =============================================================================
# Sin etapa Node — ya no se compila SCSS (se usa Tailwind CSS CDN)
# =============================================================================

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONPATH=/app

# Instalar dependencias del sistema necesarias para psycopg2-binary
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Copiar e instalar dependencias Python
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar codigo del backend
COPY backend/ .

# Copiar frontend completo (sin compilacion necesaria)
COPY frontend/ ./frontend/

# Copiar y preparar entrypoint
COPY backend/entrypoint.sh .
RUN chmod +x entrypoint.sh

# Puerto de la aplicacion
EXPOSE 8000

# Comando de arranque
ENTRYPOINT ["./entrypoint.sh"]
