#!/usr/bin/env python3
"""Oleada 3: Add CA-04.2 and CA-04.3 protocols to 40+ specialized skills"""

import json
import sys
from pathlib import Path
from datetime import datetime


CA_04_2_TEXT = """**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
"""

CA_04_3_TEXT = """**Protocolo Epistémico (CA-04.3):**

Si alguna entrada obligatoria (documento OKF requerido) está en `draft` o no es `stable`:
- Marcar documento de salida con `x-condition: waived-upstream`
- NO promocionar a `stable` hasta que la entrada sea `stable`
- Registrar en `ledger.yaml` la decisión y justificación
"""


def find_skills_to_update():
    """Find all specialized skills that need updating"""
    plugins_root = Path(__file__).parent.parent
    skills = []

    patterns = [
        "ux-design/skills/*/SKILL.md",
        "ux-ui-design/skills/*/SKILL.md",
        "web-platform-design/skills/*/SKILL.md",
        "mobile-application-design/skills/*/SKILL.md",
        "ddd-domain-design/skills/*/SKILL.md",
        "microservice-api-design/skills/*/SKILL.md",
        "data-modeling-database-design/skills/*/SKILL.md",
        "qa-design/skills/*/SKILL.md",
    ]

    for pattern in patterns:
        for skill_file in plugins_root.rglob(pattern):
            skills.append(skill_file)

    return sorted(skills)


def add_protocol_to_skill(skill_path, protocol_type):
    """Add CA-04.2 or CA-04.3 protocol to skill"""
    try:
        content = skill_path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return False, "encoding error"

    # Check if protocol already exists
    if protocol_type == "ca-04-2":
        if "CA-04.2" in content:
            return True, "already exists"
        protocol_text = CA_04_2_TEXT
        marker = "CA-04.2"
    else:  # ca-04-3
        if "CA-04.3" in content:
            return True, "already exists"
        protocol_text = CA_04_3_TEXT
        marker = "CA-04.3"

    # Simply append to end of file
    new_content = content + f"\n\n## {marker}\n\n{protocol_text}"

    try:
        skill_path.write_text(new_content, encoding='utf-8')
        return True, "added"
    except Exception as e:
        return False, str(e)


def migrate_skills(dry_run=False):
    """Migrate all skills to include CA-04.2 and CA-04.3"""
    skills = find_skills_to_update()

    results = {
        "total": len(skills),
        "ca_04_2": {"added": 0, "exists": 0, "error": 0},
        "ca_04_3": {"added": 0, "exists": 0, "error": 0},
        "files": []
    }

    for skill_path in skills:
        file_info = {
            "path": str(skill_path.relative_to(skill_path.parent.parent.parent.parent)),
            "ca_04_2": None,
            "ca_04_3": None
        }

        # Add CA-04.2
        if not dry_run:
            success, status = add_protocol_to_skill(skill_path, "ca-04-2")
        else:
            success, status = True, "dry-run"

        file_info["ca_04_2"] = status
        if status == "added":
            results["ca_04_2"]["added"] += 1
        elif status == "already exists":
            results["ca_04_2"]["exists"] += 1
        else:
            results["ca_04_2"]["error"] += 1

        # Add CA-04.3
        if not dry_run:
            success, status = add_protocol_to_skill(skill_path, "ca-04-3")
        else:
            success, status = True, "dry-run"

        file_info["ca_04_3"] = status
        if status == "added":
            results["ca_04_3"]["added"] += 1
        elif status == "already exists":
            results["ca_04_3"]["exists"] += 1
        else:
            results["ca_04_3"]["error"] += 1

        results["files"].append(file_info)

    return results


def main():
    """Main entry point"""
    dry_run = "--dry-run" in sys.argv

    print(f"Oleada 3 Migration: {'DRY-RUN' if dry_run else 'EXECUTING'}")
    print("=" * 60)

    results = migrate_skills(dry_run=dry_run)

    print(f"\nTotal skills to update: {results['total']}")
    print(f"\nCA-04.2 (No Empty Sections):")
    print(f"  - Added: {results['ca_04_2']['added']}")
    print(f"  - Already exists: {results['ca_04_2']['exists']}")
    print(f"  - Errors: {results['ca_04_2']['error']}")

    print(f"\nCA-04.3 (Epistemic Protocol):")
    print(f"  - Added: {results['ca_04_3']['added']}")
    print(f"  - Already exists: {results['ca_04_3']['exists']}")
    print(f"  - Errors: {results['ca_04_3']['error']}")

    total_added = results['ca_04_2']['added'] + results['ca_04_3']['added']
    print(f"\nTotal protocols added: {total_added}")

    return 0 if results['ca_04_2']['error'] == 0 and results['ca_04_3']['error'] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
