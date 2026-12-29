"""Recoverable gate approval under the workspace lock."""
import json
import uuid
import tempfile
from pathlib import Path
from .recovery import atomic_bytes


def prepare(run, gate, actor, evidence, files, waiver=None):
    from . import run_core as core
    paths = []
    for file in files:
        path = Path(file).resolve()
        relative = path.relative_to(Path(run.ws).resolve()).as_posix()
        # Predict the authorized metadata transition without touching the original.
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / path.name
            candidate.write_bytes(path.read_bytes())
            core.okf_set_status(candidate, "stable")
            core.okf_null_condition(candidate)
            promoted_digest = core.okf_digest(candidate)
        paths.append({"path": relative, "sha256": core.okf_digest(path),
                      "promoted_sha256": promoted_digest})
    intent = {"transaction_id": uuid.uuid4().hex, "gate": gate, "decision": {"actor": actor, "evidence": evidence,
              "at": core.now(), "actor_authenticated_by_script": False,
              "git": core.git_provenance(run.ws)},
              "artifacts": paths}
    if waiver:
        intent["waiver"] = waiver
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
        if not path.is_relative_to(Path(run.ws).resolve()) or core.okf_digest(path) not in (item["sha256"], item.get("promoted_sha256")):
            raise ValueError("Approval recovery artifact changed: " + str(path))
        files.append(path)
    waiver = intent.get("waiver")
    if waiver and core.okf_drift(Path(run.ws).resolve(), waiver["artifacts"]):
        raise ValueError("Approval recovery waived artifact changed")
    # The durable intent records the decision before promotion; replay is idempotent.
    decision = intent["decision"]
    core._save(run.dir / "gates" / gate / "decision.yaml", decision)
    recs = core.okf_promote(Path(run.ws).resolve(), files)
    if len(recs) != len(files):
        raise RuntimeError("Incomplete OKF promotion")
    run.gates[gate].update(status="APPROVED", decision=decision, artifacts=recs, at_risk=None)
    if waiver:
        run.gates[gate]["waiver"] = waiver
        waivers = run.ledger.setdefault("waivers", [])
        if not any(w.get("transaction_id") == intent["transaction_id"] for w in waivers):
            waivers.append(dict(waiver, gate=gate, transaction_id=intent["transaction_id"]))
    run.save()
    # Replace the audit log atomically so a crash cannot leave a partial event.
    event_path = run.dir / "events.jsonl"
    existing = event_path.read_bytes() if event_path.exists() else b""
    transaction_id = intent.get("transaction_id") or ("legacy:" + gate + ":" + decision["at"])
    events = [json.loads(line) for line in existing.splitlines() if line.strip()]
    if not any(event.get("transaction_id") == transaction_id for event in events):
        event = {"gate": gate, "approved_by": decision["actor"],
                 "approval_at": decision["at"], "at": core.now(),
                 "transaction_id": transaction_id}
        if waiver:
            event["waived_upstream"] = waiver["justification"]
        atomic_bytes(event_path, existing.rstrip(b"\n") + (b"\n" if existing else b"")
                     + json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n")
    journal.unlink()
