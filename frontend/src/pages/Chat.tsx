import { FormEvent, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

interface Message {
  role: 'user' | 'assistant'
  text: string
  status?: string
  durationMs?: number
  conversationId?: string
  toolCalled?: string | null
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: "Hi, I'm WOPR — ask me about the weather. E.g. \"Will it rain tomorrow in Barcelona?\"",
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const question = input.trim()
    if (!question || loading) return

    setMessages((prev) => [...prev, { role: 'user', text: question }])
    setInput('')
    setLoading(true)

    try {
      const res = await api.sendChat(question)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.answer,
          status: res.status,
          durationMs: res.duration_ms,
          conversationId: res.conversation_id,
          toolCalled: res.tool_called,
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: 'Something went wrong reaching the backend. Is it running on port 8000?',
          status: 'failed',
        },
      ])
    } finally {
      setLoading(false)
      setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 50)
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-140px)] max-w-2xl mx-auto">
      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`rounded-xl px-4 py-2.5 max-w-[85%] text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-wopr-accent2/20 text-wopr-text'
                  : 'bg-wopr-panel border border-wopr-border text-wopr-text'
              }`}
            >
              <p>{m.text}</p>
              {m.role === 'assistant' && m.status && (
                <div className="mt-1.5 flex items-center gap-2 text-[11px] text-wopr-subtext font-mono">
                  <span
                    className={`status-dot ${
                      m.status === 'completed'
                        ? 'bg-wopr-accent'
                        : m.status === 'rejected'
                        ? 'bg-wopr-warn'
                        : 'bg-wopr-danger'
                    }`}
                  />
                  <span>{m.status}</span>
                  {m.durationMs !== undefined && <span>· {Math.round(m.durationMs)}ms</span>}
                  {m.toolCalled && <span>· tool: {m.toolCalled}</span>}
                  {m.conversationId && (
                    <Link
                      to={`/audit/${m.conversationId}`}
                      className="ml-1 text-wopr-accent2 hover:underline"
                    >
                      view trace →
                    </Link>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="rounded-xl px-4 py-2.5 bg-wopr-panel border border-wopr-border text-wopr-subtext text-sm font-mono">
              thinking…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the weather…"
          className="flex-1 bg-wopr-panel border border-wopr-border rounded-lg px-4 py-2.5 text-sm outline-none focus:border-wopr-accent2 placeholder:text-wopr-subtext"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-4 py-2.5 rounded-lg bg-wopr-accent text-wopr-bg font-medium text-sm disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </div>
  )
}
