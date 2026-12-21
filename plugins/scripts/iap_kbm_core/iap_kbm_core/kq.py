"""Registro KQ v1 (STD-KQ-001): crear, validar, verificar el cierre y proyectar consultas de conocimiento.

Uso (CLI):
    python -m iap_kbm_core.kq new --kb <repo KB> --subject <ruta.md> [--subject ...] --question "..." \
        --actor process:qa-design/qa-test-design@0.5.0 --on-behalf-of human:maria --role qa \
        --team team:quality-engineering --task TC-001 --task-type TC [--run-dir <run>] [--out kq.yaml]
    python -m iap_kbm_core.kq check <kq.yaml>... [--registry plugins/owners-registry.yaml] [--kb <repo KB>]
    python -m iap_kbm_core.kq close-check <kq.yaml> --kb <repo KB> [--main main]
    python -m iap_kbm_core.kq to-question <kq.yaml> [--out-dir <dir>]
    python -m iap_kbm_core.kq issue <kq.yaml>

El módulo no llama a APIs de GitLab ni GitHub: `issue` imprime el cuerpo y las etiquetas del adaptador `issue`
(STD-KQ-001 §10) para que una persona o el agente lo cree con su herramienta.
"""
import argparse
import datetime as _dt
import json
import re
import secrets
import subprocess
import sys
from pathlib import Path

import yaml

from .run_core import git_provenance

KQ_VERSION = "1.0"
CLASS_ORDER = ["public", "internal", "confidential", "restricted"]
SCHEMA_PATH = Path(__file__).with_name("kq_schema.json")
ISSUE_BEGIN, ISSUE_END = "<!-- kq:begin -->", "<!-- kq:end -->"
_FM = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)


class KQError(Exception):
    pass


# ---------- utilidades ----------

def now_iso():
    return _dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


def new_id(today=None):
    today = today or _dt.date.today()
    return "KQ-%s-%s" % (today.strftime("%Y%m%d"), secrets.token_hex(3))


def _git(repo, *args):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise KQError(out.stderr.strip() or "git %s falló" % args[0])
    return out.stdout


def _is_ancestor(repo, sha, ref):
    out = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", sha, ref],
                         capture_output=True, text=True, timeout=30)
    return out.returncode == 0


def _main_ref(repo, main="main"):
    for ref in ("origin/%s" % main, main):
        if subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref],
                          capture_output=True, text=True).returncode == 0:
            return ref
    return None


def frontmatter(text):
    m = _FM.match(text)
    if not m:
        return {}
    data = yaml.safe_load(m.group(1)) or {}
    return data if isinstance(data, dict) else {}


def _dump(data):
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120)


def load(path):
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise KQError("%s no es un mapa YAML" % path)
    return data


# ---------- registro de responsables ----------

def load_registry(path):
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    teams = raw.get("teams") or {}
    canon, alias = {}, {}
    for tid, t in teams.items():
        canon[tid] = t or {}
        for a in (t or {}).get("aliases") or []:
            alias[a] = tid
    return {"canonical": canon, "aliases": alias}


def find_registry(start):
    """Busca plugins/owners-registry.yaml subiendo desde `start`."""
    p = Path(start).resolve()
    for d in [p, *p.parents]:
        for cand in (d / "plugins" / "owners-registry.yaml", d / "owners-registry.yaml"):
            if cand.is_file():
                return cand
    return None


def resolve_owner(raw_owner, registry, steward=None):
    """Devuelve (owner canónico o None, owner_resolution) según STD-KQ-001 §4."""
    if raw_owner in registry["canonical"]:
        return raw_owner, "canonical"
    if raw_owner in registry["aliases"]:
        return registry["aliases"][raw_owner], "alias"
    if steward:
        team = resolve_owner(steward, registry)[0]
        if team:
            return team, "steward"
    return None, "unresolved"


def kb_steward(kb):
    f = Path(kb) / "catalog" / "kq-routing.yaml"
    if f.is_file():
        return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("steward")
    return None


def most_restrictive(classes):
    known = [c for c in classes if c in CLASS_ORDER]
    return max(known, key=CLASS_ORDER.index) if known else "restricted"


# ---------- creación ----------

