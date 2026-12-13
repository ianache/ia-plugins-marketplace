"""Validate changed OKF documents; report technical Markdown separately."""
import subprocess
import sys
from pathlib import Path
import yaml
from iap_kbm_core.validate_okf import validate_okf_file


def main():
    paths = subprocess.check_output(["git", "diff", "--name-only", "--diff-filter=ACMR", "-z", sys.argv[1]]).decode().split("\0")
    failures = 0
    checked = 0
    for name in paths:
        path = Path(name)
        if path.suffix.lower() != ".md":
            continue
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            if not lines or lines[0].strip() != "---":
                print(f"SKIP non-OKF Markdown: {name}")
                continue
            end = lines.index("---", 1)
            meta = yaml.safe_load("\n".join(lines[1:end]))
            if not isinstance(meta, dict):
                raise ValueError("frontmatter must be a mapping")
            if not ({"type", "id", "status", "classification"} & meta.keys()):
                print(f"SKIP technical frontmatter: {name}")
                continue
            checked += 1
            errors = validate_okf_file(str(path), strict_kb=True, publication=True)
            if not meta.get("type") or not meta.get("id") or meta.get("status") not in ("draft", "stable", "deprecated"):
                errors.append("missing or invalid OKF identity/status")
            if meta.get("status") == "stable" and not isinstance(meta.get("verified"), list):
                errors.append("stable verified must be a list")
            if meta.get("status") == "stable" and not meta.get("verified"):
                errors.append("stable verified must not be empty")
            for error in errors:
                print(f"FAIL {name}: {error}")
            failures += bool(errors)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"FAIL {name}: {exc}")
            failures += 1
    print(f"OKF documents checked: {checked}; failures: {failures}")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
