# Guia de Inicio Rapido

## Requisitos previos

- [Docker Desktop](https://docs.docker.com/get-docker/) instalado y corriendo
- Terminal (cmd, PowerShell, bash o zsh)

## 1. Configurar variables de entorno

```bash
cd aprendizaje-gamificado
cp .env.example .env
```

Editar el archivo `.env` y completar:

```env
DATABASE_URL=postgresql://user:pass@db:5432/gamificado
GEMINI_API_KEY=tu_api_key_de_gemini
JWT_SECRET=un_string_aleatorio_seguro
JWT_EXPIRATION_MINUTES=1440
ADMIN_EMAIL=admin@gamificado.edu
ADMIN_PASSWORD=Admin2026!
```

> Para generar un JWT_SECRET seguro: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

> Si los puertos 8000 o 5432 estan ocupados, agregar al `.env`:
> ```
> APP_PORT=8001
> DB_PORT=5434
> ```

## 2. Levantar el proyecto

```bash
docker-compose up -d
```

Esperar ~10 segundos. El sistema automaticamente:
1. Levanta PostgreSQL
2. Espera a que la base de datos este lista
3. Crea las tablas
4. Ejecuta el seed (5 niveles, 4 categorias, 12 retos demo, 11 insignias)
5. Arranca el servidor

Verificar que funciona:

```bash
curl http://localhost:8000/api/health
```

Respuesta esperada: `{"status":"ok","proyecto":"Aprendizaje Gamificado"}`

## 3. Crear usuarios de prueba

El seed crea un admin automaticamente con las credenciales del `.env`. Para crear los 3 usuarios de testing:

```bash
docker-compose exec -e PYTHONPATH=/app backend python -c "
import bcrypt, uuid
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.database import SessionLocal
from app.models.user import User
from app.models.level import Level
from app.models.enums import UserRole
db = SessionLocal()
novato = db.query(Level).filter(Level.min_points==0).first()
for u in [
    {'email':'admin@gamificado.edu','name':'Admin Principal','role':UserRole.admin,'password':'Admin2026!'},
    {'email':'docente@gamificado.edu','name':'Maria Docente','role':UserRole.teacher,'password':'Docente2026!'},
    {'email':'estudiante@gamificado.edu','name':'Carlos Estudiante','role':UserRole.student,'password':'Estudiante2026!'},
]:
    h = bcrypt.hashpw(u['password'].encode(),bcrypt.gensalt()).decode()
    db.execute(pg_insert(User).values(id=uuid.uuid4(),email=u['email'],password_hash=h,name=u['name'],role=u['role'],current_level_id=novato.id,total_points=0,is_active=True).on_conflict_do_nothing(index_elements=['email']))
db.commit()
print('Usuarios creados')
db.close()
"
```

## 4. Acceder a la plataforma

Abrir en el navegador: **http://localhost:8000**

> Si configuraste `APP_PORT=8001`, usar **http://localhost:8001**

### Usuarios disponibles

| Rol | Nombre | Email | Contrasena |
|---|---|---|---|
| Admin | Admin Principal | `admin@gamificado.edu` | `Admin2026!` |
| Docente | Maria Docente | `docente@gamificado.edu` | `Docente2026!` |
| Estudiante | Carlos Estudiante | `estudiante@gamificado.edu` | `Estudiante2026!` |

### Que puede hacer cada rol

**Estudiante:**
- Resolver retos (quiz, completar codigo, codigo libre)
- Ganar puntos y subir de nivel
- Obtener insignias automaticas
- Enviar codigo para revision por Gemini
- Ver su progreso e insignias

**Docente** (todo lo del estudiante +):
- Crear y editar retos
- Ver lista de estudiantes y su progreso
- Otorgar insignias manualmente

**Admin** (todo lo del docente +):
- Gestionar niveles, categorias e insignias
- Crear cuentas de docente
- Desactivar/reactivar usuarios

## 5. URLs utiles

| URL | Descripcion |
|---|---|
| `http://localhost:8000` | Plataforma (frontend SPA) |
| `http://localhost:8000/api/docs` | Documentacion API (Swagger) |
| `http://localhost:8000/api/redoc` | Documentacion API (ReDoc) |
| `http://localhost:8000/api/health` | Health check |

## 6. Comandos utiles

```bash
# Ver logs del backend
docker-compose logs backend

# Ver logs en tiempo real
docker-compose logs -f backend

# Reiniciar el backend (despues de cambios en el codigo Python)
docker-compose build backend && docker-compose up -d backend

# Ejecutar tests
docker-compose exec -e PYTHONPATH=/app backend python -m pytest tests/ -v

# Re-ejecutar seed (sin duplicar datos)
docker-compose exec -e PYTHONPATH=/app backend python -m app.seed.run --force

# Apagar el proyecto (mantiene datos)
docker-compose down

# Apagar y borrar base de datos (reset completo)
docker-compose down -v
```

## 7. SCSS en desarrollo

El frontend se monta como volumen, asi que los cambios en JS y HTML se reflejan al recargar el navegador. Para SCSS se necesita recompilar:

```bash
# Opcion 1: Watcher automatico (requiere Node.js)
npm install -g sass
sass --watch frontend/assets/scss/main.scss frontend/assets/css/main.css

# Opcion 2: Rebuild del container
docker-compose build backend && docker-compose up -d backend
```

## Solucion de problemas

**Puerto ocupado:**
Agregar `APP_PORT=8001` y/o `DB_PORT=5434` al archivo `.env`.

**Backend no arranca:**
Ver logs: `docker-compose logs backend`. Verificar que Docker Desktop esta corriendo.

**Seed no se ejecuto:**
Ejecutar manualmente: `docker-compose exec -e PYTHONPATH=/app backend python -m app.seed.run --force`

**Gemini no funciona (503):**
Verificar que `GEMINI_API_KEY` en `.env` es valida. Los puntos de retos de codigo libre se otorgan aunque Gemini falle.
