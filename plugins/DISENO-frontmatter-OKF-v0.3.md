# Diseño — Frontmatter base común y alineación a OKF v0.3

> Estado: **solo diseño**. No implementado en ningún plugin. Pendiente de aprobación humana.
> Fecha: 2026-11-28 · Rama de trabajo: `feat/status-solo-frontmatter`

## 1. Fuentes y límites de la verificación

| Fuente | Qué aporta | Límite |
|---|---|---|
| Artículo de Google Cloud «What's new in OKF v0.3» (18-nov-2026) | Cambios de v0.3: solo verificaciones vigentes, actores, `superseded_by`, `index.md` con `okf_version` y `license`, resolución de rutas, extensiones `x-`, política de versiones | No documenta el esquema normativo completo: no cubre `stale_after` ni la lista completa de campos. |
| `SPEC.md` del repositorio `open-knowledge-format` (v0.2) | Campos core, provenance, trust, lifecycle (`status`, `stale_after`), conformidad §11 | Es v0.2. Indica que el desarrollo se movió a otro repositorio con v0.3. |
| Especificación v0.3 normativa (`knowledge-catalog/okf/SPEC.md`) | Texto normativo completo | **No verificado.** La lectura quedó bloqueada por falta de aprobación de acceso. Hay que confirmarla antes de implementar. |

Cualquier afirmación marcada «(v0.2)» debe revalidarse contra la especificación v0.3 normativa.

## 2. Qué cambia en OKF v0.3 (confirmado en el artículo)

1. **Único requerido:** `type`. Los `.md` sin `type` son omitidos por los consumidores.
2. **Solo cuentan las verificaciones vigentes:** una verificación es vigente si `verified[].at >= generated.at`. Las anteriores quedan como historial.
3. **Actores:** `human:<id>`, `team:<id>` (nuevo en v0.3), `process:<id>` y `<producer>/<version>` para herramientas. Solo `human:` cuenta como revisión humana; `team:` no.
4. **Rutas (ruptura):** `resource`, `superseded_by`, `executor.resource` y enlaces se resuelven **relativos al archivo que los contiene**; `/…` desde la raíz del bundle; con esquema, URL absoluta. Para bundles v0.2 o sin versión, se admite fallback a la raíz del bundle.
5. **`index.md` de la raíz:** frontmatter con `okf_version`, `title`, `description` (orientada a enrutamiento) y `license`.
6. **Extensiones:** claves propias con prefijo `x-<productor>-<nombre>`. OKF futuro no definirá claves `x-`.
7. **Política de versiones:** antes de 1.0, los MINOR pueden romper compatibilidad, documentando fallback.
8. **Movimientos y retiro:** dejar un concepto `deprecated` en la ruta antigua que apunte a la nueva (`superseded_by`).

## 3. Lo que la especificación v0.2 define (base para el diseño)

| Clave | Requisito | Valores / regla |
|---|---|---|
| `type` | Obligatoria | No centralizado |
| `title`, `description`, `resource`, `tags` | Recomendadas | `tags` es lista |
| `sources` | Opcional | Lista; cada entrada exige `resource` |
| `generated` | Opcional | `{by, at}`; `by` obligatorio dentro |
| `verified` | Opcional | Lista de `{by, at}` |
| `status` | Opcional | `draft` \| `stable` \| `deprecated`; **default `stable` si falta** |
| `stale_after` | Opcional | ISO 8601 con zona; obsoleto cuando `now >= stale_after`; sin default |

Nota: v0.2 indica que `superseded_by` y `condition` **no están definidas**. Ambas son candidatas a extensión de productor en nuestro perfil.

## 4. Base común propuesta (perfil COMSATEL sobre OKF)

### 4.1 Obligatorios en todo Markdown entregable

| Clave | Origen | Regla |
|---|---|---|
| `type` | OKF | Sigla del catálogo del plugin |
| `id` | Perfil | Estable, único, con el prefijo del plugin |
| `title` | OKF (recomendada) | Obligatoria en el perfil |
| `description` | OKF (recomendada) | Obligatoria en el perfil; una frase de cobertura |
| `version` | Perfil | SemVer entre comillas |
| `status` | OKF | `draft` \| `stable` \| `deprecated`. **Siempre explícito**, aunque sea `draft`; no confiar en el default `stable` |
| `generated` | OKF | `{by, at}`; `at` ISO 8601 con offset explícito (UTC permitido) |
| `sources` | OKF | Lista no vacía salvo justificación; cada `resource` resoluble con la regla de rutas v0.3 |
| `owner` | Perfil | Actor `human:` o `team:` |
| `classification` | Perfil | Valor del catálogo de clasificación |
| `tags` | OKF (recomendada) | Minúsculas, sin duplicados |

### 4.2 Condicionales (solo cuando aplican)

| Clave | Cuándo | Regla |
|---|---|---|
| `verified` | Existe una verificación real | Lista de `{by, at}`; `by` `human:` para revisión humana. Nunca fabricada |
| `stale_after` | El contenido tiene vigencia | ISO 8601 con offset |
| `superseded_by` | `status: deprecated` con reemplazo | Ruta relativa al archivo o `/` desde la raíz del bundle |
| `x-condition` | Documento con estado operativo **y** `status: draft` (§5) | Decisión D1 (aprobada, nombre definitivo `x-condition`); vigencia limitada a `draft` por D6 (aprobada) |

