# Arquitectura

## Stack

- **Lenguaje**: Python 3.12
- **Framework web**: FastAPI 0.140
- **ORM**: SQLAlchemy 2.0 (API moderna: `Mapped`, `mapped_column`)
- **Base de datos**: PostgreSQL (Neon), driver `psycopg[binary]` 3
- **Migraciones**: Alembic
- **Validación**: Pydantic v2
- **Seguridad**: Argon2 (`argon2-cffi`) para contraseñas, PyJWT para tokens
- **Caché**: Redis (`hiredis`), patrón cache-aside
- **Multimedia**: Cloudinary (subida/borrado de imágenes)
- **Testing**: pytest, pytest-cov, pytest-mock, pytest-xdist, httpx, SQLite
  en memoria con `StaticPool`
- **Formato**: Black

`api_config.py` vive en la raíz del repo (no dentro de `src/`) porque
Uvicorn/Gunicorn necesitan resolver `api_config:app` directamente.

## Capas y responsabilidad de cada una

### `entities/` — Modelos ORM

- Usan `Mapped` + `mapped_column`, nunca la sintaxis clásica de columnas.
- Siempre llevan `from __future__ import annotations` y un bloque
  `if TYPE_CHECKING:` para los imports cruzados entre entidades, evitando
  imports circulares.
- Llevan un `__init__` manual explícito (no confían solo en el que genera
  SQLAlchemy); los campos autogenerados por la BD (ids, timestamps) no se
  reciben por parámetro.
- Las relaciones usan `relationship(..., back_populates=..., foreign_keys=...)`
  explícito en ambos lados.

### `repositories/` — Acceso a datos

- Funciones planas (no clases), primer parámetro siempre `db: Session`.
- Sin lógica de negocio ni validaciones: solo construir queries, hacer
  `commit`/`refresh`, y devolver entidades o `None`.
- Ejemplo de referencia: `src/repositories/au_repository.py`.

### `services/` — Lógica de negocio

- Validan datos de entrada, verifican propiedad del recurso (`id_usuario`),
  aplican las reglas de negocio (ver `docs/reglas-negocio.md`) y lanzan las
  excepciones de dominio correspondientes.
- Construyen las claves de caché y las invalidan tras cualquier mutación
  (patrón cache-aside, ver sección Caché más abajo).
- Ejemplo de referencia: `src/services/au_service.py`.

### `schemas/` — Contratos Pydantic

- Un trío por entidad: `<Entidad>Create`, `<Entidad>Update`, `<Entidad>Response`.
- `id_usuario` **nunca** aparece en `Create` ni `Update`: siempre se obtiene
  del JWT en el router vía `get_id_usuario(payload)`.
- `Response` siempre lleva `model_config = ConfigDict(from_attributes=True)`.
- Campos exactos de cada schema: ver `docs/reglas-negocio.md`.

### `routers/` — Endpoints HTTP

- Inyectan `db: Annotated[Session, Depends(get_db)]` y
  `payload: Annotated[dict[str, Any], Depends(verificar_admin)]`.
- Delegan toda la lógica al service correspondiente; nunca acceden a
  repositories directamente.
- Al actualizar, pasan `**datos.model_dump(exclude_none=True)` al service.

### `exceptions/` — Excepciones de dominio

- Toda excepción hereda de `AppException` (mensaje + código HTTP +
  headers opcionales).
- Subclases existentes: `ErrorNoEncontrado` (404), `ErrorDatosInvalidos`
  (400), `ErrorNoAutorizadoJWT` (401). Para un caso nuevo que no encaje,
  usar `AppException` directamente con el código HTTP explícito (ver el
  409 de nombre duplicado en `au_service.py`).
- `exception_handlers.py` las captura globalmente y responde siempre con
  `{"exito": false, "mensaje": ..., ["detalles"]}`.

### `utils/` — Utilidades transversales

- `hash_password.py`: hash/verificación Argon2.
- `jwt_auth.py`: creación, validación y renovación de JWT (access/refresh).
- `image_manager.py`: subida/borrado en Cloudinary.
- `caching_redis.py`: helpers de cache-aside.
- `limiter_config.py`: instancia `limiter` de `slowapi` (clave por IP
  remota, almacenamiento en Redis) usada para rate limiting en endpoints
  sensibles como `/auth/login`. Se registra en `app.state.limiter`.

## Patrón de autenticación

- `OAuth2PasswordBearer` + login por formulario (`username`/`password`).
- Solo usuarios con `es_admin=True` pueden iniciar sesión.
- El JWT lleva los claims `sub` (id_usuario), `nombre_usuario`, `es_admin`.
- Access y refresh token tienen duraciones distintas
  (`ACCESS_TOKEN_EXPIRE` en minutos, `REFRESH_TOKEN_EXPIRE` en días).
- `verificar_admin` es la dependencia usada en absolutamente todos los
  endpoints protegidos.
- `/auth/login` está protegido con rate limiting (`3/hour` por IP) vía
  `@limiter.limit("3/hour")`; al excederlo se responde HTTP 429 mediante
  el handler global de `RateLimitExceeded`.

## Patrón de caché (cache-aside)

- Clave con prefijo legible: `<recurso>:usuario:<id_usuario>:<filtros>`.
- TTL por defecto de 120 segundos.
- Toda mutación (crear/actualizar/eliminar) invalida por prefijo, nunca
  clave por clave suelta.
- Degradación silenciosa: cualquier `RedisError` se captura y la app sigue
  funcionando directo contra PostgreSQL sin romper la petición.

## Convenciones

- Español en nombres de variables, funciones, clases, mensajes de error y
  docstrings. `snake_case` para funciones/variables, `PascalCase` para
  clases.
- Mensajes de error de cara al cliente empiezan con `"Error: "`.