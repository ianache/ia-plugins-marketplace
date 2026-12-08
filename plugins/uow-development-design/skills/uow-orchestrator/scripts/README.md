# Scripts del orquestador

- `uow_orchestrator.py`: controlador fail-closed (`init`, `g0`, `expand`, `authorize`, `start`, `complete`, `gate`, `human`, `reopen`, `invalidate`, `cancel`, `waive`, `status`, `eligible`, `verify-authorization`).
- `gate_governance.py`: decisión determinista de gates (`AUTO`, `CONDITIONAL_HIL`, `MANDATORY_HIL`).
- `uow_package.py build`: genera `uow-package.yaml` v2 con el digest del paquete y el bloque `execution`; `verify` valida digest y `execution`.
- `check_uow_package.py`: checks `script` de cada gate.
