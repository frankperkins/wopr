const BASE = '/api'

export interface ChatResponse {
  conversation_id: string
  run_id: string
  answer: string
  status: string
  duration_ms: number
  tool_called: string | null
}

export interface ConversationOut {
  id: string
  timestamp: string
  question: string
  answer: string | null
  duration_ms: number | null
  status: string
  api_used: string | null
  success: boolean | null
}

export interface AgentStepOut {
  id: string
  name: string
  status: string
  started: string
  completed: string | null
  step_metadata: string | null
}

export interface ToolInvocationOut {
  id: string
  tool_name: string
  request_json: string | null
  response_json: string | null
  execution_time_ms: number | null
  created_at: string
}

export interface ErrorLogOut {
  id: string
  exception: string
  stacktrace: string | null
  retry_attempt: number
  created_at: string
}

export interface AgentRunOut {
  id: string
  conversation_id: string
  started: string
  completed: string | null
  final_status: string
  steps: AgentStepOut[]
  tool_invocations: ToolInvocationOut[]
  errors: ErrorLogOut[]
}

export interface AuditDetail {
  conversation: ConversationOut
  runs: AgentRunOut[]
}

export interface MetricsOut {
  average_latency_ms: number
  success_rate: number
  failure_rate: number
  total_requests: number
}

export interface ComponentStatus {
  name: string
  status: string
  detail: string | null
}

export interface StatusOut {
  llm: ComponentStatus
  mcp: ComponentStatus
  weather_api: ComponentStatus
  database: ComponentStatus
  version: string
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json()
}

export const api = {
  sendChat: (message: string) =>
    request<ChatResponse>('/chat', { method: 'POST', body: JSON.stringify({ message }) }),

  getHistory: (params: { q?: string; success?: boolean; limit?: number } = {}) => {
    const search = new URLSearchParams()
    if (params.q) search.set('q', params.q)
    if (params.success !== undefined) search.set('success', String(params.success))
    if (params.limit) search.set('limit', String(params.limit))
    const qs = search.toString()
    return request<ConversationOut[]>(`/history${qs ? `?${qs}` : ''}`)
  },

  getAudit: (conversationId: string) => request<AuditDetail>(`/audit/${conversationId}`),

  getMetrics: () => request<MetricsOut>('/audit/metrics/summary'),

  getStatus: () => request<StatusOut>('/status'),
}