def read_subject(kb, path, ref="HEAD", primary=False, section=None, main="main", retrieved_via="checkout"):
    """Lee un documento OKF de la KB en `ref` y devuelve el sujeto tal como se leyó (§3.1)."""
    prov = git_provenance(kb)
    if not prov.get("available"):
        raise KQError("la KB no es un repositorio Git: %s" % prov.get("reason"))
    sha = _git(kb, "rev-parse", ref).strip()
    branch = prov.get("branch") if ref == "HEAD" else (ref if not re.fullmatch(r"[0-9a-f]{7,40}", ref) else None)
    rel = Path(path).as_posix()
    if prov.get("path_in_repo") not in (None, "."):
        rel = "%s/%s" % (prov["path_in_repo"], rel)
    text = _git(kb, "show", "%s:%s" % (sha, rel))
    fm = frontmatter(text)
    missing = [k for k in ("id", "type", "version", "status", "owner", "classification") if not fm.get(k)]
    if missing:
        raise KQError("%s sin frontmatter OKF completo (falta %s)" % (rel, ", ".join(missing)))
    mref = _main_ref(kb, main)
    subj = {
        "primary": bool(primary),
        "repository": prov.get("repository") or Path(kb).resolve().as_uri(),
        "branch": branch or "(detached)",
        "commit_sha": sha,
        "path": rel,
        "artifact_id": str(fm["id"]),
        "type": str(fm["type"]),
        "version": str(fm["version"]),
        "status": fm["status"],
        "x_condition": fm.get("x-condition"),
        "owner": str(fm["owner"]),
        "classification": fm["classification"],
        "retrieved_via": retrieved_via,
        "vigente": bool(fm["status"] == "stable" and mref and _is_ancestor(kb, sha, mref)),
    }
    if section:
        subj["section"] = section
    return subj


def build(*, kb, subjects, question, actor, role, team, task, task_type, on_behalf_of=None, plugin=None,
          skill=None, run_id=None, workspace=None, suspected_kind="ambiguity", title=None, priority="normal",
          blocking=True, due=None, blocked_items=None, ref="HEAD", section=None, registry=None, main="main",
          retrieved_via="checkout", today=None):
    """Crea un registro KQ en estado `open` con enrutamiento por owner y procedencia Git."""
    if not subjects:
        raise KQError("hace falta al menos un sujeto (--subject)")
    registry = registry or load_registry(find_registry(kb) or find_registry(Path(__file__)) or
                                         _missing("owners-registry.yaml"))
    subs = [read_subject(kb, p, ref=ref, primary=(i == 0), section=section if i == 0 else None, main=main,
                         retrieved_via=retrieved_via) for i, p in enumerate(subjects)]
    steward = kb_steward(kb)
    owner, how = resolve_owner(subs[0]["owner"], registry, steward)
    consulted = []
    for s in subs[1:]:
        o, _ = resolve_owner(s["owner"], registry)
        if o and o != owner and o not in consulted:
            consulted.append(o)
    notify = [t for t in dict.fromkeys([owner, *consulted, team]) if t]
    ts = now_iso()
    rec = {
        "kq_version": KQ_VERSION,
        "id": new_id(today),
        "title": (title or question.strip().splitlines()[0])[:160],
        "state": "open",
        "priority": priority,
        "blocking": bool(blocking),
        "due": due,
        "created_at": ts,
        "updated_at": ts,
        "asked_by": {k: v for k, v in {"actor": actor, "on_behalf_of": on_behalf_of, "role": role, "team": team,
                                       "plugin": plugin, "skill": skill, "run_id": run_id}.items() if v is not None},
        "subjects": subs,
        "origin_task": {"artifact_ref": task, "artifact_type": task_type},
        "question": {"text": question.strip(), "suspected_kind": suspected_kind},
        "routing": {"owner": owner, "owner_resolution": how, "assignee": None, "consulted": consulted,
                    "notify": notify},
        "visibility": {"classification": most_restrictive([s["classification"] for s in subs])},
        "history": [{"at": ts, "by": actor, "event": "created", "to": "open"}],
    }
    if workspace:
        rec["origin_task"]["git"] = git_provenance(workspace)
    if blocked_items:
        rec["origin_task"]["blocked_items"] = list(blocked_items)
    return rec


def _missing(what):
    raise KQError("no se encontró %s" % what)


