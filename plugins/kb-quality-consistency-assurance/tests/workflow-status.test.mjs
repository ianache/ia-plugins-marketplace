// Pruebas del módulo /workflow-status: lector YAML, escaneo de runs STD-RUN-001 de cualquier plugin y estado derivado.
// Ejecutar desde la raíz del plugin: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, statSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { parseYaml } from '../hooks/workflow-status/yaml.js';
import { buildRun, durationSeconds, pickRun, scanRuns, sortRuns } from '../hooks/workflow-status/plan.js';

// Adaptador con la forma de `$.fs` (list, read, stat), sobre una carpeta real.
function fsAt(root) {
  const abs = path => join(root, ...path.split('/'));
  return {
    async list(path) {
      return readdirSync(abs(path), { withFileTypes: true }).map(e => ({ name: e.name, kind: e.isDirectory() ? 'dir' : 'file' }));
    },
    async read(path) {
      return readFileSync(abs(path), 'utf8');
    },
    async stat(path) {
      return { mtimeMs: statSync(abs(path)).mtimeMs };
    },
  };
}

function escribir(root, rel, text) {
  const file = join(root, ...rel.split('/'));
  mkdirSync(join(file, '..'), { recursive: true });
  writeFileSync(file, text, 'utf8');
}

// Salida de PyYAML (safe_dump, estilo de bloque) para un run de demo.
const RUN_YAML = `run_id: r1
plugin: demo-plugin
status: IN_PROGRESS
created_at: '2026-12-05T10:00:00-05:00'
plugin_version: 0.1.0
meta:
  scenario: greenfield
  omitted_gates: []
`;

const PLAN_YAML = `schema_version: 1
run_id: r1
revision: 1
tasks:
- id: T01
  skill: s1
  gate: G1
  depends_on: []
  requires_gates: []
  outputs:
  - type: SOL
    path: design/x.md
- id: T02
  skill: 's2 con: dos puntos'
  gate: G2
  depends_on:
  - T01
  requires_gates:
  - G1
  outputs: []
- id: T03
  skill: s3
  gate: G3
  depends_on:
  - T01
  requires_gates:
  - G1
  outputs: []
gates:
- id: G1
  title: Alcance
  after:
  - T01
  requires: []
- id: G2
  title: Diseño
  after:
  - T02
  requires:
  - G1
- id: G3
  title: Cierre
  after:
  - T03
  requires:
  - G2
`;

const LEDGER_YAML = `tasks:
  T01:
    status: DONE
    execution_id: x
    evidence: []
    at_risk: null
  T02:
    status: PENDING
    evidence: []
    at_risk: null
  T03:
    status: BLOCKED
    evidence: []
    at_risk:
      because: falta fuente
history:
- task: T01
  from: IN_REVIEW
  to: DONE
  at: '2026-12-05T10:05:00-05:00'
  actor: human:ana
  reason: null
`;

const GATES_YAML = `G1:
  status: APPROVED
  proposal: null
  decision:
    actor: human:ana
    evidence: MR-1
    at: '2026-12-05T10:06:00-05:00'
  artifacts: []
  at_risk: null
G2:
  status: PENDING
G3:
  status: PENDING
`;

test('parseYaml lee la salida de bloque de PyYAML', () => {
  const run = parseYaml(RUN_YAML);
  assert.equal(run.run_id, 'r1');
  assert.equal(run.created_at, '2026-12-05T10:00:00-05:00');
  assert.deepEqual(run.meta, { scenario: 'greenfield', omitted_gates: [] });

  const plan = parseYaml(PLAN_YAML);
  assert.deepEqual(plan.tasks.map(t => t.id), ['T01', 'T02', 'T03']);
  assert.equal(plan.tasks[1].skill, 's2 con: dos puntos');
  assert.deepEqual(plan.tasks[1].depends_on, ['T01']);
  assert.deepEqual(plan.tasks[0].outputs, [{ type: 'SOL', path: 'design/x.md' }]);
  assert.equal(plan.gates[1].title, 'Diseño');

  const ledger = parseYaml(LEDGER_YAML);
  assert.equal(ledger.tasks.T03.at_risk.because, 'falta fuente');
  assert.equal(ledger.tasks.T01.at_risk, null);
  assert.equal(ledger.history[0].actor, 'human:ana');

  const gates = parseYaml(GATES_YAML);
  assert.equal(gates.G1.decision.evidence, 'MR-1');
});

test('parseYaml une los escalares que PyYAML parte en varias líneas', () => {
  const doc = `title: Esta descripción es larga y PyYAML la parte porque supera el ancho por defecto
  de ochenta caracteres
other: ok
`;
  assert.deepEqual(parseYaml(doc), {
    title: 'Esta descripción es larga y PyYAML la parte porque supera el ancho por defecto de ochenta caracteres',
    other: 'ok',
  });
});

