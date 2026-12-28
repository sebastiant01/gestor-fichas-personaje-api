# Reglas de negocio y contratos de datos

> Toda regla o campo nuevo debe añadirse aquí en el mismo cambio que lo
> introduce. Si un campo o regla no aparece aquí, no debe asumirse ni
> inventarse: hay que verificarlo en el código fuente antes de generar
> cambios relacionados.

## Entidades y relaciones

| Entidad | Campos propios | Relaciones |
|---|---|---|
| `Usuario` (`usuarios`) | `id_usuario` (UUID PK), `nombre_usuario` (str(40), único), `contrasena_hash` (Text), `es_admin` (bool, default `False`) | 1→N `Au`, 1→N `FichaPersonaje` |
| `Au` (`aus`) | `id_au` (UUID PK), `id_usuario` (FK), `nombre_au` (str(50), not null), `descripcion_au` (Text, nullable) | N→1 `Usuario`, 1→N `FichaPersonaje` |
| `FichaPersonaje` (`fichas_personajes`) | `id_ficha_personaje` (UUID PK), `id_usuario` (FK), `id_au` (FK), `nombre_personaje` (str(100)), `sexo` (str(30)), `edad` (SmallInteger, nullable), `fecha_cumpleanos` (Date), `signo_zodiacal` (str(20), nullable), `descripcion_personaje` (Text, nullable), `url_imagen` (Text, nullable), `url_musica` (Text, nullable) | N→1 `Usuario`, N→1 `Au` |

Todas llevan `fecha_creacion` (`server_default=func.now()`) y
`fecha_edicion` (`onupdate=func.now()`, nullable).

Constraint explícito: `UniqueConstraint("id_usuario", "nombre_au")` en
`Au` (`uq_au_usuario_nombre`) — un usuario no puede tener dos AUs con el
mismo nombre.

## Reglas de negocio (origen: `src/services/*.py`)

1. **Edad condicionada al AU**: el campo `edad` de una ficha solo puede
   tener valor si el AU al que pertenece contiene `"idols"` en su nombre
   (comparación case-insensitive: `"idols" in au.nombre_au.lower()`). Si
   el AU no es "idols" y se envía `edad`, se lanza `ErrorDatosInvalidos`.
   Si el AU sí es "idols" y `edad <= 0`, también se lanza
   `ErrorDatosInvalidos`. *(`ficha_personaje_service.crear_ficha_personaje`,
   `actualizar_ficha`)*

2. **Nombre de AU único por usuario**: no se puede crear ni renombrar un
   AU a un nombre que ya existe para ese usuario → `AppException` 409.
   *(`au_service.crear_au`, `actualizar_au`)*

3. **Ownership en todo recurso**: toda operación de lectura, actualización
   o borrado sobre un `Au` o una `FichaPersonaje` valida que
   `recurso.id_usuario == id_usuario` del JWT; si no coincide →
   `AppException` 403. *(presente en `au_service` y
   `ficha_personaje_service`, en cada `obtener_*_por_id`, `actualizar_*`,
   `eliminar_*`)*

4. **Borrado de AU con fichas asociadas**: no hay validación explícita a
   nivel de service; la FK `fichas_personajes.id_au` no declara
   `ondelete`, por lo que PostgreSQL aplica el comportamiento por defecto
   (equivalente a `RESTRICT`) y la operación falla a nivel de base de
   datos si existen fichas asociadas.

5. **Nombres de personaje repetidos entre AUs**: está permitido que el
   mismo `nombre_personaje` exista en distintos AUs de un mismo usuario;
   no hay restricción de unicidad sobre ese campo. *(confirmado por
   `test_crear_ficha_mismo_nombre_distinto_au`)*

6. **PATCH sin datos**: toda actualización (`Au` o `FichaPersonaje`)
   requiere al menos un campo no nulo; si el dict resultante queda vacío
   → `ErrorDatosInvalidos` ("No se enviaron datos para actualizar").

7. **Login restringido a administradores**: `/auth/login` solo emite
   tokens si `usuario.es_admin is True`; de lo contrario →
   `ErrorNoAutorizadoJWT` (401), incluso con contraseña correcta.

8. **Contraseña de usuario**: al crear un usuario, la contraseña debe
   tener más de 5 caracteres y ser alfanumérica (`isalnum()`); si no se
   cumple → `ErrorDatosInvalidos`. *(`usuario_service.crear_usuario`)*