# ---------- validación ----------

def _schema_errors(rec):
    try:
        import jsonschema
    except ImportError:  # pragma: no cover - dependencia declarada del core
        return ["KQ-V01: falta jsonschema para validar el esquema"]
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    return ["KQ-V01: %s: %s" % ("/".join(str(p) for p in e.absolute_path) or "(raíz)", e.message)
            for e in sorted(v.iter_errors(rec), key=lambda e: list(e.absolute_path))]


def check(rec, registry=None, kb=None, main="main"):
    """Devuelve la lista de errores (vacía si el registro cumple KQ-V01…V09)."""
    errs = _schema_errors(rec)
    if errs:
        return errs  # las reglas siguientes suponen la forma del esquema
    subs = rec["subjects"]
    if sum(1 for s in subs if s.get("primary")) != 1:
        errs.append("KQ-V02: debe haber exactamente un sujeto primary: true")
    owner = rec["routing"]["owner"]
    if registry and owner is not None and owner not in registry["canonical"]:
        errs.append("KQ-V03: routing.owner %s no es un id canónico del registro de responsables" % owner)
    if registry:
        for t in rec["routing"].get("consulted", []) + rec["routing"].get("notify", []):
            if t not in registry["canonical"]:
                errs.append("KQ-V03: equipo %s fuera del registro de responsables" % t)
    disp = (rec.get("disposition") or {}).get("kind")
    if disp == "contradiction" and rec["state"] in ("disposed", "closed"):
        said = {h.get("by") for h in rec["history"] if h["event"] == "consulted_position"}
        if rec["routing"].get("consulted") and not said:
            errs.append("KQ-V06: contradicción sin postura registrada (consulted_position) de los consultados")
    if rec["state"] == "closed" and disp in ("gap", "contradiction", "technical_decision") and kb:
        errs += close_check(rec, kb, main)
    expected = most_restrictive([s["classification"] for s in subs])
    if rec["visibility"]["classification"] != expected:
        errs.append("KQ-V08: visibility.classification debe ser %s" % expected)
    hist = rec["history"]
    if hist[0]["event"] != "created":
        errs.append("KQ-V09: el historial empieza con el evento created")
    times = [_dt.datetime.fromisoformat(str(h["at"]).replace("Z", "+00:00")) for h in hist]
    if any(b < a for a, b in zip(times, times[1:])):
        errs.append("KQ-V09: el historial no está en orden cronológico")
    if rec["state"] != "open" and not any(h.get("to") == rec["state"] for h in hist):
        errs.append("KQ-V09: ningún evento del historial lleva al estado actual %s" % rec["state"])
    return errs


# ---------- verificación de cierre (§7.3) ----------

def close_check(rec, kb, main="main"):
    disp = (rec.get("disposition") or {}).get("kind")
    res = (rec.get("closure") or {}).get("resolution") or {}
    if disp in ("clarification", "out_of_scope"):
        return []
    errs = []
    sha = res.get("merge_commit_sha")
    mref = _main_ref(kb, main)
    if not sha or not mref or not _is_ancestor(kb, sha, mref):
        return ["KQ-V07: merge_commit_sha %s no es alcanzable desde %s" % (sha, main)]
    want = {d["artifact_id"]: d for d in res.get("documents") or []}
    if not want:
        return ["KQ-V07: la resolución no declara documentos resultantes"]
    found = {}
    hint = {s["artifact_id"]: s["path"] for s in rec["subjects"]}
    hint.update({d["artifact_id"]: d["path"] for d in (rec.get("impact") or {}).get("documents", [])
                 if d.get("artifact_id")})
    paths = [hint[a] for a in want if a in hint]
    rest = [p for p in _git(kb, "ls-tree", "-r", "--name-only", sha).splitlines() if p.endswith(".md")]
    for p in paths + [p for p in rest if p not in paths]:
        if len(found) == len(want):
            break
        try:
            fm = frontmatter(_git(kb, "show", "%s:%s" % (sha, p)))
        except KQError:
            continue
        if str(fm.get("id")) in want and str(fm.get("id")) not in found:
            found[str(fm["id"])] = fm
    for aid, d in want.items():
        fm = found.get(aid)
        if fm is None:
            errs.append("KQ-V07: %s no existe en %s" % (aid, sha[:12]))
        elif str(fm.get("version")) != str(d["version"]) or fm.get("status") != "stable":
            errs.append("KQ-V07: %s está en %s/%s en %s, no en %s/stable"
                        % (aid, fm.get("version"), fm.get("status"), sha[:12], d["version"]))
    if disp == "contradiction":
        risky = (rec.get("impact") or {}).get("artifacts", [])
        if risky and not any(h["event"] == "impact_evaluated" for h in rec["history"]):
            errs.append("KQ-V07: artefactos at_risk sin evaluación registrada: %s" % ", ".join(risky))
    return errs