### 4.3 Reglas del perfil que se mantienen

- `status` solo en el frontmatter; nunca como asignación en el cuerpo (regla aprobada).
- `verified` solo con verificación real y separado de `status`.
- `status: stable` se asigna únicamente al aprobar el gate (actor `human:`); ver §5.1 y D6.
- `generated.at` ISO 8601 con offset.

## 5. Estado operativo frente a ciclo de vida

`status` describe el **ciclo de vida del documento** (OKF). Los estados que hoy aparecen en los plugins describen **estado operativo** y no encajan en esos tres valores:

| Familia de estado | Valores observados | Documentos donde aparece |
|---|---|---|
| Gates / readiness | `READY`, `REQUIRES_REVIEW`, `BLOCKED`, `READY_FOR_DEV` | Handoff, gates, coverage matrix |
| Revisiones | `passed`, `failed`, `blocked`, `pending_approval` | Gate records, test design gates |
| Completitud | `complete`, `partial`, `blocked` | Informes de contexto, referencias kb |
| Hallazgos KB | `suspected`, `confirmed`, `unverified`, `resolved`, `accepted_risk` | Findings de kb-quality |
| Respuestas HIL | `approved: false` (booleano), `condition` distinto de `passed` hasta cerrar HIL 2 | answer-impact-gate.yaml |

Criterio propuesto: si el valor describe **si el documento puede usarse o qué falta**, es `condition`; si describe **en qué fase de vida está el documento**, es `status`.

### 5.1 Vigencia de `x-condition` (D6, aprobada)

`x-condition` responde «qué falta o si ya puede usarse» y solo tiene sentido mientras el documento está en elaboración. Regla propuesta:

| `status` | `x-condition` |
|---|---|
| `draft` | Permitida y esperada (`READY`, `REQUIRES_REVIEW`, `BLOCKED`, `pending_approval`, …) |
| `stable` | Si la clave existe, su valor es `null` (`x-condition: null`): la aprobación del gate cierra el estado operativo |
| `deprecated` | Valor `null` si la clave existe |

- Al aprobar el gate (`draft` → `stable`) el valor pasa a `null` junto con el cambio de `status`; la clave se conserva, y si el documento no la tenía no se crea.
- Al reabrir (`stable` → `draft`, por retroceso o edición) la clave no se restituye sola: la reescribe la skill productora, y hasta entonces el documento se considera sin evaluar.
- Un documento `stable` con `x-condition` distinto de `null` es una inconsistencia que el validador debe reportar.

## 6. Decisiones que requieren aprobación

- **D1 — Nombre de la clave operativa. Decisión: `x-condition`** (aprobada por el responsable; el productor es `iap`, como en `.iap_kbm`).
  - Usa el prefijo `x-` que OKF v0.3 reserva para extensiones, y cumple la convención `x-<productor>-<nombre>` (productor `iap`, nombre `condition`).
  - Migración: los documentos que hoy usan `condition` deben renombrarse a `x-condition`.
- **D2 — `id`, `owner`, `classification`, `version` y otras claves del perfil (aprobada).** OKF no las define. Propongo mantenerlas como claves del perfil y documentar en el perfil que son extensiones; si el consumidor OKF las ignora, no rompen conformidad.
- **D3 — Default de `status` (aprobada).** Recomiendo declarar `status` siempre, para que ningún documento dependa del default `stable` de v0.2.
- **D4 — Resolución de rutas (aprobada).** Los `resource` y `sources[].resource` de los packs deben revisarse contra la regla v0.3 (relativa al archivo). Hoy algunos asumen rutas desde la raíz del plugin.
- **D6 — Vigencia de `x-condition` (aprobada).** Solo tiene valor con `status: draft` (§5.1); al pasar a `stable` el valor queda `null`. Implementado en el bloque `okf-promote` (`okf_null_condition`); los validadores deben marcar `stable` + `x-condition` no nulo.
- **D5 — `index.md` de cada bundle (aprobada).** Añadir `okf_version: "0.3"`, `title`, `description` y `license`.

## 7. Impacto (clasificación según AGENTS.md)

| Cambio | Clasificación propuesta | Versión |
|---|---|---|
| Declarar `status` siempre explícito | SOLO_COPIA / REQUIERE_AJUSTE | MINOR |
| Renombrar operativos a `x-condition` (D1) | ROMPE_COMPATIBILIDAD | MINOR (0.y.z) |
| Resolución de rutas relativa al archivo (D4) | ROMPE_COMPATIBILIDAD | MINOR (0.y.z) |
| `index.md` con `okf_version` y `license` (D5) | REQUIERE_AJUSTE | MINOR |

Antes de implementar: confirmar la especificación v0.3 normativa y que las rupturas listadas coincidan con su texto.

## 8. Pasos siguientes

1. Confirmar el texto normativo v0.3 (aprobación de acceso pendiente).
2. D1–D5 decididas (D1 ajustada a `x-condition`).
3. Medir el impacto por plugin con el mismo método de impacto (sin cambios de código hasta aprobación).
4. Implementar y validar con `sync_std.py --check` y las pruebas de cada plugin.
