import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api, AuditDetail, MetricsOut } from '../api/client'

function JsonBlock({ label, json }: { label: string; json: string | null }) {
  const [open, setOpen] = useState(false)
  if (!json) return null
  let pretty = json
  try {
    pretty = JSON.stringify(JSON.parse(json), null, 2)
  } catch {
    // leave as-is
  }
  return (
    <div className="mt-1">
      <button
        onClick={() => setOpen((o) => !o)}
        className="text-[11px] font-mono text-wopr-accent2 hover:underline"
      >
        {open ? '▾' : '▸'} {label}
      </button>
      {open && (
        <pre className="mt-1 bg-black/30 border border-wopr-border rounded-md p-2 text-[11px] overflow-x-auto whitespace-pre-wrap">
          {pretty}
        </pre>
      )}
    </div>
  )
}

function StepStatusDot({ status }: { status: string }) {
  const color =
    status === 'completed' ? 'bg-wopr-accent' : status === 'failed' ? 'bg-wopr-danger' : 'bg-wopr-warn'
  return <span className={`status-dot ${color}`} />
}

export default function Audit() {
  const { conversationId } = useParams()
  const navigate = useNavigate()
  const [detail, setDetail] = useState<AuditDetail | null>(null)
  const [metrics, setMetrics] = useState<MetricsOut | null>(null)
  const [lookup, setLookup] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getMetrics().then(setMetrics).catch(() => {})
  }, [])

  useEffect(() => {
    if (!conversationId) {
      setDetail(null)
      return
    }
    setError(null)
    api
      .getAudit(conversationId)
      .then(setDetail)
      .catch(() => setError('Conversation not found.'))
  }, [conversationId])

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-lg font-semibold mb-4">Audit Trail</h1>

      {metrics && (
        <div className="grid grid-cols-4 gap-3 mb-6">
          <Metric label="Total Requests" value={metrics.total_requests.toString()} />
          <Metric label="Avg Latency" value={`${Math.round(metrics.average_latency_ms)}ms`} />
          <Metric label="Success Rate" value={`${Math.round(metrics.success_rate * 100)}%`} />
          <Metric label="Failure Rate" value={`${Math.round(metrics.failure_rate * 100)}%`} />
        </div>
      )}

      <div className="flex gap-2 mb-6">
        <input
          value={lookup}
          onChange={(e) => setLookup(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && navigate(`/audit/${lookup.trim()}`)}
          placeholder="Paste a conversation ID to inspect its trace…"
          className="flex-1 bg-wopr-panel border border-wopr-border rounded-lg px-3 py-2 text-sm outline-none focus:border-wopr-accent2 font-mono"
        />
        <button
          onClick={() => lookup.trim() && navigate(`/audit/${lookup.trim()}`)}
          className="px-3 py-2 rounded-lg bg-wopr-accent2/20 text-wopr-accent2 text-sm"
        >
          Load
        </button>
      </div>

      {error && <p className="text-wopr-danger text-sm">{error}</p>}

      {!conversationId && !error && (
        <p className="text-wopr-subtext text-sm">
          Pick a conversation from{' '}
          <a href="/history" className="text-wopr-accent2 hover:underline">
            History
          </a>{' '}
          or paste an ID above to view its full execution trace.
        </p>
      )}

      {detail && (
        <div className="space-y-6">
          <div className="border border-wopr-border rounded-lg p-4 bg-wopr-panel">
            <p className="text-sm font-medium">{detail.conversation.question}</p>
            <p className="text-sm text-wopr-subtext mt-1">{detail.conversation.answer}</p>
          </div>

          {detail.runs.map((run) => (
            <div key={run.id} className="border border-wopr-border rounded-lg p-4 bg-wopr-panel">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-mono text-wopr-subtext">run {run.id.slice(0, 8)}</span>
                <span
                  className={`text-[11px] font-mono px-2 py-0.5 rounded-full ${
                    run.final_status === 'completed'
                      ? 'bg-wopr-accent/10 text-wopr-accent'
                      : 'bg-wopr-danger/10 text-wopr-danger'
                  }`}
                >
                  {run.final_status}
                </span>
              </div>

              <h3 className="text-xs uppercase tracking-wide text-wopr-subtext mb-2">Steps</h3>
              <ol className="space-y-2 mb-4">
                {run.steps.map((step) => (
                  <li key={step.id} className="flex items-start gap-2">
                    <StepStatusDot status={step.status} />
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <span className="text-sm">{step.name}</span>
                        {step.completed && (
                          <span className="text-[11px] text-wopr-subtext font-mono">
                            {(
                              (new Date(step.completed).getTime() - new Date(step.started).getTime())
                            ).toFixed(0)}
                            ms
                          </span>
                        )}
                      </div>
                      <JsonBlock label="metadata" json={step.step_metadata} />
                    </div>
                  </li>
                ))}
              </ol>

              {run.tool_invocations.length > 0 && (
                <>
                  <h3 className="text-xs uppercase tracking-wide text-wopr-subtext mb-2">Tool Calls</h3>
                  <div className="space-y-3 mb-4">
                    {run.tool_invocations.map((tool) => (
                      <div key={tool.id} className="bg-black/20 rounded-md p-2">
                        <div className="flex items-center justify-between text-sm">
                          <span>{tool.tool_name}</span>
                          <span className="text-[11px] text-wopr-subtext font-mono">
                            {tool.execution_time_ms?.toFixed(0)}ms
                          </span>
                        </div>
                        <JsonBlock label="request" json={tool.request_json} />
                        <JsonBlock label="response" json={tool.response_json} />
                      </div>
                    ))}
                  </div>
                </>
              )}

              {run.errors.length > 0 && (
                <>
                  <h3 className="text-xs uppercase tracking-wide text-wopr-danger mb-2">Errors</h3>
                  <div className="space-y-2">
                    {run.errors.map((err) => (
                      <div key={err.id} className="bg-wopr-danger/10 border border-wopr-danger/30 rounded-md p-2">
                        <p className="text-sm text-wopr-danger">
                          {err.exception} (attempt {err.retry_attempt})
                        </p>
                        <JsonBlock label="stacktrace" json={err.stacktrace ? JSON.stringify(err.stacktrace) : null} />
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-wopr-border rounded-lg p-3 bg-wopr-panel text-center">
      <p className="text-lg font-mono text-wopr-accent">{value}</p>
      <p className="text-[11px] text-wopr-subtext mt-0.5">{label}</p>
    </div>
  )
}
