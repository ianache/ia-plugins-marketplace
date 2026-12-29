"""Pruebas del registro KQ v1 (STD-KQ-001)."""
import copy
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from iap_kbm_core import kq

REPO = Path(__file__).resolve().parents[4]
REGISTRY = kq.load_registry(REPO / "plugins" / "owners-registry.yaml")


def git(ws, *args):
    return subprocess.run(["git", "-C", str(ws), *args], check=True, capture_output=True, text=True).stdout.strip()


def doc(id_, type_, owner, status="stable", version="1.0.0", classification="internal"):
    return ("---\ntype: %s\nid: %s\ntitle: t\ndescription: d\nversion: \"%s\"\nstatus: %s\nowner: %s\n"
            "classification: %s\ntags: [t]\n---\n# %s\n" % (type_, id_, version, status, owner, classification, id_))


class KB:
    def __init__(self, d):
        self.ws = Path(d)
        git(self.ws, "init", "-q", "-b", "main")
        git(self.ws, "config", "user.email", "t@example.com")
        git(self.ws, "config", "user.name", "t")
        git(self.ws, "remote", "add", "origin", "https://user:tok@example.com/kb/kb-test.git")

    def write(self, rel, text, msg="c"):
        p = self.ws / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        git(self.ws, "add", ".")
        git(self.ws, "commit", "-q", "-m", msg)
        return git(self.ws, "rev-parse", "HEAD")


def new(kb, subjects, **kw):
    args = dict(kb=kb.ws, subjects=subjects, question="¿Cuál es el umbral de entrega oportuna?",
                actor="process:qa-design/qa-test-design@0.5.0", on_behalf_of="human:qa-maria", role="qa",
                team="team:quality-engineering", task="TC-001", task_type="TC", registry=REGISTRY)
    args.update(kw)
    return kq.build(**args)


class Create(unittest.TestCase):
    def test_routes_to_owner_of_primary_and_normalizes_alias(self):
        with TemporaryDirectory() as d:
            kb = KB(d)
            kb.write("data/PDM-1.md", doc("PDM-1", "PDM", "team:data", classification="confidential"))
            sha = kb.write("req/US-1.md", doc("US-1", "US", "team:requirements"))
            rec = new(kb, ["data/PDM-1.md", "req/US-1.md"], actor="process:web-development/x@1.0.0",
                      role="developer", team="team:engineering")
            self.assertEqual(kq.check(rec, REGISTRY), [])
            self.assertEqual((rec["routing"]["owner"], rec["routing"]["owner_resolution"]),
                             ("team:data-architecture", "alias"))
            self.assertEqual(rec["routing"]["consulted"], ["team:requirements"])
            self.assertEqual(rec["routing"]["notify"],
                             ["team:data-architecture", "team:requirements", "team:engineering"])
            self.assertEqual(rec["visibility"]["classification"], "confidential")
            prim = rec["subjects"][0]
            self.assertEqual((prim["commit_sha"], prim["branch"], prim["vigente"]), (sha, "main", True))
            self.assertEqual(prim["repository"], "https://example.com/kb/kb-test.git")  # sin credenciales

    def test_unknown_owner_uses_steward_or_stays_unresolved(self):
        with TemporaryDirectory() as d:
            kb = KB(d)
            kb.write("x/ADR-1.md", doc("ADR-1", "ADR", "team:desconocido"))
            rec = new(kb, ["x/ADR-1.md"])
            self.assertEqual((rec["routing"]["owner"], rec["routing"]["owner_resolution"]), (None, "unresolved"))
            self.assertEqual(kq.check(rec, REGISTRY), [])  # válido, pero no puede pasar de open
            rec["state"] = "in_response"
            self.assertTrue(kq.check(rec, REGISTRY))
            kb.write("catalog/kq-routing.yaml", "steward: team:architecture\n")
            rec = new(kb, ["x/ADR-1.md"])
            self.assertEqual((rec["routing"]["owner"], rec["routing"]["owner_resolution"]),
                             ("team:architecture", "steward"))

    def test_stable_on_unmerged_branch_is_not_vigente(self):
        with TemporaryDirectory() as d:
            kb = KB(d)
            kb.write("req/US-1.md", doc("US-1", "US", "team:requirements"))
            git(kb.ws, "checkout", "-q", "-b", "knowledge/KQ-20261221-aaaaaa-x")
            kb.write("req/US-1.md", doc("US-1", "US", "team:requirements", version="1.1.0"))
            rec = new(kb, ["req/US-1.md"])
            self.assertFalse(rec["subjects"][0]["vigente"])
            self.assertEqual(rec["subjects"][0]["branch"], "knowledge/KQ-20261221-aaaaaa-x")

    def test_cli_new_writes_run_copy(self):
        with TemporaryDirectory() as d, TemporaryDirectory() as run:
            kb = KB(d)
            kb.write("req/US-1.md", doc("US-1", "US", "team:requirements"))
            rc = kq._cli(["new", "--kb", d, "--subject", "req/US-1.md", "--question", "¿Qué plazo aplica al CA-02?",
                          "--actor", "process:qa-design/qa-test-design@0.5.0", "--on-behalf-of", "human:m",
                          "--role", "qa", "--team", "team:quality-engineering", "--task", "TC-1",
                          "--task-type", "TC", "--blocked", "AMB-001", "--workspace", d, "--run-dir", run,
                          "--registry", str(REPO / "plugins" / "owners-registry.yaml")])
            self.assertEqual(rc, 0)
            files = list(Path(run).glob("questions/KQ-*/kq.yaml"))
            self.assertEqual(len(files), 1)
            rec = yaml.safe_load(files[0].read_text(encoding="utf-8"))
            self.assertEqual(rec["origin_task"]["blocked_items"], ["AMB-001"])
            self.assertTrue(rec["origin_task"]["git"]["available"])


