---
name: kb-ci-cd-initializer
description: Inicializador de CI/CD que detecta GitHub/GitLab y genera workflows con filtrado de carpetas KB
metadata:
  version: "0.2.0"
---

# KB CI/CD Initializer

**Propósito:** Detectar el repositorio (GitHub o GitLab) e inicializar workflows de calidad KB automáticamente.

## Requisitos

- Repositorio git con remote configurado (`origin`)
- Permisos para escribir en `.github/workflows/` (GitHub) o `.gitlab-ci.yml` (GitLab)
- Python 3.9+

## Uso

Invocar con el workspace (ruta del repositorio):

```bash
# Desde Claude Code
/kb-ci-cd-initializer --workspace <ruta-repo>

# O desde línea de comandos
python plugins/kb-quality-consistency-assurance/scripts/init_ci_cd.py <ruta-repo>
```

## Comportamiento

### 1. Detección de Repositorio
- Ejecuta `git remote -v` para detectar si es GitHub o GitLab
- URLs de GitHub: `github.com`
- URLs de GitLab: `gitlab.com` u otro host de GitLab
- Si no detecta, pregunta explícitamente al usuario

### 2. Generación de Workflows

#### Para GitHub
Crea/actualiza:
- `.github/workflows/kb-quality-gate.yml` — Validación OKF + drift + reportes
- `.github/scripts/ci-check-drift.py` — Script de detección de drift (solo carpetas KB)

#### Para GitLab
Crea:
- `.gitlab-ci.yml` — Pipeline equivalente con jobs para validación, drift, reportes
- `.gitlab/scripts/check-drift.py` — Script de detección de drift en sintaxis GitLab (solo carpetas KB)

#### Filtrado de Carpetas (Monorepo)
El inicializador genera scripts de validación que **excluyen** la carpeta `codebase` (código fuente) y **solo analizan** estas carpetas KB:
- `business/` — Modelos y contextos de negocio
- `architecture/` — Decisiones y diseños arquitectónicos
- `requirements/` — Especificaciones de requisitos
- `testing/` — Estrategias, casos y documentación de pruebas
- `design/` — Diseño de UX/UI
- `management/` — Gestión de proyectos y procesos

Los scripts generados (`.github/scripts/ci-check-drift.py` y `.gitlab/scripts/check-drift.py`) implementan este filtrado automáticamente en la detección de drift y validación de artefactos `stable`.

### 3. Idempotencia
- Si los archivos ya existen, respalda con `.bak` antes de sobrescribir
- Registra cambios en `CHANGELOG.md` del plugin
- Genera reporte de inicialización (`init-report.json`)

## Protocolo Epistémico (CA-04.3)

No genera documentos OKF; solo infraestructura CI/CD. No propaga `x-condition` ni bloquea promociones.

## Contrato de Ejecución

**Entrada:**
- `workspace`: ruta del repositorio git (requerida)
- `--force`: sobrescribir sin respaldo (opcional)

**Salida:**
```json
{
  "status": "success|error|user-input-required",
  "platform": "github|gitlab|unknown",
  "files_created": ["path1", "path2"],
  "files_modified": ["path3"],
  "backups": ["path.bak"],
  "message": "descripción del resultado",
  "next_steps": ["paso 1", "paso 2"]
}
```

**Errores:**
- No es un repositorio git: `error: not a git repository`
- Remote no configurado: `error: no git remote found`
- Permisos insuficientes: `error: permission denied writing to .github/workflows/`

## Recursos

- `templates/github-workflow.yml` — Plantilla GitHub Actions
- `templates/gitlab-ci.yml` — Plantilla GitLab CI
- `scripts/init_ci_cd.py` — Implementación del inicializador (genera `check-drift.py` con filtrado de carpetas KB)
- `scripts/validate_workflow.py` — Validador del DAG de workflows

## Configuración de Carpetas

El script de drift generado filtra automáticamente archivos OKF según estas reglas:
- **Incluir:** `business`, `architecture`, `requirements`, `testing`, `design`, `management`, `plugins/`
- **Excluir:** `codebase`, cualquier archivo fuera de las carpetas incluidas

Esto garantiza que en repositorios monorepo donde `codebase/` contiene código fuente, la validación OKF se ejecute solo sobre la Knowledge Base.

## Relación con Oleada 1

Oleada 1 implementó RF-01 a RF-05 con workflows de GitHub. Oleada 2 (este skill) parametriza la infraestructura para soportar tanto GitHub como GitLab, permitiendo que organizaciones elijan su plataforma sin duplicar lógica de gates.
