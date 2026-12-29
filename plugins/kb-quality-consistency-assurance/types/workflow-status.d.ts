// Contrato del módulo workflow-status (kb-quality-consistency-assurance): valor que se guarda en $.state.
// Los runs son STD-RUN-001 de cualquier plugin, en `.iap_kbm/<plugin>/runs/<run-id>/`.

export type RunPlanTaskStatus =
  | 'PENDING' | 'READY' | 'IN_PROGRESS' | 'IN_REVIEW' | 'DONE' | 'SKIPPED' | 'BLOCKED' | 'FAILED'

export type RunPlanGateStatus = 'PENDING' | 'PROPOSED' | 'APPROVED' | 'OMITTED' | 'REOPENED'

export type RunPlanTask = {
  id: string
  skill: string
  gate: string
  dependsOn: string[]
  requiresGates: string[]
  /** Estado almacenado, o READY si está derivado (dependencias y gates cumplidos). */
  status: RunPlanTaskStatus
  gateStatus: RunPlanGateStatus
  atRisk: boolean
  /** Primera ejecución de la tarea (ledger.yaml `first_started_at`), ISO 8601. */
  firstStartedAt: string | null
  /** Cierre de la tarea (ledger.yaml `finished_at`), ISO 8601. */
  finishedAt: string | null
  /** Número de ejecuciones (ledger.yaml `execution_count`). */
  executionCount: number | null
  /** Tokens de entrada + salida de la tarea (tasks/<id>/usage.yaml, medido por run_core al cerrar); null si no se ha medido. */
  tokensUsed: number | null
  /** Desglose de tokensUsed por modelo y esfuerzo (usage.yaml `by_model`). Vacío si no hay desglose. */
  tokensByModel: { model: string; effort: string; tokens: number }[]
}

export type RunPlanGate = {
  id: string
  title: string
  status: RunPlanGateStatus
}

export type RunPlanRun = {
  /** `<plugin>/<run-id>`: identificador único entre plugins. */
  key: string
  plugin: string
  runId: string
  /** `status` de run.yaml: IN_PROGRESS o CLOSED. */
  status: string
  createdAt: string | null
  planId: string
  tasks: RunPlanTask[]
  gates: RunPlanGate[]
  /** mtime de ledger.yaml (o run.yaml), en ms: sirve para elegir el run más reciente. */
  updatedAt: number
}

export type RunPlanView = {
  /** Run elegido con /workflow-status <plugin>/<run-id> o /workflow-status <run-id>; null = el run en curso más reciente. */
  selected: string | null
  run: RunPlanRun | null
  message: string
  /** Instante del último sondeo, en ms: el panel calcula con él la duración de las tareas en curso. */
  observedAt?: number
}

declare module 'claude-code' {
  interface PluginState {
    'kb-quality-consistency-assurance': { runPlanView: RunPlanView }
  }
}