# ---------- proyecciones ----------

def to_question(rec):
    """Proyección a question.yaml y source_manifest.yaml de kb-question-resolver (STD-KQ-001 §9)."""
    prim = next(s for s in rec["subjects"] if s.get("primary"))
    question = {"schema_version": "1.0", "question_id": rec["id"], "asked_by": rec["asked_by"]["actor"],
                "question": rec["question"]["text"],
                "context": {"task_ref": rec["origin_task"]["artifact_ref"],
                            "related_paths": [s["path"] for s in rec["subjects"]], "deadline": rec.get("due")},
                "kq_ref": rec["id"]}
    manifest = {"source_id": prim.get("source_id") or prim["repository"], "repository": prim["repository"],
                "branch": prim["branch"], "commit_sha": prim["commit_sha"]}
    return question, manifest


def issue(rec):
    """Título, etiquetas y cuerpo del adaptador `issue` (STD-KQ-001 §10)."""
    labels = ["kq", "kq-state::%s" % rec["state"]]
    if rec.get("disposition"):
        labels.append("kq-disp::%s" % rec["disposition"]["kind"])
    if rec["routing"].get("owner"):
        labels.append("owner::%s" % rec["routing"]["owner"].split(":", 1)[1])
    if rec.get("blocking"):
        labels.append("kq-blocking")
    shown = json.loads(json.dumps(rec, default=str))
    if rec["visibility"]["classification"] in ("confidential", "restricted"):
        for e in shown.get("question", {}).get("evidence", []) + (shown.get("answer") or {}).get("evidence", []):
            e.pop("excerpt", None)
    prim = next(s for s in rec["subjects"] if s.get("primary"))
    body = "\n".join([
        "**%s** · %s · bloqueante: %s" % (rec["id"], rec["priority"], "sí" if rec["blocking"] else "no"),
        "",
        rec["question"]["text"],
        "",
        "Documento: `%s` %s en `%s@%s`" % (prim["artifact_id"], prim["version"], prim["branch"], prim["commit_sha"][:12]),
        "Responsable: `%s` (%s)" % (rec["routing"]["owner"], rec["routing"]["owner_resolution"]),
        "",
        ISSUE_BEGIN, "```yaml", _dump(shown).rstrip(), "```", ISSUE_END, ""])
    return {"title": "[%s] %s" % (rec["id"], rec["title"]), "labels": labels,
            "confidential": rec["visibility"]["classification"] != "public", "body": body}


def from_issue_body(text):
    m = re.search(re.escape(ISSUE_BEGIN) + r"\s*```yaml\n(.*?)\n```\s*" + re.escape(ISSUE_END), text, re.S)
    if not m:
        raise KQError("el cuerpo no contiene un bloque KQ entre %s y %s" % (ISSUE_BEGIN, ISSUE_END))
    return yaml.safe_load(m.group(1))


# ---------- CLI ----------

