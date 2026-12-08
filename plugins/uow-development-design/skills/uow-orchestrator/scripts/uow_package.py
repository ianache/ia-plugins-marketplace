#!/usr/bin/env python3
"""Genera y verifica uow-package.yaml, el manifiesto cuyo digest aprueba el humano en UOW_READY_GATE. Stdlib + PyYAML.

  python uow_package.py build  --root ./management/uows --uow UOW-001
  python uow_package.py verify --root ./management/uows --uow UOW-001

El manifiesto lista UOW, UCB, UCM, UAP y UWR con su sha256 y un digest del conjunto. Cualquier cambio posterior
a un documento invalida el digest y, con él, la aprobación humana.
"""
import argparse, json, sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_uow_package import Pack, package_digest  # noqa: E402

import hashlib

# v2: bloque `execution`, derivado de UCM y UAP, para que la consola lea un solo manifiesto.
MANIFEST_VERSION = 2
# Plugins que el perfil de ejecución requiere instalados en el equipo del developer.
PROFILE_PLUGINS = {
    "neutral": [],
    "claude-code-superpowers": ["superpowers"],
}


def _execution(p, uow, docs):
    """Bloque de ejecución: lo que un agente o una consola necesitan para trabajar la UOW sin reinterpretar los documentos."""
    ucm_entry, uap_entry = p.companion("UCM"), p.companion("UAP")
    if not ucm_entry or not uap_entry:
        raise ValueError("falta UCM o UAP para derivar el bloque execution")
    ucm, uap = ucm_entry[-1][0], uap_entry[-1][0]
    repo = ucm.get("repository") or {}
    for campo in ("project", "target_branch", "source_commit"):
        if not repo.get(campo):
            raise ValueError(f"UCM sin repository.{campo}")
    profile = uap.get("profile") or "neutral"
    if profile not in PROFILE_PLUGINS:
        raise ValueError(f"perfil de ejecución desconocido: {profile}")
    uap_id = uap.get("id")
    uap_doc = next((d for d in docs if d["id"] == uap_id), None)
    return {
        "uow_id": uow,
        "entrypoint": {"id": uap_id, "path": uap_doc["path"] if uap_doc else None},
        "profile": profile,
        "plugins_required": list(PROFILE_PLUGINS[profile]),
        "repository": {
            "project": repo["project"],
            "source_ref": repo.get("source_ref"),
            "source_commit": repo["source_commit"],
            "target_branch": repo["target_branch"],
        },
        "allowed_paths": list(ucm.get("allowed_paths") or []),
        "forbidden_paths": list(ucm.get("forbidden_paths") or []),
        "stop_conditions": list(uap.get("stop_conditions") or []),
        "deviation_protocol": dict(uap.get("deviation_protocol") or {}),
        "definition_of_done": list(uap.get("definition_of_done") or []),
    }


def build(root, uow):
    p = Pack(root, uow)
    root = Path(root)
    docs = []
    u = p.of("UOW").get(uow)
    if not u:
        raise ValueError(f"no existe la UOW {uow}")
    members = [("UOW", u)] + [(t, c) for t in ("UCB", "UCM", "UAP", "UWR") for c in p.companion(t)[-1:]]
    missing = [t for t in ("UCB", "UCM", "UAP", "UWR") if not p.companion(t)]
    if missing:
        raise ValueError(f"paquete incompleto, faltan: {', '.join(missing)}")
    folder = root / uow
    for t, (meta, raw, path) in members:
        docs.append({"id": meta["id"], "path": Path(path).relative_to(folder).as_posix() if folder in Path(path).parents else
                     "../" + Path(path).relative_to(root).as_posix(), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()})
    # el manifiesto vive en <root>/<uow>/; las rutas son relativas a esa carpeta
    folder.mkdir(parents=True, exist_ok=True)
    exe = _execution(p, uow, docs)
    man = {"manifest_version": MANIFEST_VERSION, "uow_id": uow, "documents": docs, "execution": exe,
           "digest": package_digest(folder, docs), "approval": None}
    (folder / "uow-package.yaml").write_text(yaml.safe_dump(man, sort_keys=False, allow_unicode=True), encoding="utf8")
    return man


def verify(root, uow):
    """Valida el digest y que el bloque execution coincida con lo que se deriva hoy de los documentos.

    Un manifiesto anterior a v2 falla cerrado: hay que regenerarlo con build.
    """
    f = Path(root) / uow / "uow-package.yaml"
    m = yaml.safe_load(f.read_text(encoding="utf8"))
    digest_ok = package_digest(f.parent, m["documents"]) == m["digest"]
    if m.get("manifest_version") != MANIFEST_VERSION:
        return {"uow_id": uow, "digest": m["digest"], "valid": False,
                "motivo": f"manifiesto anterior a v{MANIFEST_VERSION}: regenerar con build"}
    esperado = _execution(Pack(root, uow), uow, m["documents"])
    exe_ok = m.get("execution") == esperado
    return {"uow_id": uow, "digest": m["digest"], "digest_valido": digest_ok,
            "execution_valido": exe_ok, "valid": digest_ok and exe_ok}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["build", "verify"])
    ap.add_argument("--root", default="./management/uows")
    ap.add_argument("--uow", required=True)
    a = ap.parse_args(argv)
    try:
        out = build(a.root, a.uow) if a.cmd == "build" else verify(a.root, a.uow)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if a.cmd == "build" or out["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
