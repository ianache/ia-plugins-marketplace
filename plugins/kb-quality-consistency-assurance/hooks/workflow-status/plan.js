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
  else if (['IN_PROGRESS', 'IN_REVIEW'].includes(task.status)) end = nowMs;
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

// Optimistic read: reject active journals and changing records; never recover or write from the MOD.
const STATE_FILES = ['run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml'];
async function snapshot(fs, dir) {
  const pending = async () => (await fs.list(dir)).some(e =>
    ['.state-journal.json', '.approval-intent.json'].includes(e.name));
  for (let attempt = 0; attempt < 3; attempt++) {
    if (await pending()) continue;
    const first = await Promise.all(STATE_FILES.map(async name => {
      try { return { text: await fs.read(`${dir}/${name}`) }; }
      catch (error) { return { error: String(error?.message ?? error) }; }
    }));
    const second = await Promise.all(STATE_FILES.map(async name => {
      try { return { text: await fs.read(`${dir}/${name}`) }; }
      catch (error) { return { error: String(error?.message ?? error) }; }
    }));
    if (await pending() || JSON.stringify(first) !== JSON.stringify(second)) continue;
    return Object.fromEntries(STATE_FILES.map((name, i) => [name, first[i]]));
  }
  throw new Error('Actualización transaccional en curso; se reintentará en el próximo sondeo');
}

// Recorre `.iap_kbm/` con un adaptador de ficheros `{ list(path), read(path), stat(path) }` (el de `$.fs`).
export async function scanRuns(fs) {
  const diagnostics = [];
  const report = (key, file, error) => diagnostics.push({ key, file, message: String(error?.message ?? error) });
  let plugins;
  try {
    plugins = (await fs.list(RUNS_ROOT)).filter(e => e.kind === 'dir').map(e => e.name);
  } catch (error) {
    report('', RUNS_ROOT, error);
    return { runs: [], root: false, diagnostics };
  }
  const runs = [];
  for (const plugin of plugins) {
    let ids;
    try {
      ids = (await fs.list(`${RUNS_ROOT}/${plugin}/runs`)).filter(e => e.kind === 'dir').map(e => e.name);
    } catch (error) {
      report(plugin, 'runs/', error);
      continue;
    }
    for (const runId of ids) {
      const key = `${plugin}/${runId}`;
      const dir = `${RUNS_ROOT}/${key.replace('/', '/runs/')}`;
      let file = 'run.yaml';
      try {
        const records = await snapshot(fs, dir);
        const read = async name => {
          file = name;
          if (records[name].error !== undefined) throw new Error(records[name].error);
          const value = parseYaml(records[name].text);
          if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Se esperaba un mapa YAML');
          return value;
        };
        const run = await read('run.yaml');
        for (const field of ['schema_version','run_id','plugin','plugin_version','pathmap_version','workspace_root','created_at','status','meta']) {
          if (!Object.hasOwn(run, field)) throw new Error(`Campo obligatorio ausente: ${field}`);
        }
        if (run.run_id !== runId || run.plugin !== plugin) throw new Error('Identidad incompatible con el directorio');
        if (!['IN_PROGRESS','DONE'].includes(run.status)) throw new Error('Estado de RUN inválido');
        const plan = await read('plan.yaml');
        if (plan.run_id !== runId || plan.schema_version !== run.schema_version) throw new Error('Identidad o versión del plan incompatible');
        for (const field of ['tasks','gates']) {
          if (!Array.isArray(plan[field])) throw new Error(`${field} debe ser una lista`);
          if (plan[field].some(x => !x || typeof x.id !== 'string' || !x.id)) throw new Error(`ID inválido en ${field}`);
          if (new Set(plan[field].map(x => x.id)).size !== plan[field].length) throw new Error(`IDs duplicados en ${field}`);
        }
        const ledger = await read('ledger.yaml');
        if (ledger.schema_version !== run.schema_version || !ledger.tasks || Array.isArray(ledger.tasks) || typeof ledger.tasks !== 'object') throw new Error('Ledger incompatible');
        const gates = await read('gates.yaml');
        for (const [name, items, records, allowed] of [
          ['ledger.yaml', plan.tasks, ledger.tasks, ['PENDING','IN_PROGRESS','IN_REVIEW','DONE','BLOCKED','FAILED','SKIPPED']],
          ['gates.yaml', plan.gates, gates, ['PENDING','PROPOSED','APPROVED','OMITTED','REOPENED']]
        ]) {
          file = name;
          if (Object.keys(records).length !== items.length || items.some(x => !allowed.includes(records[x.id]?.status))) throw new Error('Registros o estados incompatibles con el plan');
        }
        const usage = {};
        for (const t of plan.tasks) {
          try { usage[t.id] = parseYaml(await fs.read(`${dir}/tasks/${t.id}/usage.yaml`)) ?? {}; }
          catch { /* métricas opcionales: no equivalen a cero */ }
        }
        file = 'ledger.yaml';
        const { mtimeMs } = await fs.stat(`${dir}/ledger.yaml`).catch(() => fs.stat(`${dir}/run.yaml`));
        file = 'plan.yaml';
        runs.push(buildRun({ plugin, runId, run, plan, ledger, gates, usage, updatedAt: mtimeMs }));
      } catch (error) {
        report(key, file, error);
      }
    }
  }
  return { runs: sortRuns(runs), root: true, diagnostics };
}
