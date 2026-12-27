# Proyecto: Coche Biblioteca

Sistema personal de gestión de fichas de personaje para rol de mesa (tabletop),
organizadas por Universos Alternos (AUs). Backend FastAPI + PostgreSQL por
capas (routers → services → repositories → entities), frontend Angular 17+.
Usuario único (`coche`, administrador). El backend está funcional y en
extensión activa.

## Reglas no negociables

- Respeta siempre la arquitectura en capas: `routers → services →
  repositories → entities`. Los repositories son funciones planas (no
  clases) que reciben `db: Session` y nunca contienen lógica de negocio; las
  validaciones y reglas de negocio viven únicamente en `services/`.
- Nunca inventes ni asumas reglas de negocio, campos de schema, constraints
  o endpoints que no estén documentados en `docs/reglas-negocio.md` o
  verificados directamente en el código fuente. Ante la duda, lee el
  archivo real antes de generar código.
- Un cambio solo se considera terminado si pasa `black --check` y la suite
  de pytest correspondiente a la(s) capa(s) modificada(s) (ver
  `docs/practicas.md`).
- Si introduces o modificas una entidad, un campo de schema o una regla de
  negocio, actualiza `docs/reglas-negocio.md` en el mismo cambio en que la
  introduces. No lo dejes para después.
- Todo nombre de variable, función, clase, campo o mensaje de error va en
  español, siguiendo el estilo ya existente en el proyecto.

## Contexto del proyecto

@docs/arquitectura.md
@docs/reglas-negocio.md
@docs/practicas.md