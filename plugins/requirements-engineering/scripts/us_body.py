#!/usr/bin/env python3
"""Verifica el cuerpo y las dependencias de las User Stories (`type: US`) de un workspace (KB).

    python scripts/us_body.py --workspace <raíz>

Sobre todas las US de `requirements/` del workspace:

- ERROR dependencias circulares. Una dependencia es un ID `RCP-NNN-US-NNN` citado en una línea que contiene
  «Depende de» dentro de la sección «Dependencias y trazabilidad».
- ERROR `related` que no contiene todas las dependencias, o dependencia que no existe en el workspace.
- ERROR enlace Markdown roto, absoluto, con esquema (http, mailto…) o que sale de la raíz del workspace.
- ERROR ID de un documento OKF del workspace citado en el cuerpo sin enlace a su archivo.
- AVISO ID con forma de documento (`BR-002`, `RQ-05`…) que no existe en el workspace.
- AVISO término ambiguo en un criterio de aceptación que no aparece en el bloque «**Definiciones:**».

Los enlaces se escriben relativos al archivo que los contiene y deben resolver dentro de la KB.
Solo se recorren los documentos de la raíz; `.iap_kbm/`, `_archived/` y las carpetas ocultas se omiten.
Requiere PyYAML. Código de salida 1 si hay errores.
"""
import argparse
import pathlib
import re
import sys

import yaml

FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
SECTION = re.compile(r"^##\s+(.+?)\s*$", re.M)
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
US_ID = re.compile(r"RCP-\d{3,}-US-\d{3,}")
DOC_TOKEN = re.compile(r"(?<![A-Za-z0-9-])[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d{2,}(?![A-Za-z0-9-])")
SKIP_DIRS = {".iap_kbm", "_archived", "node_modules", "__pycache__"}
# Términos que un criterio no puede usar sin definirlos antes en «**Definiciones:**» (lista ampliable).
AMBIGUOUS = (
    "completa", "completo", "parecida", "parecido", "adecuado", "adecuada", "coincide",
    "en tiempo", "rápido", "rápida", "pronto", "reciente", "suficiente", "válido", "válida",
)


def split_front(text):
    m = FRONT.match(text)
    if not m:
        return None, text
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None, text
    return (meta if isinstance(meta, dict) else None), text[m.end():]


def sections(body):
    """Título de sección de nivel 2 → texto hasta la siguiente sección de nivel 2."""
    found = list(SECTION.finditer(body))
    out = {}
    for i, m in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(body)
        out[m.group(1).strip()] = body[m.end():end]
    return out


def block(text, label):
    """Bloque «**label:**» hasta la primera línea en blanco (incluida la cabecera)."""
    out, on = [], False
    for line in text.splitlines():
        if not on:
            if line.strip().startswith(f"**{label}"):
                on = True
                out.append(line)
            continue
        if not line.strip():
            break
        out.append(line)
    return "\n".join(out)


def collect(root):
    """Índice ID → rutas de todo documento OKF del workspace, y las US con su frontmatter."""
    index, stories = {}, {}
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        meta, body = split_front(path.read_text(encoding="utf-8", errors="ignore"))
        if not meta or not isinstance(meta.get("id"), str):
            continue
        index.setdefault(meta["id"], []).append(path.resolve())
        if str(meta.get("type")) == "US":
            stories[meta["id"]] = {"path": path.resolve(), "meta": meta, "body": body}
    return index, stories


def find_cycle(graph):
    state = {}
    stack = []

    def visit(node):
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, ()):
            if state.get(nxt) == 1:
                return stack[stack.index(nxt):] + [nxt]
            if state.get(nxt) is None:
                cycle = visit(nxt)
                if cycle:
                    return cycle
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(graph):
        if state.get(node) is None:
            cycle = visit(node)
            if cycle:
                return cycle
    return None


def check(root):
    root = pathlib.Path(root).resolve()
    errors, warnings = [], []
    index, stories = collect(root)
    graph = {}

    for sid, st in sorted(stories.items()):
        path, meta, body = st["path"], st["meta"], st["body"]
        where = path.relative_to(root).as_posix()
        secs = sections(body)
        dep_section = next((v for k, v in secs.items() if k.startswith("Dependencias")), "")
        deps = []
        for line in dep_section.splitlines():
            if "depende de" in line.lower():
                deps += [d for d in US_ID.findall(line) if d != sid]
        deps = sorted(set(deps))
        related = set(meta.get("related") or [])
        for d in deps:
            if d not in stories:
                errors.append(f"{where}: depende de {d}, que no existe en el workspace")
            if d not in related:
                errors.append(f"{where}: 'related' no incluye la dependencia {d}")
        graph[sid] = [d for d in deps if d in stories]

        # Enlaces Markdown: relativos al archivo, dentro de la KB y con destino existente.
        linked = set()
        for _, target in LINK.findall(body):
            if re.match(r"^(?:[a-z][a-z0-9+.-]*:|/|\\|[A-Za-z]:)", target):
                errors.append(f"{where}: enlace absoluto o externo '{target}' (usar ruta relativa a la KB)")
                continue
            part = target.split("#", 1)[0]
            if not part:
                continue
            dest = (path.parent / part).resolve()
            try:
                dest.relative_to(root)
            except ValueError:
                errors.append(f"{where}: el enlace '{target}' sale de la KB")
                continue
            if not dest.exists():
                errors.append(f"{where}: enlace roto '{target}'")
                continue
            linked.add(dest)

        # IDs de documentos citados en el cuerpo sin enlace a su archivo.
        plain = LINK.sub(r"\1", body)
        for doc_id, paths in sorted(index.items()):
            if doc_id == sid or not re.search(rf"(?<![A-Za-z0-9-]){re.escape(doc_id)}(?![A-Za-z0-9-])", plain):
                continue
            if not any(p in linked for p in paths):
                errors.append(f"{where}: cita {doc_id} sin enlace a su documento")
        for token in sorted(set(DOC_TOKEN.findall(plain))):
            if token not in index and token != sid:
                warnings.append(f"{where}: cita {token}, que no tiene documento en el workspace")

        # Términos ambiguos en criterios sin definición previa.
        rules = next((v for k, v in secs.items() if k.startswith("Reglas")), "")
        criteria = next((v for k, v in secs.items() if k.startswith("Criterios")), "")
        definitions = block(rules, "Definiciones")
        for word in AMBIGUOUS:
            pat = rf"(?i)(?<![\wáéíóúñ]){re.escape(word)}(?![\wáéíóúñ])"
            if re.search(pat, criteria) and not re.search(pat, definitions):
                warnings.append(f"{where}: '{word}' en un criterio sin definir en «**Definiciones:**»")

    cycle = find_cycle(graph)
    if cycle:
        errors.append("dependencias circulares entre US: " + " -> ".join(cycle))
    return errors, warnings, len(stories)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", default=".", help="raíz de la KB")
    a = ap.parse_args(argv)
    errors, warnings, n = check(a.workspace)
    for e in errors:
        print("ERROR", e)
    for w in warnings:
        print("AVISO", w)
    print(f"{n} User Stories revisadas, {len(errors)} errores, {len(warnings)} avisos.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
