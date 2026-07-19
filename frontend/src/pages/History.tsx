import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ConversationOut } from '../api/client'

type SuccessFilter = 'all' | 'success' | 'failure'

export default function History() {
  const [items, setItems] = useState<ConversationOut[]>([])
  const [q, setQ] = useState('')
  const [filter, setFilter] = useState<SuccessFilter>('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const params: { q?: string; success?: boolean } = {}
      if (q) params.q = q
      if (filter === 'success') params.success = true
      if (filter === 'failure') params.success = false
      const data = await api.getHistory(params)
      setItems(data)
    } catch (err) {
      setError('Could not load history — is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter])

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-lg font-semibold mb-4">Conversation History</h1>

      <div className="flex gap-2 mb-4">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && load()}
          placeholder="Search questions & answers…"
          className="flex-1 bg-wopr-panel border border-wopr-border rounded-lg px-3 py-2 text-sm outline-none focus:border-wopr-accent2"
        />
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value as SuccessFilter)}
          className="bg-wopr-panel border border-wopr-border rounded-lg px-3 py-2 text-sm"
        >
          <option value="all">All</option>
          <option value="success">Success</option>
          <option value="failure">Failure</option>
        </select>
        <button
          onClick={load}
          className="px-3 py-2 rounded-lg bg-wopr-accent2/20 text-wopr-accent2 text-sm"
        >
          Search
        </button>
      </div>

      {loading && <p className="text-wopr-subtext text-sm">Loading…</p>}
      {error && <p className="text-wopr-danger text-sm">{error}</p>}

      <div className="space-y-2">
        {items.map((item) => (
          <Link
            key={item.id}
            to={`/audit/${item.id}`}
            className="block border border-wopr-border rounded-lg p-3 bg-wopr-panel hover:border-wopr-accent2 transition-colors"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-sm font-medium truncate">{item.question}</span>
              <span
                className={`text-[11px] font-mono px-2 py-0.5 rounded-full shrink-0 ${
                  item.success
                    ? 'bg-wopr-accent/10 text-wopr-accent'
                    : item.status === 'rejected'
                    ? 'bg-wopr-warn/10 text-wopr-warn'
                    : 'bg-wopr-danger/10 text-wopr-danger'
                }`}
              >
                {item.status}
              </span>
            </div>
            {item.answer && (
              <p className="text-xs text-wopr-subtext mt-1 line-clamp-2">{item.answer}</p>
            )}
            <div className="text-[11px] text-wopr-subtext font-mono mt-1.5 flex gap-3">
              <span>{new Date(item.timestamp).toLocaleString()}</span>
              {item.duration_ms !== null && <span>{Math.round(item.duration_ms)}ms</span>}
              {item.api_used && <span>via {item.api_used}</span>}
            </div>
          </Link>
        ))}
        {!loading && items.length === 0 && (
          <p className="text-wopr-subtext text-sm">No conversations yet.</p>
        )}
      </div>
    </div>
  )
}
