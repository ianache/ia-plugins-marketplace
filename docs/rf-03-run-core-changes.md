# RF-03: Cambios en run_core.py para Compuertas de Calidad

## Cambios Requeridos

### 1. Import validate_okf (línea 8-9, después de yaml import)

```python
# Agregar al inicio:
sys.path.insert(0, str(_okf_pl.Path(__file__).parent))
try:
    from validate_okf import validate_okf_file
except ImportError:
    validate_okf_file = lambda f, **kw: []  # Fallback si no existe
```

### 2. Integrar en transición `complete` (CA-03.1)

En la sección donde se marca una tarea como DONE, antes de cambiar estado:

```python
# Validar outputs antes de pasar a DONE
if 'outputs' in task:
    for output_path in task['outputs']:
        errors = validate_okf_file(output_path, strict_kb=True)
        if errors:
            # Bloquear transition, marcar como BLOCKED
            task['status'] = 'BLOCKED'
            task['reason'] = f"Validation errors in {output_path}: {errors[0]}"
            return False
```

### 3. Integrar en transición `propose-gate` (CA-03.2)

Validar artifacts antes de PROPOSED:

```python
# Validar gate artifacts
for artifact in gate['artifacts']:
    errors = validate_okf_file(artifact['path'], strict_kb=True)
    if errors:
        raise ValueError(f"Gate {gate_id} artifacts invalid: {errors[0]}")
```

### 4. Integrar en transición `approve-gate` (CA-03.2)

Usar okf_check_promotable antes de okf_promote():

```python
# Reemplazar okf_promote() call con:
files_to_promote = [artifact['path'] for artifact in gate['artifacts']]
for f in files_to_promote:
    is_promotable, check_errors = okf_check_promotable(ws, f, force=False)
    if not is_promotable:
        raise ValueError(f"Artifact {f} not promotable: {check_errors}")

recs = okf_promote(ws, files_to_promote)
```

### 5. Nuevo comando: `check --ci` (CA-03.3)

Agregar nuevo subcommand en argparse:

```python
parser_check = subparsers.add_parser('check', help='Verificar integridad')
parser_check.add_argument('--ci', action='store_true', help='Modo CI: detectar deriva')
parser_check.add_argument('--workspace', required=True, help='Workspace root')
```

Implementación:

```python
def check_ci(workspace):
    """Detecta derivación SHA256 y referencias rotas."""
    ws = Path(workspace)
    
    # 1. Scan pathmap.json para todos los docs stable
    # 2. Para cada stable en gates.yaml, verificar sha256 coincide
    # 3. Reportar drift
    
    drift_files = okf_drift(ws, registered_artifacts)
    if drift_files:
        print(f"Drift detected in {len(drift_files)} files:")
        for f in drift_files:
            print(f"  - {f}")
        return 1
    return 0
```

## Estado Actual

- ✅ Task 1: okf_check_promotable() completada
- ✅ Task 2: validate_okf.py completada
- ⏳ Task 3: run_core.py - Cambios requeridos arriba (implementar manualmente o con subagent)
- ⏳ Task 4: STD-RUN-001 v0.2.0 - Crear v0.2.0 con nuevas secciones
- ⏳ Task 5: sync_promote.py y sync_core.py - Actualizar para propagar cambios
- ⏳ Task 6: Consolidar tests - Agregar tests finales para RF-03

## Notas

- run_core.py es archivo crítico, cambios deben sincronizarse a todos los plugins
- okf_check_promotable() ahora requiere force=True para forzar promoción (CA-01.4)
- validate_okf_file() requiere --strict-kb para modo KB completo
