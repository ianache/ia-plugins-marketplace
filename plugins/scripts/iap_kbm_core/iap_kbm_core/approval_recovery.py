"""Recoverable gate approval under the workspace lock."""
import json
from pathlib import Path
from .recovery import atomic_bytes


def prepare(run, gate, actor, evidence, files):
    from . import run_core as core
    paths = []
    for file in files:
        path = Path(file).resolve()
        paths.append({"path": path.relative_to(run.ws).as_posix(),
                      "sha256": core.okf_digest(path)})
    intent = {"gate": gate, "decision": {"actor": actor, "evidence": evidence,
              "at": core.now(), "actor_authenticated_by_script": False},
              "artifacts": paths}
    journal = run.dir / ".approval-intent.json"
    if journal.exists():
        raise RuntimeError("Pending approval recovery")
    atomic_bytes(journal, json.dumps(intent).encode("utf-8"))


def finish(run):
    from . import run_core as core
    journal = run.dir / ".approval-intent.json"
    if not journal.exists():
        return
    intent = json.loads(journal.read_text(encoding="utf-8"))
    gate = intent["gate"]
    run.gate(gate)
    files = []
    for item in intent["artifacts"]:
        path = (run.ws / item["path"]).resolve(strict=True)
        if not path.is_relative_to(run.ws) or core.okf_digest(path) != item["sha256"]:
            raise ValueError("Approval recovery artifact changed: " + str(path))
        files.append(path)
    # The durable intent records the decision before promotion; replay is idempotent.
    decision = intent["decision"]
    core._save(run.dir / "gates" / gate / "decision.yaml", decision)
    recs = core.okf_promote(run.ws, files)
    if len(recs) != len(files):
        raise RuntimeError("Incomplete OKF promotion")
    run.gates[gate].update(status="APPROVED", decision=decision, artifacts=recs, at_risk=None)
    run.save()
    run.event(gate=gate, approved_by=decision["actor"], approval_at=decision["at"])
    journal.unlink()
