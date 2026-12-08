// Contrato del módulo run-plan (kb-quality-consistency-assurance): valor que se guarda en $.state.

export type RunPlanTask = {
  id: string
  skill: string
  gate: string
  dependsOn: string[]
  status: string
  gateStatus: string
  attempts: number
}

export type RunPlanRun = {
  runId: string
  planId: string
  status: string
  tasks: RunPlanTask[]
  /** mtime de plan-status.yaml, en ms: sirve para elegir el run más reciente. */
  updatedAt: number
}

export type RunPlanView = {
  /** Run elegido con /run-plan <id>; null = el run en curso más reciente. */
  selected: string | null
  run: RunPlanRun | null
  message: string
}

declare module 'claude-code' {
  interface PluginState {
    'kb-quality-consistency-assurance': { runPlanView: RunPlanView }
  }
}
