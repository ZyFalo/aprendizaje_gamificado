#!/bin/bash
set -e

echo "Esperando a que PostgreSQL esté listo..."
MAX_RETRIES=30
RETRY=0
until python -c "from app.database import engine; engine.connect().close(); print('PostgreSQL conectado')" 2>/dev/null; do
    RETRY=$((RETRY + 1))
    if [ $RETRY -ge $MAX_RETRIES ]; then
        echo "ERROR: PostgreSQL no respondió después de $MAX_RETRIES intentos"
        exit 1
    fi
    echo "  Reintentando en 1s... ($RETRY/$MAX_RETRIES)"
    sleep 1
done

echo "Inicializando tablas de la base de datos..."
python -c "from app.database import engine, Base; import app.models; Base.metadata.create_all(bind=engine); print('Tablas verificadas')"

echo "Iniciando servidor en puerto ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
