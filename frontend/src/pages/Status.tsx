import { useEffect, useState } from 'react'
import { api, ComponentStatus, StatusOut } from '../api/client'

function statusColor(status: string) {
  switch (status) {
    case 'up':
      return 'bg-wopr-accent text-wopr-accent'
    case 'degraded':
      return 'bg-wopr-warn text-wopr-warn'
    case 'not_configured':
      return 'bg-wopr-subtext text-wopr-subtext'
    default:
      return 'bg-wopr-danger text-wopr-danger'
  }
}

function StatusCard({ label, component }: { label: string; component: ComponentStatus }) {
  const colorClasses = statusColor(component.status)
  const [dotColor] = colorClasses.split(' ')
  return (
    <div className="border border-wopr-border rounded-lg p-4 bg-wopr-panel">
      <div className="flex items-center justify-between mb-1">
        <span className="text-sm font-medium">{label}</span>
        <span className={`status-dot ${dotColor}`} />
      </div>
      <p className="text-xs font-mono uppercase text-wopr-subtext">{component.status.replace('_', ' ')}</p>
      {component.detail && <p className="text-xs text-wopr-subtext mt-1">{component.detail}</p>}
    </div>
  )
}

export default function Status() {
  const [status, setStatus] = useState<StatusOut | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const data = await api.getStatus()
      setStatus(data)
    } catch {
      setError('Could not reach the backend at /api/status.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 15000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-lg font-semibold">System Status</h1>
        <button
          onClick={load}
          className="text-sm px-3 py-1.5 rounded-lg bg-wopr-accent2/20 text-wopr-accent2"
        >
          Refresh
        </button>
      </div>

      {loading && <p className="text-wopr-subtext text-sm">Checking components…</p>}
      {error && <p className="text-wopr-danger text-sm">{error}</p>}

      {status && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <StatusCard label="Local LLM" component={status.llm} />
            <StatusCard label="MCP Server" component={status.mcp} />
            <StatusCard label="Weather API" component={status.weather_api} />
            <StatusCard label="Database" component={status.database} />
          </div>
          <p className="text-xs text-wopr-subtext font-mono mt-4">WOPR v{status.version}</p>
        </>
      )}
    </div>
  )
}