9. **Imágenes**: solo se aceptan `image/jpg`, `image/jpeg`, `image/png`,
   `image/webp` (`TIPOS_PERMITIDOS`). El `public_id` en Cloudinary es
   determinístico (`str(id_ficha_personaje)`) con `overwrite=True` e
   `invalidate=True`, para no acumular archivos huérfanos. Los fallos de
   Cloudinary al **borrar** una imagen se capturan y se ignoran
   silenciosamente (no bloquean la operación sobre la ficha).

10. **Rango de búsquedas por fecha**: `dia` debe estar entre 1 y 31,
    `mes` entre 1 y 12 — validado tanto en el `Query` de FastAPI como de
    nuevo en el service (`ErrorDatosInvalidos` si se viola).

11. **Rate limiting en login**: el endpoint `POST /auth/login` tiene un
    límite de 3 peticiones por hora por dirección IP (`3/hour` vía
    `slowapi`, `key_func=get_remote_address`). Al superar el límite,
    responde HTTP 429 con
    `"Demasiados intentos. Inténtelo de nuevo más tarde."`. El limitador
    se define en `src/utils/limiter_config.py` con almacenamiento en
    Redis (`storage_uri` construido desde `REDIS_USERNAME`,
    `REDIS_PASSWORD`, `REDIST_HOST_NAME` y `REDIS_PORT`).
    *(`auth_router.login_usuario`, `api_config.app.state.limiter`,
    `exception_handlers.rate_limit_exceeded_handler`)*

## Schemas — campos exactos

### `AuCreate` / `AuUpdate` / `AuResponse` (`src/schemas/au_schema.py`)

| Campo | Create | Update | Response |
|---|---|---|---|
| `nombre_au` | `str`, requerido, `min_length=1, max_length=50` | `Optional[str]`, `min_length=1, max_length=50` | `str` |
| `descripcion_au` | `Optional[str]`, `max_length=500` | `Optional[str]`, `max_length=500` | `Optional[str]` |
| `id_au` | — | — | `UUID` |
| `id_usuario` | — | — | `UUID` |
| `fecha_creacion` | — | — | `datetime` |
| `fecha_edicion` | — | — | `Optional[datetime]` |

### `FichaPersonajeCreate` / `Update` / `Response` (`src/schemas/ficha_personaje_schema.py`)

| Campo | Create | Update | Response |
|---|---|---|---|
| `id_au` | `UUID`, requerido | `Optional[UUID]` | `UUID` |
| `nombre_personaje` | `str`, requerido, `min_length=1, max_length=100` | `Optional[str]`, misma validación | `str` |
| `sexo` | `str`, requerido, `min_length=1, max_length=30` | `Optional[str]`, misma validación | `str` |
| `fecha_cumpleanos` | `date`, requerido | `Optional[date]` | `date` |
| `edad` | `Optional[int]`, `gt=0` | `Optional[int]`, `gt=0` | `Optional[int]` |
| `signo_zodiacal` | `Optional[str]`, `max_length=20` | `Optional[str]`, `max_length=20` | `Optional[str]` |
| `descripcion_personaje` | `Optional[str]` | `Optional[str]` | `Optional[str]` |
| `url_imagen` | `Optional[str]` | `Optional[str]` | `Optional[str]` |
| `url_musica` | `Optional[str]` | `Optional[str]` | `Optional[str]` |
| `id_ficha_personaje` | — | — | `UUID` |
| `id_usuario` | — | — | `UUID` |
| `fecha_creacion` | — | — | `datetime` |
| `fecha_edicion` | — | — | `Optional[datetime]` |

**`id_usuario` no existe en ninguno de los dos `Create`/`Update` de
ninguna entidad** — viene siempre del JWT en el router. No añadirlo a un
schema de entrada bajo ninguna circunstancia.

### `UsuarioCreate` / `Update` / `Response` (`src/schemas/usuario_schema.py`)

| Campo | Create | Update | Response |
|---|---|---|---|
| `nombre_usuario` | `str`, requerido, `min_length=1, max_length=40` | `Optional[str]`, `min_length=1, max_length=40` | `str` |
| `contrasena` | `str`, requerido, `min_length=6, max_length=15` | `Optional[str]`, `min_length=6` | — (nunca se expone) |
| `id_usuario` | — | — | `UUID` |
| `es_admin` | — | — | `bool` |
| `fecha_creacion` | — | — | `datetime` |
| `fecha_edicion` | — | — | `Optional[datetime]` |

### Auth (`src/schemas/auth_schema.py`)

- `TokenResponse`: `access_token: str`, `refresh_token: str`,
  `token_type: str = "bearer"`.
- `RefreshTokenResponse`: `refresh_token: str`.