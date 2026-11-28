#!/usr/bin/env python3
"""Control operativo del plugin ux-design; no publica ni autentica aprobaciones."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
PATHMAP = json.loads((PLUGIN / "assets" / "pathmap.json").read_text(encoding="utf-8-sig"))
RUN_ROOT = PATHMAP["operational_artifacts"]["orchestrator_root"]
TASKS = [
    {"id": f"T-{i:02d}", "skill": skill, "gate": f"G{i}", "depends_on": [f"G{i-1}"] if i else []}
    for i, skill in enumerate([
        "ux-ui-orchestrator", "ux-requirements-analyzer", "user-flow-designer", "ui-spec-writer",
        "stitch-ui-generator|claude-design-orchestrator", "accessibility-reviewer",
        "figma-design-validator", "ux-development-handoff",
    ])
]
GATES = [f"G{i}" for i in range(8)]

# BEGIN okf-promote
# Bloque común (fuente: plugins/scripts/okf_promote_block.py; se copia con plugins/scripts/sync_promote.py; no editar a mano).
# Regla STD-OKF-001: un artefacto pasa a `status: stable` solo al aprobar el gate que lo cubre; vuelve a `draft` si el
# gate se reabre o si el archivo se edita después de la aprobación. Solo biblioteca estándar.
import hashlib as _okf_hl, re as _okf_re, pathlib as _okf_pl, datetime as _okf_dt
_OKF_FM = _okf_re.compile(rb'\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', _okf_re.S)
_OKF_STATUS_LINE = _okf_re.compile(r'^(status:[ \t]*)(["\']?)[A-Za-z_-]*\2([ \t]*(?:#.*?)?)(\r?)$')


def okf_meta(path):
    """(type, status) del frontmatter. (None, None) si no hay frontmatter; status '' si falta la clave."""
    try: b = _okf_pl.Path(path).read_bytes()
    except OSError: return None, None
    m = _OKF_FM.match(b)
    if not m: return None, None
    fm = m.group(1).decode('utf-8', 'replace')
    t = _okf_re.search(r'^type:[ \t]*["\']?([^\s"\'#]+)', fm, _okf_re.M)
    s = _okf_re.search(r'^status:[ \t]*["\']?([A-Za-z_-]+)', fm, _okf_re.M)
    return (t.group(1) if t else None), (s.group(1) if s else '')


def okf_set_status(path, value):
    """Cambia solo la clave `status` del frontmatter (la crea si falta). Devuelve False si no hay frontmatter."""
    p = _okf_pl.Path(path); b = p.read_bytes(); m = _OKF_FM.match(b)
    if not m: return False
    lines = m.group(1).decode('utf-8').split('\n'); done = False
    for i, l in enumerate(lines):
        mm = _OKF_STATUS_LINE.match(l)
        if mm:
            lines[i] = mm.group(1) + value + mm.group(3) + mm.group(4); done = True; break
    if not done:
        cr = '\r' if lines and lines[0].endswith('\r') else ''
        lines.append('status: ' + value + cr)
    p.write_bytes(b[:m.start(1)] + '\n'.join(lines).encode('utf-8') + b[m.end(1):])
    return True


def okf_sha(path): return _okf_hl.sha256(_okf_pl.Path(path).read_bytes()).hexdigest()


def okf_since(isos):
    """Época mínima (con 2 s de tolerancia del sistema de archivos) de una lista de instantes ISO 8601; None si no hay."""
    ts = [_okf_dt.datetime.fromisoformat(x).timestamp() for x in isos if x]
    return (min(ts) - 2) if ts else None


def okf_collect(targets, since=None, statuses=('', 'draft')):
    """Archivos candidatos. targets: [(ruta de archivo o carpeta, tipo OKF esperado)].
    Solo `.md` con frontmatter, `type` igual al esperado, `status` en `statuses` (None = cualquiera) y modificados desde `since`."""
    out, seen = [], set()
    for loc, typ in targets:
        loc = _okf_pl.Path(loc)
        files = [loc] if loc.is_file() else (sorted(loc.rglob('*.md')) if loc.is_dir() else [])
        for f in files:
            t, s = okf_meta(f)
            if t is None or (typ and t.casefold() != str(typ).casefold()) or (statuses is not None and s not in statuses): continue
            if since is not None and f.stat().st_mtime < since: continue
            if f not in seen: seen.add(f); out.append(f)
    return out


def _okf_rel(ws, f):
    f = _okf_pl.Path(f).resolve(); ws = _okf_pl.Path(ws).resolve()
    return f.relative_to(ws).as_posix() if f.is_relative_to(ws) else f.as_posix()


_OKF_COND_LINE = _okf_re.compile(r'^(x-condition:[ \t]*)(?!null[ \t]*(?:#.*)?\r?$)[^#\r\n]*?([ \t]*(?:#.*?)?)(\r?)$')


def okf_null_condition(path):
    """Al pasar a `stable`, `x-condition` (estado operativo, solo válido en draft) queda en null si existía."""
    p = _okf_pl.Path(path); b = p.read_bytes(); m = _OKF_FM.match(b)
    if not m: return False
    lines = m.group(1).decode('utf-8').split('\n'); chg = False
    for i, l in enumerate(lines):
        mm = _OKF_COND_LINE.match(l)
        if mm: lines[i] = 'x-condition: null' + (mm.group(2) if mm.group(2).strip() else '') + mm.group(3); chg = True; break
    if chg: p.write_bytes(b[:m.start(1)] + '\n'.join(lines).encode('utf-8') + b[m.end(1):])
    return chg


def okf_promote(ws, files):
    """Pone `status: stable`, deja `x-condition` en null y devuelve los registros [{path, sha256}] del contenido aprobado."""
    recs = []
    for f in files:
        if okf_set_status(f, 'stable'): okf_null_condition(f); recs.append({'path': _okf_rel(ws, f), 'sha256': okf_sha(f)})
    return recs


def _okf_abs(ws, r): p = _okf_pl.Path(r['path']); return p if p.is_absolute() else _okf_pl.Path(ws) / p


def okf_demote(ws, recs):
    """Vuelve a `draft` los archivos registrados que sigan en `stable`. Devuelve las rutas cambiadas."""
    ch = []
    for r in recs or []:
        f = _okf_abs(ws, r)
        if f.is_file() and okf_meta(f)[1] == 'stable' and okf_set_status(f, 'draft'): ch.append(r['path'])
    return ch


def okf_demote_overlap(ws, produced, items):
    """Al reabrir un gate: lo que sus tareas producen y otro gate (`items`, con clave `artifacts`) ya tenía registrado
    vuelve a draft y se retira de ese registro. Devuelve las rutas degradadas."""
    ps = {_okf_pl.Path(x).resolve() for x in produced}; ch = []
    for it in items:
        keep = []
        for r in it.get('artifacts') or []:
            if _okf_abs(ws, r).resolve() in ps: ch += okf_demote(ws, [r])
            else: keep.append(r)
        it['artifacts'] = keep
    return ch


def okf_drift(ws, recs):
    """Rutas registradas cuyo contenido cambió (o ya no existe) desde la aprobación."""
    return [r['path'] for r in recs or [] if not _okf_abs(ws, r).is_file() or okf_sha(_okf_abs(ws, r)) != r['sha256']]
# END okf-promote

def safe_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", value)) and value not in {".", ".."}

def run_dir(root: Path, run_id: str) -> Path:
    if not safe_id(run_id):
        raise ValueError("run-id inválido; use letras, números, punto, guion o guion bajo (1–100 caracteres).")
    return root / RUN_ROOT / run_id

def save(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

def cmd_init(root: Path, run_id: str, initiative: str, mode: str, scenario: str, baseline: str | None) -> int:
    rd = run_dir(root, run_id)
    if mode not in {"greenfield", "brownfield", "evolution"}:
        raise ValueError("mode debe ser greenfield, brownfield o evolution")
    if scenario not in list("ABCDEFG"):
        raise ValueError("scenario UX debe ser una ruta A–G")
    if mode in {"brownfield", "evolution"} and not (baseline and baseline.strip()):
        raise ValueError("brownfield y evolution requieren --baseline verificable")
    if mode == "greenfield" and baseline:
        raise ValueError("greenfield no acepta baseline como línea base existente")
    if rd.exists():
        print(f"El run {run_id} ya existe; no se sobrescribió.")
        return 1
    rd.mkdir(parents=True)
    (rd / "task-results").mkdir()
    (rd / "evidence").mkdir()
    for task in TASKS:
        (rd / "task-results" / task["id"]).mkdir()
        (rd / "evidence" / task["gate"]).mkdir()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save(rd / "run-manifest.json", {"schema_version": "1.0.0", "plugin": "ux-design", "run_id": run_id,
        "initiative": initiative, "lifecycle_mode": mode, "ux_scenario": scenario, "baseline_ref": baseline,
        "pathmap_version": PATHMAP["pathmap_version"], "status": "IN_PROGRESS", "created_at": now})
    save(rd / "execution-plan.json", {"schema_version": "1.0.0", "run_id": run_id, "tasks": TASKS})
    save(rd / "plan-status.json", {"schema_version": "1.0.0", "run_id": run_id,
        "tasks": {t["id"]: {"status": "PENDING", "gate": t["gate"]} for t in TASKS}})
    save(rd / "gate-register.json", {"schema_version": "1.0.0", "run_id": run_id,
        "gates": {g: {"status": "PENDING_PROPOSAL", "approved": False, "proposal": None, "approval": None} for g in GATES}})
    print(f"Run {run_id} creado en {rd}")
    return 0

def load_register(root: Path, run_id: str):
    path = run_dir(root, run_id) / "gate-register.json"
    if not path.is_file():
        print(f"No existe el run {run_id}.")
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    _sweep(root, path, data)
    return path, data

# Tipos OKF que produce la skill que cierra cada gate (según los SKILL.md de ux-design). G4 (generación en Stitch/Claude Design) no produce documentos OKF.
GATE_TYPES = {"G1": ["UXR"], "G2": ["FLW"], "G3": ["SCR", "CMP", "TKN"], "G5": ["CFR"], "G6": ["CFR"], "G7": ["HOF", "CTLG", "CFR"]}

def _dirs(t):
    d = PATHMAP["document_types"].get(t)
    if d: return [d]
    return [v["path"] for v in PATHMAP["catalog_role_routes"].values() if v.get("type") == t]

def _gate_files(root, data, gate):
    """Archivos OKF del gate. Un tipo que un gate posterior vuelve a producir (p. ej. CFR en G5, G6 y G7) lo promueve el último;
    el filtro de fecha parte de la aprobación del gate anterior al primer gate que produce el tipo."""
    i = GATES.index(gate); types = set(GATE_TYPES.get(gate, [])) - {t for g in GATES[i + 1:] for t in GATE_TYPES.get(g, [])}
    first = min((GATES.index(g) for g in GATES[:i + 1] if set(GATE_TYPES.get(g, [])) & types), default=None)
    since = None
    if first:
        ap = data["gates"][GATES[first - 1]].get("approval") or {}
        since = okf_since([ap.get("recorded_at")])
    return okf_collect([(root / d, t) for t in sorted(types) for d in _dirs(t)], since)

def _produced(root, gate):
    return okf_collect([(root / d, t) for t in GATE_TYPES.get(gate, []) for d in _dirs(t)], None, None)

def _reopen(root, data, gate, actor, reason):
    """Anula la aprobación del gate: sus artefactos vuelven a draft y los gates posteriores aprobados quedan en riesgo."""
    rec = data["gates"][gate]; prev = {k: rec.get(k) for k in ("proposal", "approval")}
    later = [data["gates"][g] for g in GATES[GATES.index(gate) + 1:] if data["gates"][g]["approved"]]
    demoted = okf_demote(root, rec.get("artifacts")) + okf_demote_overlap(root, _produced(root, gate), later)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data["gates"][gate] = {"status": "PENDING_PROPOSAL", "approved": False, "proposal": None, "approval": None, "artifacts": [],
                           "reopened": {"by": actor, "at": now, "reason": reason, "demoted": demoted, "previous": prev}}
    for x in later: x["at_risk"] = {"since": now, "because": gate, "reason": reason}
    return demoted

def _sweep(root, path, data):
    """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
    chg = False
    for g in GATES:
        rec = data["gates"][g]
        if rec["approved"] and rec.get("artifacts"):
            d = okf_drift(root, rec["artifacts"])
            if d:
                _reopen(root, data, g, "process:okf-drift", "edición posterior a la aprobación: " + ", ".join(d)); chg = True
                print(f"AVISO: {g} reabierto por edición posterior a la aprobación: " + ", ".join(d), file=sys.stderr)
    if chg: save(path, data)

