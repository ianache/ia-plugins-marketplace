// Lector YAML mínimo para los ficheros de run STD-RUN-001 (salida de PyYAML en estilo de bloque).
// Soporta: mapas; secuencias, también al mismo nivel que su clave (como escribe PyYAML); escalares
// sin comillas, entrecomillados y plegados en varias líneas; `null`, booleanos, enteros, `[]`, `{}` y
// listas en línea. No soporta anclas, etiquetas ni bloques `|` o `>`, que run_core no genera.

const isItem = text => text === '-' || text.startsWith('- ');

const KEY = /^('(?:[^']|'')*'|"(?:[^"\\]|\\.)*"|[^'"#\s][^:]*?):(?:\s+(.*))?$/;

function splitKey(text) {
  const m = KEY.exec(text);
  if (!m) return null;
  return { key: unquoteKey(m[1]), value: (m[2] ?? '').trim() };
}

function unquoteKey(raw) {
  return raw.startsWith("'") ? raw.slice(1, -1).replace(/''/g, "'")
    : raw.startsWith('"') ? JSON.parse(raw)
    : raw;
}

function splitFlow(inner) {
  return inner.trim() === '' ? [] : inner.split(',').map(part => part.trim());
}

export function scalar(raw) {
  const s = String(raw).trim();
  if (s === '' || s === 'null' || s === '~') return null;
  if (s === '[]') return [];
  if (s === '{}') return {};
  if (s.startsWith('[') && s.endsWith(']')) return splitFlow(s.slice(1, -1)).map(scalar);
  if (s.startsWith("'") && s.endsWith("'") && s.length >= 2) return s.slice(1, -1).replace(/''/g, "'");
  if (s.startsWith('"') && s.endsWith('"') && s.length >= 2) {
    try { return JSON.parse(s); } catch { return s.slice(1, -1); }
  }
  if (s === 'true') return true;
  if (s === 'false') return false;
  if (/^-?\d+$/.test(s)) return Number(s);
  return s;
}

// Convierte el texto de un documento YAML de run en objetos JS. Lanza error si la estructura no es la esperada.
export function parseYaml(text) {
  const lines = [];
  for (const raw of String(text).split(/\r?\n/)) {
    const body = raw.trimEnd();
    const trimmed = body.trimStart();
    if (trimmed === '' || trimmed.startsWith('#')) continue;
    lines.push({ indent: body.length - trimmed.length, text: trimmed });
  }
  let pos = 0;

  const block = indent => (isItem(lines[pos].text) ? seq(indent) : map(indent));

  function map(indent) {
    const out = {};
    while (pos < lines.length && lines[pos].indent === indent && !isItem(lines[pos].text)) {
      const kv = splitKey(lines[pos].text);
      if (!kv) throw new Error(`YAML no válido: ${lines[pos].text}`);
      pos += 1;
      if (kv.value === '') {
        const next = lines[pos];
        if (next && next.indent > indent) out[kv.key] = block(next.indent);
        else if (next && next.indent === indent && isItem(next.text)) out[kv.key] = seq(indent);
        else out[kv.key] = null;
      } else {
        const continuation = [];
        while (pos < lines.length && lines[pos].indent > indent) continuation.push(lines[pos++].text);
        out[kv.key] = scalar([kv.value, ...continuation].join(' '));
      }
    }
    return out;
  }

  function seq(indent) {
    const out = [];
    while (pos < lines.length && lines[pos].indent === indent && isItem(lines[pos].text)) {
      const rest = lines[pos].text === '-' ? '' : lines[pos].text.slice(2).trim();
      if (rest !== '' && splitKey(rest)) {
        // `- clave: valor`: el mapa del ítem empieza en esta línea, dos columnas a la derecha del guion.
        lines[pos] = { indent: indent + 2, text: rest };
        out.push(map(indent + 2));
      } else if (rest === '') {
        pos += 1;
        const next = lines[pos];
        out.push(next && next.indent > indent ? block(next.indent) : null);
      } else {
        pos += 1;
        const continuation = [];
        while (pos < lines.length && lines[pos].indent > indent) continuation.push(lines[pos++].text);
        out.push(scalar([rest, ...continuation].join(' ')));
      }
    }
    return out;
  }

  if (lines.length === 0) return null;
  const value = block(lines[0].indent);
  if (pos < lines.length) throw new Error(`YAML no válido en la línea: ${lines[pos].text}`);
  return value;
}
