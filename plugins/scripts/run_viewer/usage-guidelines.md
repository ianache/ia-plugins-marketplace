# Guía de uso del visor de runs

El visor web muestra los runs de workflow (STD-RUN-001 y formatos anteriores) de los plugins: tareas, gates, evidencias y la base de conocimiento en `/kb`. Se distribuye como ejecutable, así que no hace falta instalar Python para verlo.

## 1. Descargar el ejecutable

Descárgalo del release [run-viewer-v0.1.0](https://github.com/ianache/ia-plugins-marketplace/releases/tag/run-viewer-v0.1.0):

| Sistema | Fichero |
| :--- | :--- |
| Windows | `run-viewer-windows.exe` |
| Linux | `run-viewer-linux` |
| macOS | `run-viewer-macos` |

En Linux y macOS, hazlo ejecutable una vez:

```sh
chmod +x run-viewer-linux     # o run-viewer-macos
```

## 2. Preparar el workspace

El workspace es la carpeta que contiene `.iap_kbm/`. Los runs están en:

```
<workspace>/.iap_kbm/<plugin>/runs/<run-id>/
```

Si no indicas `--workspace`, el visor usa la carpeta actual. Puedes elegir cualquier otra carpeta con `--workspace`, pero siempre la que **contiene** `.iap_kbm/`: apuntar directamente a `.iap_kbm/` no muestra ningún run.

Si todavía no tienes runs, el visor arranca igualmente y muestra la lista vacía.

## 3. Arrancar el visor

Desde la carpeta donde está el ejecutable (los ejemplos usan la ruta de un workspace de ejemplo; cámbiala por la tuya):

**Windows (PowerShell)**

```powershell
.\run-viewer-windows.exe --workspace "D:\ruta\a\mi-workspace"
```

**Linux / macOS**

```sh
./run-viewer-linux --workspace "/ruta/a/mi-workspace"
```

Al arrancar muestra la URL, por defecto:

```
Visor de runs en http://127.0.0.1:8765 (workspace: ...). Ctrl+C para salir.
```

Ábrela en el navegador: `http://127.0.0.1:8765`. La base de conocimiento está en `http://127.0.0.1:8765/kb`.

Para detenerlo, pulsa `Ctrl+C` en la terminal donde se ejecuta.

### Opciones

| Opción | Por defecto | Para qué sirve |
| :--- | :--- | :--- |
| `--workspace RUTA` | `.` (carpeta actual) | Carpeta que contiene `.iap_kbm/`. |
| `--port N` | `8765` | Puerto local. Cámbialo si ya está en uso. |
| `--host IP` | `127.0.0.1` | Dirección de escucha. Déjala en local: el visor no tiene autenticación. |
| `--repo RUTA` | carpeta actual | Raíz del repositorio con los `workflow.py` de los plugins. Solo hace falta para las acciones de escritura (ver sección 5). |

Ejemplo con otro puerto:

```sh
./run-viewer-linux --workspace "/ruta/a/mi-workspace" --port 8800
```

## 4. Cómo leer el visor

- **Lista de runs** (columna izquierda): plugin, identificador del run y estado (`IN_PROGRESS`, `DONE`…). Un run con todas las tareas `DONE`/`SKIPPED` y todos los gates aprobados aparece como `DONE`, aunque su `run.yaml` siga en `IN_PROGRESS`.
- **Tareas**: cada una muestra su estado y, al seleccionarla, el panel de detalle con:
  - Salidas y evidencias, con su verificación de integridad.
  - **Tiempos**: fecha y hora de la primera ejecución, de cierre, número de ejecuciones y duración en formato ISO 8601 (`PT2H30M`) con su equivalente legible.
  - Sesión de Claude Code vinculada, si la hay, con su actividad reciente y el botón **Ver log** para seguirla a pantalla completa.
- **Gates**: estado, criterios y decisión registrada.
- **Filtro «Solo alertas»**: muestra solo las evidencias con problemas.
- **Refresco**: el selector de la cabecera recarga los datos cada pocos segundos.
- **`/kb`**: documentos Markdown con frontmatter. Los diagramas ```` ```mermaid ```` se renderizan; el botón «Mapa de dependencias» muestra las relaciones entre documentos.

La URL recuerda el run y la tarea seleccionados (`?run=…&task=…`), así que puedes compartirla con otra persona que use el mismo workspace.

## 5. Acciones de escritura

El visor puede iniciar, enviar a revisión, completar, cancelar tareas, aprobar gates y vincular una sesión. Estas acciones:

- Solo se aceptan desde el propio equipo (`127.0.0.1`).
- Piden confirmación en el panel.
- Ejecutan el `workflow.py` del plugin, así que **necesitan Python instalado** en el equipo. El visor usa el `python` o `py` del PATH; para elegir otro, define la variable de entorno `IAP_PYTHON` con la ruta del intérprete.
- Necesitan el repositorio con los plugins. Por defecto busca `plugins/<plugin>/skills/*/scripts/workflow.py` en la carpeta actual; si estás en otra, indícalo con `--repo`:

```sh
./run-viewer-linux --workspace "/ruta/a/mi-workspace" --repo "/ruta/a/ia-plugins-marketplace"
```

- `approve-gate` registra como actor `human:<usuario del sistema operativo>`. Es una declaración local, no una autenticación.

### Ejecutar en terminal

En una tarea pendiente (o en curso), el botón **Ejecutar en terminal** abre dentro del visor una sesión de Claude Code en el workspace, con el prompt de la tarea:

- Pide confirmación antes de empezar. Si la tarea está pendiente, se inicia primero con la misma acción que «Iniciar».
- La sesión queda vinculada automáticamente al primer comando del workflow que ejecute con `--task`.
- Necesita `claude` en el PATH. Hay como máximo tres terminales abiertas a la vez.
- Cerrar la terminal termina la sesión.
- Solo funciona desde el propio equipo. El token de la página cambia en cada arranque del visor.

«Chat» (antes «Pregunta sobre el run») responde una pregunta sobre el run en modo solo lectura; no ejecuta la tarea.

Si solo quieres consultar runs, no necesitas nada de esto: el visor funciona sin Python ni repositorio.

## 6. Problemas frecuentes

| Síntoma | Causa y solución |
| :--- | :--- |
| `Address already in use` | El puerto está ocupado. Arranca con `--port` otro número. |
| La lista de runs está vacía | La ruta de `--workspace` no contiene `.iap_kbm/`. Revisa la ruta. |
| Un run aparece `IN_PROGRESS` pero todo está terminado | Versión anterior de `run_core` (antes de v0.9.0). El visor lo deriva como `DONE`; ejecutar cualquier comando del run lo corrige en disco. |
| Las acciones fallan con «workflow.py … no está en este repositorio» | Falta `--repo` o apunta a una carpeta sin el plugin. |
| Las acciones fallan con error de Python | No hay `python` ni `py` en el PATH. Instálalo o define `IAP_PYTHON`. |
| Los diagramas Mermaid aparecen como código | No hay conexión: Mermaid se carga desde un CDN. |
| Windows muestra un aviso de SmartScreen | El ejecutable no está firmado. Usa «Más información» → «Ejecutar de todas formas» si confías en el origen. |
| macOS bloquea el binario | Es un binario sin firmar descargado de internet. Quítale el atributo de cuarentena (`xattr -d com.apple.quarantine run-viewer-macos`) o ábrelo desde Ajustes → Privacidad y seguridad. |

## 7. Limitaciones conocidas

- No hay autenticación: cualquiera con acceso a la máquina puede ver el workspace. Mantén el visor en `127.0.0.1`.
- Las preguntas sobre un run usan el CLI de Claude Code si está instalado; sin él, esa función no responde.
- El ejecutable se ha probado en Windows. Linux y macOS se compilan en GitHub, pero no se han ejecutado en esta versión.
- Iniciar una tarea desde la web solo cambia su estado: no lanza ningún proceso de Claude Code. Para seguirla, vincula la sesión que la trabaja (botón «Vincular sesión…»).
