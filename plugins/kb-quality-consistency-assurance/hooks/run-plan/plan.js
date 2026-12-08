// Lectura de plan.yaml y plan-status.yaml de un run de qa-design.
// Parser por líneas para el formato que genera el orquestador: sin dependencias.
export const RUNS_DIR = '.comsatel/qa-design/runs';

const unquote = value => (value ?? '').trim().replace(/^['"]|['"]$/g, '');

// Las tareas van en la sección `tasks:` como `- id: T01` (columna 0), con sus
// campos a dos espacios: `skill`, `gate` y la lista `depends_on`.
export function parsePlan(text) {
  let planId = '';
  const tasks = [];
  let section = '';
  let current = null;
  let inDeps = false;

  for (const line of text.split(/\r?\n/)) {
    if (line.startsWith('- ')) {
      const item = /^- id:\s*(.+)$/.exec(line);
      if (section === 'tasks' && item) {
        current = { id: unquote(item[1]), skill: '', gate: '', dependsOn: [] };
        tasks.push(current);
        inDeps = false;
      }
      continue;
    }
    if (/^\S/.test(line)) {
      const colon = line.indexOf(':');
      section = colon === -1 ? '' : line.slice(0, colon);
      if (section === 'plan_id') planId = unquote(line.slice(colon + 1));
      current = null;
      inDeps = false;
      continue;
    }
    if (!current) continue;
    const field = /^ {2}([a-z_]+):\s*(.*)$/.exec(line);
    if (field) {
      inDeps = field[1] === 'depends_on';
      if (field[1] === 'skill') current.skill = unquote(field[2]);
      if (field[1] === 'gate') current.gate = unquote(field[2]);
      continue;
    }
    const dep = /^ {2}- (.+)$/.exec(line);
    if (dep && inDeps) current.dependsOn.push(unquote(dep[1]));
  }
  return { planId, tasks };
}

// Estado: `status:` de primer nivel y, bajo `tasks:`, un bloque por id con
// `status`, `gate_status` y `attempts` a cuatro espacios.
export function parseStatus(text) {
  let runStatus = '';
  const tasks = {};
  let inTasks = false;
  let key = '';

  for (const line of text.split(/\r?\n/)) {
    if (/^\S/.test(line)) {
      inTasks = line === 'tasks:';
      key = '';
      const top = /^status:\s*(.+)$/.exec(line);
      if (top && !runStatus) runStatus = unquote(top[1]);
      continue;
    }
    if (!inTasks) continue;
    const id = /^ {2}([A-Za-z0-9_-]+):\s*$/.exec(line);
    if (id?.[1]) {
      key = id[1];
      tasks[key] = { status: 'PENDING', gateStatus: 'PENDING', attempts: 0 };
      continue;
    }
    const field = /^ {4}(status|gate_status|attempts):\s*(.*)$/.exec(line);
    if (!field || !key) continue;
    const task = tasks[key];
    if (!task) continue;
    if (field[1] === 'status') task.status = unquote(field[2]);
    if (field[1] === 'gate_status') task.gateStatus = unquote(field[2]);
    if (field[1] === 'attempts') task.attempts = Number.parseInt(field[2] ?? '', 10) || 0;
  }
  return { runStatus, tasks };
}

// Une el plan (orden y dependencias) con su estado. Una tarea sin estado
// escrito aún se muestra como PENDING.
export function buildRun(runId, plan, status, updatedAt) {
  const tasks = plan.tasks.map(task => ({
    ...task,
    ...(status.tasks[task.id] ?? { status: 'PENDING', gateStatus: 'PENDING', attempts: 0 }),
  }));
  return { runId, planId: plan.planId, status: status.runStatus, tasks, updatedAt };
}
