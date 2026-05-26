# Aprendizaje Gamificado

Plataforma educativa basada en gamificacion. Los estudiantes avanzan resolviendo retos (quiz, completar codigo, codigo libre), acumulan puntos, desbloquean niveles y obtienen insignias. Incluye un modulo de revision de codigo con Gemini 2.5 Flash.

## Stack tecnologico

- **Backend:** Python + FastAPI + SQLAlchemy 2.0 + Alembic
- **Frontend:** HTML5 + SCSS + vanilla JS (sin frameworks)
- **Base de datos:** PostgreSQL 16
- **IA:** Gemini 2.5 Flash (revision de codigo)
- **Contenedores:** Docker + Docker Compose

## Requisitos previos

- [Docker](https://docs.docker.com/get-docker/) y [Docker Compose](https://docs.docker.com/compose/install/) instalados.
- Una API key de [Google Gemini](https://aistudio.google.com/apikey).

## Setup local

1. **Clonar el repositorio:**

   ```bash
   git clone <url-del-repositorio>
   cd aprendizaje-gamificado
   ```

2. **Configurar variables de entorno:**

   ```bash
   cp .env.example .env
   ```

   Editar `.env` y completar los valores:
   - `GEMINI_API_KEY`: tu API key de Gemini.
   - `JWT_SECRET`: un string aleatorio y seguro. Generar con:
     ```bash
     python -c "import secrets; print(secrets.token_urlsafe(32))"
     ```
   - `ADMIN_EMAIL` y `ADMIN_PASSWORD`: credenciales del primer administrador.

3. **Levantar el entorno:**

   ```bash
   docker-compose up
   ```

   Esto levanta:
   - **Backend (FastAPI):** [http://localhost:8000](http://localhost:8000)
   - **Documentacion API (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **PostgreSQL:** puerto 5432

4. **Ejecutar migraciones** (en otra terminal):

   ```bash
   docker-compose exec backend alembic upgrade head
   ```

## Desarrollo

### Estructura del proyecto

```
aprendizaje-gamificado/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app, CORS, StaticFiles, catch-all SPA
│   │   ├── config.py         # Settings desde variables de entorno
│   │   ├── database.py       # SQLAlchemy engine, session, Base
│   │   ├── models/           # Modelos SQLAlchemy
│   │   ├── schemas/          # Schemas Pydantic
│   │   ├── routers/          # Endpoints de la API
│   │   ├── services/         # Logica de negocio
│   │   ├── middleware/       # JWT y autenticacion
│   │   └── seed/             # Datos iniciales
│   ├── alembic/              # Migraciones de base de datos
│   ├── alembic.ini
│   ├── requirements.txt
│   └── tests/
└── frontend/
    ├── index.html
    ├── assets/
    │   ├── scss/             # Archivos fuente SCSS
    │   ├── css/              # CSS compilado
    │   ├── js/               # JavaScript
    │   └── img/              # Imagenes
    └── pages/                # Templates HTML parciales
```

### SCSS en desarrollo

El Dockerfile compila SCSS en tiempo de build. Para desarrollo local con hot reload de SCSS, instalar `sass` globalmente y usar el watcher:

```bash
npm install -g sass
sass --watch frontend/assets/scss/main.scss frontend/assets/css/main.css
```

### Base de datos

Para inspeccionar la BD local, conectar con cualquier cliente PostgreSQL:
- **Host:** localhost
- **Puerto:** 5432
- **Usuario:** user
- **Password:** pass
- **Base de datos:** gamificado