test('parseYaml trata escalares, listas en línea y comillas', () => {
  assert.deepEqual(parseYaml(`a: null
b: true
c: 3
d: []
e: [G1, G2]
f: 'it''s'
g: "con \\"comillas\\""
`), { a: null, b: true, c: 3, d: [], e: ['G1', 'G2'], f: "it's", g: 'con "comillas"' });
});

test('scanRuns encuentra runs de varios plugins y omite lo que no es STD-RUN-001', async () => {
  const root = mkdtempSync(join(tmpdir(), 'run-plan-'));
  try {
    escribir(root, '.iap_kbm/demo-plugin/runs/r1/run.yaml', RUN_YAML);
    escribir(root, '.iap_kbm/demo-plugin/runs/r1/plan.yaml', PLAN_YAML);
    escribir(root, '.iap_kbm/demo-plugin/runs/r1/ledger.yaml', LEDGER_YAML);
    escribir(root, '.iap_kbm/demo-plugin/runs/r1/gates.yaml', GATES_YAML);
    // Otro plugin, run cerrado: no debe quedar delante del que está en curso.
    escribir(root, '.iap_kbm/otro-plugin/runs/r2/run.yaml', 'run_id: r2\nstatus: CLOSED\n');
    escribir(root, '.iap_kbm/otro-plugin/runs/r2/plan.yaml', 'run_id: r2\ntasks:\n- id: T01\n  skill: a\n  gate: G1\n  depends_on: []\n  requires_gates: []\ngates: []\n');
    escribir(root, '.iap_kbm/otro-plugin/runs/r2/ledger.yaml', 'tasks:\n  T01:\n    status: SKIPPED\n');
    // Formato anterior (sin run.yaml): se omite.
    escribir(root, '.iap_kbm/legacy/runs/old1/execution-plan.json', '{}');

    const { runs, root: hay } = await scanRuns(fsAt(root));
    assert.equal(hay, true);
    assert.deepEqual(runs.map(r => r.key), ['demo-plugin/r1', 'otro-plugin/r2']);
    assert.equal(runs[0].tasks[0].status, 'DONE');
    assert.equal(runs[1].tasks[0].status, 'SKIPPED');
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('scanRuns sin carpeta .iap_kbm indica que no hay raíz', async () => {
  const root = mkdtempSync(join(tmpdir(), 'run-plan-vacio-'));
  try {
    assert.deepEqual(await scanRuns(fsAt(root)), { runs: [], root: false });
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('buildRun deriva READY, conserva SKIPPED y lee el gate de cada tarea', () => {
  const run = buildRun({
    plugin: 'demo-plugin', runId: 'r1', run: parseYaml(RUN_YAML), plan: parseYaml(PLAN_YAML),
    ledger: parseYaml(LEDGER_YAML), gates: parseYaml(GATES_YAML), updatedAt: 1,
  });
  assert.equal(run.key, 'demo-plugin/r1');
  const [t1, t2, t3] = run.tasks;
  assert.equal(t1.status, 'DONE');
  // T02 sin estado escrito: sus dependencias están hechas y G1 aprobado, así que está lista.
  assert.equal(t2.status, 'READY');
  assert.equal(t2.gateStatus, 'PENDING');
  assert.equal(t3.status, 'BLOCKED');
  assert.equal(t3.atRisk, true);
  assert.equal(t1.gateStatus, 'APPROVED');
  assert.deepEqual(run.gates.map(g => [g.id, g.status]), [['G1', 'APPROVED'], ['G2', 'PENDING'], ['G3', 'PENDING']]);
});

test('buildRun deja PENDING una tarea cuya dependencia no está hecha, y READY la que no tiene dependencias', () => {
  const plan = parseYaml(PLAN_YAML);
  const run = buildRun({ plugin: 'p', runId: 'r', run: { status: 'IN_PROGRESS' }, plan, ledger: { tasks: {} }, gates: {}, updatedAt: 0 });
  // T01 no depende de nada y no requiere gates: lista. T02 espera a T01: pendiente.
  assert.equal(run.tasks[0].status, 'READY');
  assert.equal(run.tasks[1].status, 'PENDING');
});

test('buildRun toma inicio, fin y número de ejecuciones del ledger', () => {
  const ledger = parseYaml(`tasks:
  T01:
    status: DONE
    first_started_at: '2026-12-08T10:00:00-05:00'
    finished_at: '2026-12-08T10:15:30-05:00'
    execution_count: 2
  T02:
    status: IN_PROGRESS
    first_started_at: '2026-12-08T10:20:00-05:00'
    finished_at: null
    execution_count: 1
`);
  const run = buildRun({ plugin: 'p', runId: 'r', run: { status: 'IN_PROGRESS' }, plan: parseYaml(PLAN_YAML), ledger, gates: {}, updatedAt: 0 });
  assert.equal(run.tasks[0].firstStartedAt, '2026-12-08T10:00:00-05:00');
  assert.equal(run.tasks[0].finishedAt, '2026-12-08T10:15:30-05:00');
  assert.equal(run.tasks[0].executionCount, 2);
  assert.equal(run.tasks[1].finishedAt, null);
  // T03 no tiene ledger de tiempos: sin datos, no inventa valores.
  assert.equal(run.tasks[2].firstStartedAt, null);
  assert.equal(run.tasks[2].executionCount, null);
});

test('buildRun suma tokens de entrada y salida desde usage.yaml; sin medición, null', () => {
  const usage = {
    T01: parseYaml(`task: T01
usage:
  input_tokens: 1200
  output_tokens: 300
  cache_creation_input_tokens: 5000
  cache_read_input_tokens: 90000
  messages: 4
`),
    T02: parseYaml('task: T02\nusage: null\nreason: sin sesión enlazada\n'),
  };
  const run = buildRun({ plugin: 'p', runId: 'r', run: { status: 'IN_PROGRESS' }, plan: parseYaml(PLAN_YAML), ledger: {}, gates: {}, usage, updatedAt: 0 });
  assert.equal(run.tasks[0].tokensUsed, 1500);      // las lecturas y escrituras de caché no entran en el total
  assert.equal(run.tasks[1].tokensUsed, null);      // usage: null, con motivo
  assert.equal(run.tasks[2].tokensUsed, null);      // sin usage.yaml
});

test('buildRun desglosa los tokens por modelo y esfuerzo; sin desglose, lista vacía', () => {
  const usage = {
    T01: parseYaml(`task: T01
usage:
  input_tokens: 10
  output_tokens: 90
  messages: 3
  by_model:
  - model: claude-sonnet-5-5
    effort: high
    input_tokens: 6
    output_tokens: 80
    messages: 2
  - model: claude-haiku-5-5
    effort: medium
    input_tokens: 4
    output_tokens: 10
    messages: 1
`),
    T02: parseYaml('task: T02\nusage:\n  input_tokens: 1\n  output_tokens: 2\n'),
  };
  const run = buildRun({ plugin: 'p', runId: 'r', run: { status: 'IN_PROGRESS' }, plan: parseYaml(PLAN_YAML), ledger: {}, gates: {}, usage, updatedAt: 0 });
  assert.deepEqual(run.tasks[0].tokensByModel, [
    { model: 'claude-sonnet-5-5', effort: 'high', tokens: 86 },
    { model: 'claude-haiku-5-5', effort: 'medium', tokens: 14 },
  ]);
  assert.deepEqual(run.tasks[1].tokensByModel, []);   // medición sin desglose
  assert.deepEqual(run.tasks[2].tokensByModel, []);   // sin usage.yaml
});

test('durationSeconds: cerrada usa finished_at; en curso usa el instante observado; sin inicio, null', () => {
  const base = { firstStartedAt: '2026-12-08T10:00:00-05:00', finishedAt: null, status: 'DONE' };
  const cerrada = { ...base, finishedAt: '2026-12-08T10:15:30-05:00', status: 'DONE' };
  assert.equal(durationSeconds(cerrada, 0), 930);
  const enCurso = { ...base, status: 'IN_PROGRESS' };
  assert.equal(durationSeconds(enCurso, Date.parse('2026-12-08T10:01:05-05:00')), 65);
  // Una tarea parada (no en curso) sin cierre no tiene duración que mostrar.
  assert.equal(durationSeconds({ ...base, status: 'BLOCKED' }, Date.parse('2026-12-08T11:00:00-05:00')), null);
  assert.equal(durationSeconds({ ...base, firstStartedAt: null }, 0), null);
});

test('pickRun elige por clave o por run-id, y sortRuns pone los runs en curso primero', () => {
  const a = { key: 'x/r1', runId: 'r1', status: 'CLOSED', updatedAt: 9 };
  const b = { key: 'y/r2', runId: 'r2', status: 'IN_PROGRESS', updatedAt: 1 };
  const sorted = sortRuns([a, b]);
  assert.deepEqual(sorted.map(r => r.key), ['y/r2', 'x/r1']);
  assert.equal(pickRun(sorted, undefined), sorted[0]);
  assert.equal(pickRun(sorted, 'x/r1'), a);
  assert.equal(pickRun(sorted, 'r2'), b);
  assert.equal(pickRun(sorted, 'nada'), null);
});
