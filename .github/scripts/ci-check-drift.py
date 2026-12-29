#!/usr/bin/env python3
"""CI/CD drift detection wrapper for kb-quality-gate.yml"""

import sys
import os
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'plugins', 'scripts', 'iap_kbm_core'))

from iap_kbm_core.run_core import Run, cmd_check
import argparse
import yaml

def main():
    """Check for SHA256 drift in stable documents across all runs"""

    # Find all run directories
    runs_dir = Path('.').glob('.iap_kbm/*/runs/*')
    drift_found = []

    for run_path in runs_dir:
        if not (run_path / 'gates.yaml').exists():
            continue

        try:
            # Load gates
            with open(run_path / 'gates.yaml') as f:
                gates = yaml.safe_load(f)

            # Check for drift in approved gates
            for gate_id, gate_data in gates.items():
                if gate_data.get('status') == 'APPROVED':
                    for artifact in gate_data.get('artifacts', []):
                        artifact_path = run_path.parent.parent / artifact['path']
                        if artifact_path.exists():
                            import hashlib
                            file_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
                            if file_hash != artifact.get('sha256'):
                                drift_found.append({
                                    'run': run_path.name,
                                    'gate': gate_id,
                                    'artifact': artifact['path'],
                                    'recorded_hash': artifact.get('sha256'),
                                    'current_hash': file_hash
                                })
        except Exception as e:
            print(f"Error checking {run_path}: {e}")
            continue

    if drift_found:
        print(f"Derivacion detectada en {len(drift_found)} artefactos stable:")
        for d in drift_found:
            print(f"  - {d['artifact']} (run {d['run']}, gate {d['gate']}): SHA256 cambio")
        sys.exit(1)

    print("No hay derivacion SHA256 detectada en artefactos stable")
    sys.exit(0)

if __name__ == "__main__":
    main()
