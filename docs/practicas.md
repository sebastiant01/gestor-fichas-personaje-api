# Prácticas de desarrollo y criterios de "terminado"

## Estructura de tests

`src/tests/` tiene tres carpetas que reflejan las capas de la arquitectura:

- `repository-test/` — prueba funciones de `repositories/` directo contra
  la sesión de BD, sin pasar por reglas de negocio.
- `service-test/` — prueba la lógica de `services/` (reglas de negocio,
  validaciones, excepciones), usando `db: Session` directamente.
- `routers-test/` — pruebas de integración HTTP reales vía `TestClient`,
  incluyendo autenticación con headers JWT.

Cada capa se prueba por separado: una regla de negocio nueva necesita
como mínimo un test en `service-test/` (y usualmente uno espejo en
`routers-test/` si se expone por un endpoint).

## Fixtures (`src/tests/conftest.py`)

- `engine`: SQLite en memoria (`sqlite:///:memory:`) con `StaticPool`,
  crea y destruye todas las tablas por test.
- `db`: sesión por test, con `rollback()` al finalizar.
- `client`: `TestClient` de FastAPI con `get_db` sobreescrito a la sesión
  de test vía `app.dependency_overrides`. Durante cada test sustituye
  temporalmente el almacenamiento Redis del limitador por un
  `MemoryStorage` limpio (`limits.storage.MemoryStorage`) y lo restaura
  al finalizar, evitando interferencias entre workers de xdist y
  dependencias de Redis en la suite.
- `token_admin` / `headers_admin`: JWT y headers listos para peticiones
  autenticadas (requieren una fixture local `usuario_admin` en el archivo
  de test que los use).

Patrón de fixtures dentro de cada archivo de test: `usuario_base`/
`usuario_admin` → `au_base` → `ficha_base`, encadenadas por dependencia.
No duplicar el setup de un test a otro: extender vía fixtures nuevas que
dependan de las existentes.

## Convención de nombres de test

`test_<acción>_<escenario>`, por ejemplo:
`test_crear_au_nombre_vacio`, `test_obtener_fichas_por_au_inexistente`,
`test_actualizar_ficha_usuario_incorrecto`.

Cada regla de negocio o validación lleva su propio test de caso exitoso
y, por separado, uno por cada excepción que puede lanzar (no se agrupan
varios `assert` de escenarios distintos en un mismo test).

## Formato

Black es obligatorio. Antes de dar cualquier cambio por terminado:

```bash
python -m black src/ --check --quiet
```

## Docstrings

Estilo Google, en español, con `Args`/`Returns`/`Raises` cuando la
función tiene parámetros, retorno o puede lanzar excepciones de dominio
(ver cualquier función de `services/` como referencia).

## Criterios de aceptación reales (de `.github/workflows/ci_backend.yml`)

Un cambio no está terminado hasta que pase, en este orden:

1. `python -m pytest src/tests/ -q -n auto` — toda la suite en verde.
2. `python -m black src/ --check --quiet` — sin reformateos pendientes.

El CI corre contra `DATABASE_URL=sqlite:///:memory:`, con
`ACCESS_TOKEN_EXPIRE=20` y `REFRESH_TOKEN_EXPIRE=4` como variables fijas
de prueba — no asumir que la configuración de producción usa estos
mismos valores.

## Definición de "terminado" para cualquier tarea

- Código implementado siguiendo `docs/arquitectura.md`.
- Tests nuevos o actualizados en la(s) carpeta(s) correspondiente(s).
- `pytest` y `black --check` pasan.
- Si la tarea introdujo o modificó una entidad, un campo de schema o una
  regla de negocio: `docs/reglas-negocio.md` quedó actualizado en el
  mismo cambio.