def cmd_reopen(root: Path, run_id: str, gate: str, actor: str, reason: str) -> int:
    loaded = load_register(root, run_id)
    if loaded is None: return 1
    path, data = loaded
    if gate not in data["gates"] or not data["gates"][gate]["approved"]:
        print("Solo se reabre un gate aprobado."); return 1
    if not actor.startswith("human:") or len(actor) <= len("human:") or not reason.strip():
        print("Requiere --actor human:<id> y un motivo."); return 1
    n = len(_reopen(root, data, gate, actor, reason)); save(path, data)
    print(f"{gate} reabierto (requiere nueva propuesta); artefactos devueltos a draft: {n}"); return 0

def cmd_accept_risk(root: Path, run_id: str, gate: str, actor: str, reason: str) -> int:
    loaded = load_register(root, run_id)
    if loaded is None: return 1
    path, data = loaded
    rec = data["gates"].get(gate, {})
    if not rec.get("at_risk"): print("El gate no está en riesgo."); return 1
    if not actor.startswith("human:") or len(actor) <= len("human:") or not reason.strip():
        print("Requiere --actor human:<id> y un motivo."); return 1
    rec["risk_accepted"] = {"by": actor, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reason": reason, "because": rec["at_risk"]["because"]}
    rec.pop("at_risk"); save(path, data); print(f"{gate}: riesgo aceptado"); return 0

def cmd_status(root: Path, run_id: str) -> int:
    loaded = load_register(root, run_id)
    if loaded is None:
        return 1
    for gate, record in loaded[1]["gates"].items():
        result = record["proposal"]["result"] if record["proposal"] else "NO_PROPOSAL"
        risk = f" at_risk={record['at_risk']['because']}" if record.get("at_risk") else ""
        print(f"{gate}: {record['status']} (proposal={result}){risk}")
    return 0

def cmd_propose(root: Path, run_id: str, gate: str, result: str, checks: list[str], evidence: list[str]) -> int:
    loaded = load_register(root, run_id)
    if loaded is None:
        return 1
    path, data = loaded
    if gate not in data["gates"]:
        print(f"Gate desconocido: {gate}")
        return 1
    if result not in {"READY", "CONDITIONAL", "NOT_READY", "BLOCKED"}:
        print("Resultado inválido.")
        return 1
    evidence = [e.strip() for e in evidence if e.strip()]
    if result == "READY" and (not checks or not evidence):
        print("READY requiere al menos un check y una referencia de evidencia.")
        return 1
    proposal = {"result": result, "checks": checks, "evidence_refs": evidence,
                "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    data["gates"][gate].update({"status": "PENDING_APPROVAL", "approved": False, "proposal": proposal, "approval": None})
    save(path.parent / "evidence" / gate / "gate-proposal.json", proposal)
    save(path, data)
    print(f"Propuesta {result} registrada para {gate}; requiere decisión humana.")
    return 0

def cmd_approve(root: Path, run_id: str, gate: str, actor: str, evidence: str) -> int:
    loaded = load_register(root, run_id)
    if loaded is None:
        return 1
    path, data = loaded
    if gate not in data["gates"]:
        print(f"Gate desconocido: {gate}")
        return 1
    if not actor.startswith("human:") or len(actor) <= len("human:") or not evidence.strip():
        print("Requiere --actor human:<id> y una referencia de evidencia no vacía.")
        return 1
    proposal = data["gates"][gate]["proposal"]
    if not proposal or proposal["result"] != "READY" or not proposal["evidence_refs"]:
        print("No se aprueba sin propuesta READY y evidencia.")
        return 1
    index = GATES.index(gate)
    if index and not data["gates"][GATES[index - 1]]["approved"]:
        print(f"No se aprueba: {GATES[index - 1]} sigue pendiente.")
        return 1
    record = data["gates"][gate]
    record["status"] = "APPROVED"
    record["approved"] = True
    record.pop("at_risk", None)
    record["approval"] = {"actor_declaration": actor, "actor_authenticated_by_script": False,
                          "decision_evidence_ref": evidence,
                          "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    record["artifacts"] = okf_promote(root, _gate_files(root, data, gate))
    save(path, data)
    print(f"{gate} registrado como aprobado por declaración; el script no autentica identidad. Artefactos stable: {len(record['artifacts'])}")
    return 0

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Control de runs ux-design")
    sub = parser.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init")
    init.add_argument("run_id"); init.add_argument("--root", default=".")
    init.add_argument("--initiative", required=True)
    init.add_argument("--mode", required=True, choices=["greenfield", "brownfield", "evolution"])
    init.add_argument("--scenario", required=True, choices=list("ABCDEFG")); init.add_argument("--baseline")
    status = sub.add_parser("status"); status.add_argument("run_id"); status.add_argument("--root", default=".")
    propose = sub.add_parser("propose-gate")
    propose.add_argument("run_id"); propose.add_argument("--gate", required=True); propose.add_argument("--result", required=True)
    propose.add_argument("--check", action="append", default=[]); propose.add_argument("--evidence", action="append", default=[]); propose.add_argument("--root", default=".")
    approve = sub.add_parser("approve-gate")
    approve.add_argument("run_id"); approve.add_argument("--gate", required=True); approve.add_argument("--actor", required=True)
    approve.add_argument("--evidence", required=True); approve.add_argument("--root", default=".")
    for nm in ("reopen-gate", "accept-risk"):
        x = sub.add_parser(nm); x.add_argument("run_id"); x.add_argument("--gate", required=True); x.add_argument("--actor", required=True)
        x.add_argument("--reason", required=True); x.add_argument("--root", default=".")
    args = parser.parse_args(argv[1:])
    try:
        root = Path(args.root).resolve()
        if args.cmd == "init":
            return cmd_init(root, args.run_id, args.initiative, args.mode, args.scenario, args.baseline)
        if args.cmd == "status":
            return cmd_status(root, args.run_id)
        if args.cmd == "propose-gate":
            return cmd_propose(root, args.run_id, args.gate, args.result, args.check, args.evidence)
        if args.cmd == "reopen-gate":
            return cmd_reopen(root, args.run_id, args.gate, args.actor, args.reason)
        if args.cmd == "accept-risk":
            return cmd_accept_risk(root, args.run_id, args.gate, args.actor, args.reason)
        return cmd_approve(root, args.run_id, args.gate, args.actor, args.evidence)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}")
        return 1

if __name__ == "__main__":
    sys.exit(main(sys.argv))
