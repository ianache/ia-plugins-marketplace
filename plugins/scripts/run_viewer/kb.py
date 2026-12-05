"""Base de conocimientos del workspace: documentos Markdown con frontmatter YAML. Solo lectura.

Lista los `.md` bajo el workspace (sin carpetas ocultas como `.iap_kbm`) y devuelve el frontmatter como mapa
y el cuerpo sin frontmatter. Toda ruta se valida contra el workspace antes de leer.
"""
import os, pathlib, posixpath, re
from pathlib import PurePosixPath

import yaml

MAX_BYTES = 1024 * 1024
MAX_DOCS = 2000
SKIP_DIRS = {'node_modules', '__pycache__'}


def _plain(value):
    """Convierte el frontmatter a tipos JSON (fechas y claves no textuales a texto)."""
    if isinstance(value, dict): return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)): return [_plain(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)): return value
    return str(value)


def split_frontmatter(text):
    """Devuelve (meta, body, error). Sin frontmatter, meta es {} y body es el texto completo."""
    t = text.lstrip('\ufeff')
    if not (t.startswith('---\n') or t.startswith('---\r\n')): return {}, text, None
    lines = t.splitlines(keepends=True)
    for i in range(1, len(lines)):
        if lines[i].rstrip('\r\n') in ('---', '...'):
            raw, body = ''.join(lines[1:i]), ''.join(lines[i + 1:])
            try: meta = yaml.safe_load(raw) if raw.strip() else {}
            except yaml.YAMLError as exc: return {}, body, 'frontmatter YAML no válido: %s' % exc
            if meta is None: meta = {}
            if not isinstance(meta, dict): return {}, body, 'el frontmatter no es un mapa clave: valor'
            return _plain(meta), body, None
    return {}, text, 'frontmatter sin cierre (---)'


def _first_heading(body):
    m = re.search(r'^#\s+(.+?)\s*$', body, re.M)
    return m.group(1) if m else ''


def _title(path, rel, head_text):
    meta, body, _ = split_frontmatter(head_text)
    return str(meta.get('title') or _first_heading(body) or path.stem), rel


def _visible_parts(parts):
    """Las rutas ocultas solo son accesibles en `.iap_kbm/` (estado de los runs), y solo en lectura."""
    return bool(parts) and not any(p in ('', '.', '..') for p in parts) and all(not p.startswith('.') or (i == 0 and p == '.iap_kbm') for i, p in enumerate(parts))


def _inside(root, target):
    try: return target.resolve().is_relative_to(root)
    except (OSError, ValueError): return False


def list_docs(ws):
    """Documentos .md del workspace: [{path, title, size, modified}], ordenados por carpeta."""
    root = pathlib.Path(ws).resolve()
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if not d.startswith('.') and d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.startswith('.') or not fn.lower().endswith('.md'): continue
            p = pathlib.Path(dp) / fn
            if not _inside(root, p): continue
            try:
                st = p.stat()
                if st.st_size > MAX_BYTES: continue
                with p.open('r', encoding='utf-8', errors='replace') as fh: head = fh.read(8192)
            except OSError: continue
            rel = p.relative_to(root).as_posix()
            title, _ = _title(p, rel, head)
            out.append({'path': rel, 'title': title, 'size': st.st_size, 'modified': int(st.st_mtime)})
            if len(out) >= MAX_DOCS: return out
    return out


def read_doc(ws, rel):
    """Devuelve (respuesta, código HTTP) con frontmatter y cuerpo. Rechaza rutas fuera del workspace, ocultas o no .md."""
    rel = str(rel or '').replace(chr(92), '/')
    if not rel or '\x00' in rel or rel.startswith('/') or re.match(r'^[A-Za-z]:', rel): return {'error': 'ruta no válida'}, 400
    parts = PurePosixPath(rel).parts
    if not _visible_parts(parts) or not rel.lower().endswith('.md'):
        return {'error': 'ruta no válida'}, 400
    root = pathlib.Path(ws).resolve()
    target = root.joinpath(*parts)
    if not _inside(root, target) or not target.resolve().is_file(): return {'error': 'documento no encontrado'}, 404
    if target.stat().st_size > MAX_BYTES: return {'error': 'documento demasiado grande'}, 413
    text = target.read_text(encoding='utf-8', errors='replace')
    meta, body, err = split_frontmatter(text)
    return {'path': rel, 'title': str(meta.get('title') or _first_heading(body) or target.stem),
            'frontmatter': meta, 'frontmatter_error': err, 'body': body}, 200


