// Módulo del plan de run (/run-plan): panel «Plan del run» con las tareas del run de qa-design en curso.
// Sin efectos al iniciar sesión: el registro del comando vive en el session.start de register.js y el
// sondeo del panel arranca la primera vez que se usa /run-plan. Estado en $.state, no en variables del módulo.
import { RUNS_DIR, buildRun, parsePlan, parseStatus } from './plan.js';

const PANE = 'run-plan';
const EVERY_MS = 2000;
const VIEW = { plugin: 'kb-quality-consistency-assurance', key: 'runPlanView' };
const INITIAL = { selected: null, run: null, message: 'Usa /run-plan para ver el plan del run en curso.' };

// Estados del orquestador en español, para el panel.
const ESTADO = {
  PENDING: 'pendiente',
  AUTHORIZED: 'autorizada',
  IN_PROGRESS: 'en curso',
  COMPLETED: 'hecha',
  BLOCKED: 'bloqueada',
  FAILED: 'fallida',
  IN_REVIEW: 'en revisión',
};

const glyph = status =>
  status === 'COMPLETED' ? '✔'
  : status === 'IN_PROGRESS' ? '▶'
  : status === 'BLOCKED' || status === 'FAILED' ? '■'
  : status === 'AUTHORIZED' ? '◆'
  : '○';

// Color de cada estado, con las claves del tema del engine.
const tone = status =>
  status === 'COMPLETED' ? 'success'
  : status === 'IN_PROGRESS' ? 'suggestion'
  : status === 'BLOCKED' || status === 'FAILED' ? 'error'
  : status === 'AUTHORIZED' ? 'warning'
  : 'inactive';

// Busca el run en curso (o el elegido) leyendo los ficheros del run.
async function scan($, selected) {
  let names;
  try {
    const entries = await $.fs.list(RUNS_DIR);
    names = entries.filter(entry => entry.kind === 'dir').map(entry => entry.name);
  } catch {
    return { selected, run: null, message: `No se encuentra ${RUNS_DIR} desde el directorio de trabajo.` };
  }

  const running = [];
  for (const name of names) {
    const dir = `${RUNS_DIR}/${name}`;
    try {
      const status = parseStatus(await $.fs.read(`${dir}/plan-status.yaml`));
      if (status.runStatus !== 'IN_PROGRESS') continue;
      const plan = parsePlan(await $.fs.read(`${dir}/plan.yaml`));
      const { mtimeMs } = await $.fs.stat(`${dir}/plan-status.yaml`);
      running.push(buildRun(name, plan, status, mtimeMs));
    } catch {
      // Un run a medio escribir se omite hasta el siguiente sondeo.
    }
  }

  running.sort((a, b) => b.updatedAt - a.updatedAt);
  const run = running.find(one => one.runId === selected) ?? running[0] ?? null;
  if (!run) return { selected, run: null, message: 'No hay runs en curso.' };
  return { selected, run, message: '' };
}

let busy = false;
let stopTimer = null;

async function refresh($) {
  if (busy) return;
  busy = true;
  try {
    const { value } = await $.state.get(VIEW);
    const current = value ?? INITIAL;
    const next = await scan($, current.selected);
    if (JSON.stringify(next) !== JSON.stringify(current)) {
      await $.state.set(VIEW, next);
    }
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

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Progress, Text } = $.ui.resolve(e);
    const { value } = await $.state.get(VIEW);
    const { run, message } = value ?? INITIAL;

    if (!run) {
      return h(Box, { flexDirection: 'column', paddingX: 1 },
        h(Text, { dimColor: true }, message));
    }

    const done = run.tasks.filter(task => task.status === 'COMPLETED').length;
    return h(Box, { flexDirection: 'column', paddingX: 1, gap: 1 },
      h(Box, { flexDirection: 'column' },
        h(Text, { bold: true }, run.runId),
        h(Text, { dimColor: true }, `${run.planId} · ${ESTADO[run.status] ?? run.status}`)),
      h(Progress, {
        label: 'Completadas',
        value: done,
        max: run.tasks.length,
        valueText: `${done}/${run.tasks.length}`,
        color: 'success',
      }),
      h(Box, { flexDirection: 'column', overflowY: 'scroll', gap: 1 },
        ...run.tasks.map(task => h(Box, { key: task.id, flexDirection: 'column' },
          h(Box, { flexDirection: 'row', gap: 1 },
            h(Text, { color: tone(task.status) }, glyph(task.status)),
            h(Text, { bold: task.status === 'IN_PROGRESS' }, task.id),
            h(Text, { color: tone(task.status) }, ESTADO[task.status] ?? task.status),
            task.attempts > 1 ? h(Text, { dimColor: true }, `intento ${task.attempts}`) : null),
          h(Box, { flexDirection: 'column', paddingX: 2 },
            h(Text, { dimColor: true, wrap: 'truncate-end' }, task.skill),
            h(Text, { dimColor: true, wrap: 'truncate-end' },
              (task.dependsOn.length > 0 ? `tras ${task.dependsOn.join(', ')}` : 'sin dependencias') +
              (task.gateStatus !== 'PENDING' ? ` · gate ${task.gateStatus}` : '')))))));
  });
}
