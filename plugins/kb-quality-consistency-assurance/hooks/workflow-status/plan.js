// Runs de cualquier plugin según STD-RUN-001: `.iap_kbm/<plugin>/runs/<run-id>/` con run.yaml, plan.yaml,
// ledger.yaml y gates.yaml. Solo lectura. Los runs de formatos anteriores (sin run.yaml) se omiten.
import { parseYaml } from './yaml.js';

export const RUNS_ROOT = '.iap_kbm';

const DONE_TASK = new Set(['DONE', 'SKIPPED']);
const OPEN_GATE = new Set(['APPROVED', 'OMITTED']);

// Una tarea sin estado escrito y con dependencias y gates cumplidos se muestra como READY (no se almacena).
function taskStatus(stored, dependsOn, requiresGates, gateOf) {
  if (stored !== 'PENDING') return stored;
  const depsOk = dependsOn.every(id => DONE_TASK.has(gateOf.tasks[id]));
  const gatesOk = requiresGates.every(id => OPEN_GATE.has(gateOf.gates[id]));
  return depsOk && gatesOk ? 'READY' : 'PENDING';
}

// Tokens de una tarea a partir de su tasks/<id>/usage.yaml (run_core): entrada + salida. Null si no se ha medido.
// Las lecturas de caché no se suman: el total sirve para comparar tareas, no para facturar.
export function tokensOf(record) {
  const u = record?.usage;
  if (!u || typeof u.input_tokens !== 'number' || typeof u.output_tokens !== 'number') return null;
  return u.input_tokens + u.output_tokens;
}

// Desglose de tokens de una tarea por modelo y esfuerzo (usage.yaml `by_model`): entrada + salida de cada grupo.
// Lista vacía si el fichero no trae desglose (medición anterior).
export function breakdownOf(record) {
  const rows = record?.usage?.by_model;
  if (!Array.isArray(rows)) return [];
  return rows.map(r => ({
    model: String(r.model ?? 'desconocido'),
    effort: String(r.effort ?? 'desconocido'),
    tokens: (Number(r.input_tokens) || 0) + (Number(r.output_tokens) || 0),
  }));
}

// Une los cuatro documentos de un run en la vista que muestra el panel. Entradas ya parseadas.
// `usage`: mapa tarea → contenido de su usage.yaml (opcional).
export function buildRun({ plugin, runId, run, plan, ledger, gates, usage = {}, updatedAt }) {
  const statusOf = {
    tasks: Object.fromEntries((plan.tasks ?? []).map(t => [t.id, (ledger?.tasks?.[t.id]?.status) ?? 'PENDING'])),
    gates: Object.fromEntries((plan.gates ?? []).map(g => [g.id, (gates?.[g.id]?.status) ?? 'PENDING'])),
  };
  const tasks = (plan.tasks ?? []).map(t => {
    const requiresGates = t.requires_gates ?? [];
    const stored = ledger?.tasks?.[t.id] ?? {};
    return {
      id: t.id,
      skill: t.skill ?? '',
      gate: t.gate ?? '',
      dependsOn: t.depends_on ?? [],
      requiresGates,
      status: taskStatus(statusOf.tasks[t.id], t.depends_on ?? [], requiresGates, statusOf),
      gateStatus: statusOf.gates[t.gate] ?? 'PENDING',
      atRisk: Boolean(stored.at_risk),
      firstStartedAt: stored.first_started_at ?? null,
      finishedAt: stored.finished_at ?? null,
      executionCount: stored.execution_count ?? null,
      tokensUsed: tokensOf(usage[t.id]),
      tokensByModel: breakdownOf(usage[t.id]),
    };
  });
  return {
    key: `${plugin}/${runId}`,
    plugin,
    runId,
    status: run?.status ?? '',
    createdAt: run?.created_at ?? null,
    planId: plan.run_id ?? runId,
    tasks,
    gates: (plan.gates ?? []).map(g => ({ id: g.id, title: g.title ?? '', status: statusOf.gates[g.id] })),
    updatedAt,
  };
}

// Segundos desde la primera ejecución de la tarea: hasta su cierre, o hasta `nowMs` si sigue en curso.
// Devuelve null si la tarea no ha empezado o si la fecha no se puede leer.
export function durationSeconds(task, nowMs) {
  if (!task.firstStartedAt) return null;
  const start = Date.parse(task.firstStartedAt);
  let end = null;
  if (task.finishedAt) end = Date.parse(task.finishedAt);
  else if (task.status === 'IN_PROGRESS') end = nowMs;
  if (Number.isNaN(start) || end === null || Number.isNaN(end)) return null;
  return Math.max(0, Math.round((end - start) / 1000));
}

// Orden: runs en curso primero, y dentro de cada grupo el que se modificó más recientemente.
export function sortRuns(runs) {
  return [...runs].sort((a, b) => (b.status === 'IN_PROGRESS') - (a.status === 'IN_PROGRESS') || b.updatedAt - a.updatedAt);
}

// Elige el run pedido (`<plugin>/<run-id>` o solo `<run-id>`) o, sin pedido, el más reciente.
export function pickRun(runs, wanted) {
  if (!wanted) return runs[0] ?? null;
  return runs.find(run => run.key === wanted || run.runId === wanted) ?? null;
}

// Recorre `.iap_kbm/` con un adaptador de ficheros `{ list(path), read(path), stat(path) }` (el de `$.fs`).
export async function scanRuns(fs) {
  let plugins;
  try {
    plugins = (await fs.list(RUNS_ROOT)).filter(entry => entry.kind === 'dir').map(entry => entry.name);
  } catch {
    return { runs: [], root: false };
  }
  const runs = [];
  for (const plugin of plugins) {
    let ids;
    try {
      ids = (await fs.list(`${RUNS_ROOT}/${plugin}/runs`)).filter(entry => entry.kind === 'dir').map(entry => entry.name);
    } catch {
      continue;
    }
    for (const runId of ids) {
      const dir = `${RUNS_ROOT}/${plugin}/runs/${runId}`;
      try {
        const run = parseYaml(await fs.read(`${dir}/run.yaml`));
        if (!run || typeof run !== 'object') continue;
        const plan = parseYaml(await fs.read(`${dir}/plan.yaml`));
        const ledger = await optionalYaml(fs, `${dir}/ledger.yaml`);
        const gates = await optionalYaml(fs, `${dir}/gates.yaml`);
        const usage = {};
        for (const t of plan.tasks ?? []) usage[t.id] = await optionalYaml(fs, `${dir}/tasks/${t.id}/usage.yaml`);
        const { mtimeMs } = await fs.stat(`${dir}/ledger.yaml`).catch(() => fs.stat(`${dir}/run.yaml`));
        runs.push(buildRun({ plugin, runId: run.run_id ?? runId, run, plan, ledger, gates, usage, updatedAt: mtimeMs }));
      } catch {
        // Un run a medio escribir o con otro formato se omite hasta el siguiente sondeo.
      }
    }
  }
  return { runs: sortRuns(runs), root: true };
}

async function optionalYaml(fs, path) {
  try {
    return parseYaml(await fs.read(path)) ?? {};
  } catch {
    return {};
  }
}