GRAPH_DEPTH = 3
GRAPH_MAX_NODES = 200


def _ref(entry):
    """Referencia de una entrada de `sources`: texto, o mapa con `resource`, `path`, `ref` o `id`."""
    if isinstance(entry, dict):
        entry = next((entry[k] for k in ('resource', 'path', 'ref', 'id') if entry.get(k)), '')
    return str(entry or '').strip().replace(chr(92), '/')


def _index(ws):
    """Documentos visibles con los campos del mapa: {path: {id, title, state, version, sources}}."""
    root = pathlib.Path(ws).resolve()
    out = {}
    for d in list_docs(ws):
        try: text = root.joinpath(*d['path'].split('/')).read_text(encoding='utf-8', errors='replace')
        except OSError: continue
        meta, _, _ = split_frontmatter(text)
        srcs = meta.get('sources') or []
        if not isinstance(srcs, list): srcs = [srcs]
        out[d['path']] = {'id': str(meta.get('id') or ''), 'title': d['title'],
                          'state': str(meta.get('state') or meta.get('status') or ''),
                          'version': str(meta.get('version') or ''),
                          'sources': [r for r in (_ref(e) for e in srcs) if r]}
    return out


def _resolve(ref, doc, index, by_id):
    """Ruta del documento al que apunta `ref` (relativa al workspace, relativa al documento o id), o None."""
    for c in (posixpath.normpath(ref), posixpath.normpath(posixpath.join(posixpath.dirname(doc), ref))):
        if c in index: return c
    return by_id.get(ref)


def graph(ws, rel):
    """Dependencias de un documento. `level` < 0: fuentes (de dónde viene), > 0: documentos que lo usan como fuente."""
    index = _index(ws)
    rel = str(rel or '').replace(chr(92), '/')
    if rel not in index: return {'error': 'documento no encontrado'}, 404
    by_id = {n['id']: p for p, n in index.items() if n['id']}
    src = {p: [_resolve(r, p, index, by_id) or 'ref:' + r for r in n['sources']] for p, n in index.items()}
    dst = {}
    for p, targets in src.items():
        for t in targets: dst.setdefault(t, []).append(p)

    def node(key):
        if key.startswith('ref:') or key not in index:
            r = key[4:]
            return {'key': key, 'path': r, 'id': '', 'title': r, 'state': '', 'version': '', 'exists': False}
        n = index[key]
        return {'key': key, 'path': key, 'exists': True, 'id': n['id'], 'title': n['title'],
                'state': n['state'], 'version': n['version']}

    level, nodes, edges, truncated = {rel: 0}, {rel: node(rel)}, set(), False
    for sign, adj in ((-1, src), (1, dst)):
        frontier = [rel]
        for depth in range(1, GRAPH_DEPTH + 1):
            nxt = []
            for cur in frontier:
                for nb in adj.get(cur, []):
                    edges.add((nb, cur) if sign < 0 else (cur, nb))
                    if nb in level: continue
                    if len(level) >= GRAPH_MAX_NODES:
                        truncated = True; continue
                    level[nb] = sign * depth
                    nodes[nb] = node(nb)
                    if not nb.startswith('ref:'): nxt.append(nb)
            frontier = nxt
    return {'center': rel, 'depth': GRAPH_DEPTH, 'truncated': truncated,
            'nodes': [dict(nodes[k], level=level[k]) for k in level],
            'edges': [{'from': a, 'to': b} for a, b in sorted(edges)]}, 200