def _cli(argv=None):
    ap = argparse.ArgumentParser(prog="python -m iap_kbm_core.kq", description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new", help="crea un KQ abierto")
    n.add_argument("--kb", required=True, help="checkout Git de la KB consultada")
    n.add_argument("--subject", action="append", required=True, help="ruta del documento; el primero es el principal")
    n.add_argument("--ref", default="HEAD", help="rama o SHA leído (por defecto HEAD del checkout)")
    n.add_argument("--section")
    n.add_argument("--question", required=True)
    n.add_argument("--title")
    n.add_argument("--kind", dest="suspected_kind", default="ambiguity",
                   choices=["ambiguity", "missing", "inconsistency", "decision", "other"])
    n.add_argument("--actor", required=True)
    n.add_argument("--on-behalf-of")
    n.add_argument("--role", required=True)
    n.add_argument("--team", required=True)
    n.add_argument("--plugin"); n.add_argument("--skill"); n.add_argument("--run-id")
    n.add_argument("--task", required=True); n.add_argument("--task-type", required=True)
    n.add_argument("--workspace", help="workspace de trabajo para origin_task.git (por defecto el actual)",
                   default=".")
    n.add_argument("--blocked", action="append", default=[], help="id bloqueado (TC, AMB…)")
    n.add_argument("--priority", default="normal", choices=["low", "normal", "high", "critical"])
    n.add_argument("--non-blocking", action="store_true")
    n.add_argument("--registry"); n.add_argument("--main", default="main")
    n.add_argument("--via", default="checkout", choices=["checkout", "kb-mcp"])
    n.add_argument("--run-dir", help="run del emisor: guarda la copia en questions/<id>/kq.yaml")
    n.add_argument("--out", help="ruta del YAML; por defecto la salida estándar")
    c = sp.add_parser("check", help="valida KQ-V01…V09")
    c.add_argument("files", nargs="+"); c.add_argument("--registry"); c.add_argument("--kb")
    c.add_argument("--main", default="main")
    cc = sp.add_parser("close-check", help="verificación de cierre §7.3")
    cc.add_argument("file"); cc.add_argument("--kb", required=True); cc.add_argument("--main", default="main")
    q = sp.add_parser("to-question", help="proyección a question.yaml y source_manifest.yaml")
    q.add_argument("file"); q.add_argument("--out-dir")
    i = sp.add_parser("issue", help="título, etiquetas y cuerpo del adaptador issue (JSON)")
    i.add_argument("file")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "new":
            reg = load_registry(a.registry) if a.registry else None
            rec = build(kb=a.kb, subjects=a.subject, question=a.question, actor=a.actor, role=a.role, team=a.team,
                        task=a.task, task_type=a.task_type, on_behalf_of=a.on_behalf_of, plugin=a.plugin,
                        skill=a.skill, run_id=a.run_id, workspace=a.workspace, suspected_kind=a.suspected_kind,
                        title=a.title, priority=a.priority, blocking=not a.non_blocking, blocked_items=a.blocked,
                        ref=a.ref, section=a.section, registry=reg, main=a.main, retrieved_via=a.via)
            errs = check(rec, reg or load_registry(find_registry(a.kb) or find_registry(Path(__file__))))
            if errs:
                raise KQError("; ".join(errs))
            text = _dump(rec)
            targets = [Path(a.out)] if a.out else []
            if a.run_dir:
                targets.append(Path(a.run_dir) / "questions" / rec["id"] / "kq.yaml")
            for t in targets:
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_text(text, encoding="utf-8")
            print(text if not targets else "\n".join(str(t) for t in targets))
            return 0
        if a.cmd == "check":
            reg_path = a.registry or find_registry(".") or find_registry(Path(__file__))
            reg = load_registry(reg_path) if reg_path else None
            bad = 0
            for f in a.files:
                errs = check(load(f), reg, a.kb, a.main)
                print("%s: %s" % (f, "OK" if not errs else "FALLA"))
                for e in errs:
                    print("  - " + e)
                bad += bool(errs)
            return 1 if bad else 0
        if a.cmd == "close-check":
            errs = close_check(load(a.file), a.kb, a.main)
            print("OK" if not errs else "\n".join(errs))
            return 1 if errs else 0
        if a.cmd == "to-question":
            qy, man = to_question(load(a.file))
            if a.out_dir:
                d = Path(a.out_dir); d.mkdir(parents=True, exist_ok=True)
                (d / "question.yaml").write_text(_dump(qy), encoding="utf-8")
                (d / "source_manifest.yaml").write_text(_dump(man), encoding="utf-8")
                print(d / "question.yaml"); print(d / "source_manifest.yaml")
            else:
                print(_dump({"question.yaml": qy, "source_manifest.yaml": man}))
            return 0
        if a.cmd == "issue":
            print(json.dumps(issue(load(a.file)), ensure_ascii=False, indent=2))
            return 0
    except (KQError, OSError, yaml.YAMLError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(_cli())
