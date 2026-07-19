import { NavLink, Route, Routes } from 'react-router-dom'
import Chat from './pages/Chat'
import History from './pages/History'
import Audit from './pages/Audit'
import Status from './pages/Status'

const navItems = [
  { to: '/', label: 'Chat', end: true },
  { to: '/history', label: 'History' },
  { to: '/audit', label: 'Audit' },
  { to: '/status', label: 'Status' },
]

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-wopr-border bg-wopr-panel/60 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-wopr-accent font-mono font-bold tracking-widest text-sm">WOPR</span>
            <span className="text-wopr-subtext text-xs hidden sm:inline">
              Weather Operation Plan Response
            </span>
          </div>
          <nav className="flex gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-md text-sm transition-colors ${
                    isActive
                      ? 'bg-wopr-accent/10 text-wopr-accent'
                      : 'text-wopr-subtext hover:text-wopr-text hover:bg-white/5'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-6">
        <Routes>
          <Route path="/" element={<Chat />} />
          <Route path="/history" element={<History />} />
          <Route path="/audit" element={<Audit />} />
          <Route path="/audit/:conversationId" element={<Audit />} />
          <Route path="/status" element={<Status />} />
        </Routes>
      </main>
    </div>
  )
}
