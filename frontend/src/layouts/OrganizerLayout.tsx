import React, { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  CalendarHeart,
  QrCode,
  Users,
  Armchair,
  MessageSquareText,
  Mic,
  CloudRain,
  UserCheck,
  BarChart3,
  Settings,
  LogOut,
  Menu,
  X,
  Radio,
} from 'lucide-react'
import { Logo } from '../components/Logo'
import { useAuth } from '../context/AuthContext'

const NAV_ITEMS = [
  { to: '/organizer', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/organizer/events', label: 'Event Management', icon: CalendarHeart },
  { to: '/organizer/qr', label: 'QR Registration', icon: QrCode },
  { to: '/organizer/guests', label: 'Guest Management', icon: Users },
  { to: '/organizer/seats', label: 'Seat Allocation', icon: Armchair },
  { to: '/organizer/communications', label: 'Communication Center', icon: MessageSquareText },
  { to: '/organizer/voice', label: 'Voice Announcements', icon: Mic },
  { to: '/organizer/weather', label: 'Weather Alerts', icon: CloudRain },
  { to: '/organizer/attendance', label: 'Attendance Management', icon: UserCheck },
  { to: '/organizer/reports', label: 'Reports', icon: BarChart3 },
  { to: '/organizer/settings', label: 'Settings', icon: Settings },
]

export const OrganizerLayout: React.FC = () => {
  const { organizer, events, selectedEvent, selectEvent, logout, appMode } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="flex min-h-screen bg-ivory">
      {sidebarOpen && (
        <div className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-royal-900 text-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <Logo dark />
          <button className="lg:hidden text-indigo-200" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-gold-500/20 text-gold-400 ring-1 ring-gold-400/30'
                      : 'text-indigo-100/80 hover:bg-white/10 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="mb-3 rounded-xl bg-white/5 px-3 py-2.5">
            <p className="truncate text-sm font-semibold text-white">{organizer?.full_name}</p>
            <p className="truncate text-xs text-indigo-200/80">{organizer?.email}</p>
            <p className="mt-1 inline-flex items-center gap-1 rounded bg-gold-400/20 px-1.5 py-0.5 text-[10px] font-semibold text-gold-400">
              {appMode === 'AWS' ? 'AWS MODE' : 'LOCAL DEMO MODE'}
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 px-3 py-2 text-xs font-semibold text-indigo-100 transition hover:bg-white/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <span className="hidden text-xs font-semibold uppercase tracking-wider text-slate-400 sm:inline">
                Active Event
              </span>
              <select
                value={selectedEvent?.id ?? ''}
                onChange={(e) => selectEvent(Number(e.target.value))}
                className="rounded-xl border border-slate-200 bg-ivory px-3 py-1.5 text-sm font-semibold text-royal-900 focus:border-royal-700 focus:outline-none"
              >
                {events.length === 0 && <option value="">No events yet</option>}
                {events.map((ev) => (
                  <option key={ev.id} value={ev.id}>
                    {ev.event_code} — {ev.event_name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {selectedEvent && (
              <div className="hidden items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 sm:inline-flex">
                <Radio className="h-3.5 w-3.5" />
                {selectedEvent.stats.online_guests} Live Guest{selectedEvent.stats.online_guests === 1 ? '' : 's'}
              </div>
            )}
            <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-800">
              {appMode === 'AWS' ? 'AWS' : 'Demo Mode'}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