class Validate(unittest.TestCase):
    def setUp(self):
        self.ex = {p.name: kq.load(p) for p in (REPO / "plugins" / "kq" / "examples").glob("*.yaml")}

    def test_published_examples_pass_and_schema_copy_matches(self):
        for name, rec in self.ex.items():
            self.assertEqual(kq.check(rec, REGISTRY), [], name)
        self.assertEqual(json.loads((REPO / "plugins" / "kq" / "kq-v1.schema.json").read_text(encoding="utf-8")),
                         json.loads(kq.SCHEMA_PATH.read_text(encoding="utf-8")))

    def test_rule_violations(self):
        base = self.ex["KQ-20261221-b07e42.yaml"]
        cases = {
            "KQ-V02": lambda r: r["subjects"].append(dict(r["subjects"][0])),
            "KQ-V03": lambda r: r["routing"].update(owner="team:data"),
            "KQ-V08": lambda r: r["visibility"].update(classification="public"),
            "KQ-V09": lambda r: r["history"].insert(0, {"at": "2026-12-22T00:00:00-05:00", "by": "human:x",
                                                       "event": "answered"}),
            "KQ-V01": lambda r: r["asked_by"].pop("on_behalf_of"),
        }
        for rule, mut in cases.items():
            r = copy.deepcopy(base)
            mut(r)
            errs = kq.check(r, REGISTRY)
            self.assertTrue(any(e.startswith(rule) for e in errs), (rule, errs))

    def test_contradiction_needs_consulted_positions(self):
        r = copy.deepcopy(self.ex["KQ-20261221-3f9a1c.yaml"])
        r["disposition"]["kind"] = "contradiction"
        self.assertTrue(any(e.startswith("KQ-V06") for e in kq.check(r, REGISTRY)))
        r["history"].insert(3, {"at": "2026-12-21T15:00:00-05:00", "by": "human:af-ana",
                                "event": "consulted_position", "note": "team:requirements de acuerdo"})
        self.assertFalse(any(e.startswith("KQ-V06") for e in kq.check(r, REGISTRY)))


class Close(unittest.TestCase):
    def closed(self, kb, merge_sha, version):
        rec = new(kb, ["req/US-1.md"])
        ts = "2099-01-01T00:00:00+00:00"
        rec.update(state="closed",
                   answer={"text": "24 h", "answered_by": "human:af", "answered_at": ts},
                   disposition={"kind": "gap", "rationale": "no estaba", "decided_by": "human:af", "decided_at": ts},
                   closure={"resolution": {"kind": "okf_change", "branch": "knowledge/%s-plazo" % rec["id"],
                                           "change_request": "https://example.com/mr/1", "merge_commit_sha": merge_sha,
                                           "documents": [{"artifact_id": "US-1", "version": version,
                                                          "status": "stable"}]},
                            "closed_by": "human:af", "closed_at": ts})
        rec["history"].append({"at": ts, "by": "human:af", "event": "closed", "from": "disposed", "to": "closed"})
        return rec

    def test_close_requires_merge_on_main_and_declared_version(self):
        with TemporaryDirectory() as d:
            kb = KB(d)
            kb.write("req/US-1.md", doc("US-1", "US", "team:requirements"))
            git(kb.ws, "checkout", "-q", "-b", "knowledge/x")
            branch_sha = kb.write("req/US-1.md", doc("US-1", "US", "team:requirements", version="1.1.0"))
            git(kb.ws, "checkout", "-q", "main")
            rec = self.closed(kb, branch_sha, "1.1.0")
            self.assertTrue(any(e.startswith("KQ-V07") for e in kq.check(rec, REGISTRY, kb=kb.ws)))  # sin merge
            git(kb.ws, "merge", "-q", "--no-ff", "-m", "merge", "knowledge/x")
            merge = git(kb.ws, "rev-parse", "HEAD")
            self.assertEqual(kq.check(self.closed(kb, merge, "1.1.0"), REGISTRY, kb=kb.ws), [])
            self.assertTrue(kq.close_check(self.closed(kb, merge, "1.2.0"), kb.ws))


class Project(unittest.TestCase):
    def test_question_projection_and_issue_round_trip(self):
        rec = kq.load(REPO / "plugins" / "kq" / "examples" / "KQ-20261221-3f9a1c.yaml")
        q, man = kq.to_question(rec)
        self.assertEqual((q["question_id"], q["context"]["task_ref"]), (rec["id"], "src/orders/draft-order.ts"))
        self.assertEqual(man["commit_sha"], rec["subjects"][0]["commit_sha"])
        iss = kq.issue(rec)
        self.assertIn("owner::data-architecture", iss["labels"])
        self.assertIn("kq-disp::gap", iss["labels"])
        self.assertEqual(kq.from_issue_body(iss["body"])["id"], rec["id"])

    def test_confidential_issue_drops_excerpts(self):
        rec = kq.load(REPO / "plugins" / "kq" / "examples" / "KQ-20261221-3f9a1c.yaml")
        rec["visibility"]["classification"] = "confidential"
        rec["question"]["evidence"][0]["excerpt"] = "texto sensible"
        self.assertNotIn("texto sensible", kq.issue(rec)["body"])


if __name__ == "__main__":
    unittest.main()
