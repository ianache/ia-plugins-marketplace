"""Roll-forward journal for run metadata, under the workspace lock."""
from pathlib import Path
import json
import os
import tempfile
import time


def replace_with_retry(src, dst, attempts=20, delay=0.05):
    """os.replace que reintenta en Windows: un antivirus o indexador puede tener el temporal abierto un instante."""
    for attempt in range(attempts):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if os.name != "nt" or attempt == attempts - 1:
                raise
            time.sleep(delay)


def atomic_bytes(path, data):
    path = Path(path)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".journal-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        replace_with_retry(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


_ALLOWED = {"run.yaml", "ledger.yaml", "gates.yaml", "plan.yaml", "scope.yaml"}


def recover(directory):
    directory = Path(directory)
    journal = directory / ".state-journal.json"
    if not journal.exists():
        return
    entries = json.loads(journal.read_text(encoding="utf-8"))
    if not isinstance(entries, dict) or not set(entries) <= _ALLOWED:
        raise ValueError("Invalid state journal")
    if not all(isinstance(value, str) for value in entries.values()):
        raise ValueError("Invalid journal payload")
    for name, value in entries.items():
        atomic_bytes(directory / name, value.encode("utf-8"))
    journal.unlink()


def commit(directory, entries):
    directory = Path(directory)
    if not set(entries) <= _ALLOWED:
        raise ValueError("Invalid state file")
    recover(directory)
    atomic_bytes(directory / ".state-journal.json",
                 json.dumps(entries, ensure_ascii=False).encode("utf-8"))
    recover(directory)
