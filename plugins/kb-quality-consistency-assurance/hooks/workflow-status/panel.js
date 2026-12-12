// Módulo de workflow-status (/workflow-status): panel «Estado del workflow» con las tareas del run en curso de cualquier plugin
// (STD-RUN-001, en `.iap_kbm/`). Sin efectos al iniciar sesión: el registro del comando vive en el session.start
// de register.js y el sondeo del panel arranca la primera vez que se usa /workflow-status. Estado en $.state.
import { durationSeconds, pickRun, scanRuns, RUNS_ROOT } from './plan.js';

const PANE = 'workflow-status';
const EVERY_MS = 2000;
const VIEW = { plugin: 'kb-quality-consistency-assurance', key: 'runPlanView' };
const INITIAL = { selected: null, run: null, message: 'Usa /workflow-status para ver el estado del workflow en curso.' };

// Estados de tarea de STD-RUN-001 en español, para el panel.
const ESTADO = {
  PENDING: 'pendiente',
  READY: 'lista',
  IN_PROGRESS: 'en curso',
  IN_REVIEW: 'en revisión',
  DONE: 'hecha',
  SKIPPED: 'omitida',
  BLOCKED: 'bloqueada',
  FAILED: 'fallida',
};

// Estado del run (run.yaml `status`) en español.
const ESTADO_RUN = {
  IN_PROGRESS: 'en curso',
  CLOSED: 'cerrado',
};

// Estados de gate en español.
const ESTADO_GATE = {
  PENDING: 'pendiente',
  PROPOSED: 'propuesto',
  APPROVED: 'aprobado',
  OMITTED: 'omitido',
  REOPENED: 'reabierto',
};

// Fecha y hora de un instante ISO, en el formato del visor de runs.
const fmtWhen = iso => (iso ? new Date(iso).toLocaleString('es-ES', { dateStyle: 'short', timeStyle: 'medium' }) : '—');

let busy = false;
let stopTimer = null;

