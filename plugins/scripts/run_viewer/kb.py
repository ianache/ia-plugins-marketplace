"""Base de conocimientos del workspace: documentos Markdown con frontmatter YAML. Solo lectura.

Lista los `.md` bajo el workspace (sin carpetas ocultas como `.iap_kbm`) y devuelve el frontmatter como mapa
y el cuerpo sin frontmatter. Toda ruta se valida contra el workspace antes de leer.
"""
import os, pathlib, re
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
