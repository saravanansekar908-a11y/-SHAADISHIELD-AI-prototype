import React from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Home, Armchair, Bell, Mic, CalendarClock, User, LogOut } from 'lucide-react'
import { Logo } from '../components/Logo'
import { setToken } from '../services/api'

const GUEST_NAV = [
  { to: '/guest', label: 'Home', icon: Home, end: true },
  { to: '/guest/seats', label: 'My Seats', icon: Armchair },
  { to: '/guest/announcements', label: 'Announcements', icon: Bell },
  { to: '/guest/voice', label: 'Voice Messages', icon: Mic },
  { to: '/guest/schedule', label: 'Event Schedule', icon: CalendarClock },
  { to: '/guest/profile', label: 'Profile', icon: User },
]

export const GuestLayout: React.FC = () => {
  const navigate = useNavigate()

  const handleExit = () => {
    setToken('guest', null)
    navigate('/')
  }

  return (
    <div className="min-h-screen bg-ivory pb-20 lg:pb-8">
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4">
          <Logo />
          <nav className="hidden items-center gap-1 lg:flex">
            {GUEST_NAV.map((item) => {
              const Icon = item.icon
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                      isActive ? 'bg-royal-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                    }`
                  }
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </NavLink>
              )
            })}
          </nav>
          <button onClick={handleExit} className="btn-secondary !px-3 !py-1.5 text-xs">
            <LogOut className="h-3.5 w-3.5" />
            Exit
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-6">
        <Outlet />
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-slate-200 bg-white px-2 py-2 lg:hidden">
        {GUEST_NAV.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 rounded-lg px-2 py-1 text-[10px] font-semibold ${
                  isActive ? 'text-royal-900' : 'text-slate-400'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              <span>{item.label.split(' ')[0]}</span>
            </NavLink>
          )
        })}
      </nav>
    </div>
  )
}