// Duración en lenguaje llano: «1 h 5 min 3 s».
function humanDur(sec) {
  const d = Math.floor(sec / 86400);
  const h = Math.floor((sec % 86400) / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = Math.floor(sec % 60);
  return [d ? `${d} d` : '', h ? `${h} h` : '', m ? `${m} min` : '', (s || (!d && !h && !m)) ? `${s} s` : '']
    .filter(Boolean).join(' ');
}

// Línea de tiempos de una tarea: inicio, fin, duración y número de ejecuciones.
function timingText(task, nowMs) {
  const sec = durationSeconds(task, nowMs);
  const dur = sec === null ? '—' : humanDur(sec) + (task.status === 'IN_PROGRESS' ? ' (en curso)' : '');
  const count = task.executionCount ?? '—';
  return `inicio ${fmtWhen(task.firstStartedAt)} · fin ${fmtWhen(task.finishedAt)} · ${dur} · ${count} ejec.`;
}

const glyph = status =>
  status === 'DONE' ? '✔'
  : status === 'IN_PROGRESS' || status === 'IN_REVIEW' ? '▶'
  : status === 'BLOCKED' || status === 'FAILED' ? '■'
  : status === 'SKIPPED' ? '–'
  : status === 'READY' ? '◆'
  : '○';

// Color de cada estado, con las claves del tema del engine.
const tone = status =>
  status === 'DONE' ? 'success'
  : status === 'IN_PROGRESS' || status === 'IN_REVIEW' ? 'suggestion'
  : status === 'BLOCKED' || status === 'FAILED' ? 'error'
  : status === 'READY' ? 'warning'
  : 'inactive';

// Busca el run pedido (o el más reciente en curso) leyendo los ficheros de `.iap_kbm/` del workspace.
async function scan($, selected) {
  // Las llamadas a $.fs van dentro de funciones: el módulo no pasa el objeto $.fs como valor.
  const fs = {
    list: path => $.fs.list(path),
    read: path => $.fs.read(path),
    stat: path => $.fs.stat(path),
  };
  const { runs, root } = await scanRuns(fs);
  if (!root) return { selected, run: null, message: `No se encuentra ${RUNS_ROOT}/ desde el directorio de trabajo.` };
  if (runs.length === 0) return { selected, run: null, message: 'No hay runs STD-RUN-001 en el workspace.' };
  const run = pickRun(runs, selected);
  if (!run) return { selected, run: null, message: `No hay un run «${selected}».` };
  return { selected, run, message: '' };
}

async function refresh($) {
  if (busy) return;
  busy = true;
  try {
    const { value } = await $.state.get(VIEW);
    const current = value ?? INITIAL;
    // observedAt cambia en cada sondeo: así el panel se repinta y las duraciones en curso avanzan.
    const next = { ...(await scan($, current.selected)), observedAt: Date.now() };
    await $.state.set(VIEW, next);
  } finally {
    busy = false;
  }
}

export function registerRunPlan(on) {
  on('command.run', { command: 'run-plan' }, async ($, e) => {
    const wanted = String(e?.args ?? '').trim();
    const { value } = await $.state.get(VIEW);
    await $.state.set(VIEW, { ...(value ?? INITIAL), selected: wanted || null });
    await refresh($);
    if (!stopTimer) {
      stopTimer = $.clock.every(EVERY_MS, () => {
        refresh($).catch(() => undefined);
      });
    }
    await $.ui.open({ id: PANE, title: 'Plan del run' });

    return {
      text: wanted ? `Panel del plan: ${wanted}.` : 'Panel del plan: run en curso más reciente.',
    };
  });
  on('command.run', { command: 'workflow-status' }, async ($, e) => {
    const wanted = String(e?.args ?? '').trim();
    const { value } = await $.state.get(VIEW);
    await $.state.set(VIEW, { ...(value ?? INITIAL), selected: wanted || null });
    await refresh($);
    if (!stopTimer) {
      stopTimer = $.clock.every(EVERY_MS, () => {
        refresh($).catch(() => undefined);
      });
    }
    await $.ui.open({ id: PANE, title: 'Plan del run' });

    return {
      text: wanted ? `Panel del plan: ${wanted}.` : 'Panel del plan: run en curso más reciente.',
    };
  });

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Progress, Text } = $.ui.resolve(e);
    const { value } = await $.state.get(VIEW);
    const { run, message, observedAt } = value ?? INITIAL;
    const nowMs = observedAt ?? Date.now();

    if (!run) {
      return h(Box, { flexDirection: 'column', paddingX: 1 },
        h(Text, { dimColor: true }, message));
    }

    const finished = run.tasks.filter(task => task.status === 'DONE' || task.status === 'SKIPPED').length;
    return h(Box, { flexDirection: 'column', paddingX: 1, gap: 1 },
      h(Box, { flexDirection: 'column' },
        h(Text, { bold: true }, `${run.plugin} · ${run.runId}`),
        h(Text, { dimColor: true }, `${ESTADO_RUN[run.status] ?? run.status}${run.planId !== run.runId ? ` · plan ${run.planId}` : ''}`)),
      h(Progress, {
        label: 'Completadas',
        value: finished,
        max: run.tasks.length,
        valueText: `${finished}/${run.tasks.length}`,
        color: 'success',
      }),
      h(Box, { flexDirection: 'column', overflowY: 'scroll', gap: 1 },
        ...run.tasks.map(task => h(Box, { key: task.id, flexDirection: 'column' },
          h(Box, { flexDirection: 'row', gap: 1 },
            h(Text, { color: tone(task.status) }, glyph(task.status)),
            h(Text, { bold: task.status === 'IN_PROGRESS' }, task.id),
            h(Text, { color: tone(task.status) }, ESTADO[task.status] ?? task.status),
            task.atRisk ? h(Text, { color: 'warning' }, 'en riesgo') : null),
          h(Box, { flexDirection: 'column', paddingX: 2 },
            h(Text, { dimColor: true, wrap: 'truncate-end' }, task.skill),
            h(Text, { dimColor: true, wrap: 'truncate-end' }, timingText(task, nowMs)),
            h(Text, { dimColor: true, wrap: 'truncate-end' }, `tokens used: ${task.tokensUsed ?? '—'}`),
            ...task.tokensByModel.map(b => h(Text, { key: `${b.model}-${b.effort}`, dimColor: true, wrap: 'truncate-end' },
              `  ${b.model.replace(/^claude-/, '')} · ${b.effort}: ${b.tokens}`)),
            h(Text, { dimColor: true, wrap: 'truncate-end' },
              (task.dependsOn.length > 0 ? `tras ${task.dependsOn.join(', ')}` : 'sin dependencias') +
              ` · gate ${task.gate} ${ESTADO_GATE[task.gateStatus] ?? task.gateStatus}`)))),
      ));
  });
}
