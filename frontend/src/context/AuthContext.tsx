import React, { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { api, getToken, setToken } from '../services/api'
import type { Organizer, WeddingEvent } from '../types'

interface AuthContextValue {
  organizer: Organizer | null
  events: WeddingEvent[]
  selectedEvent: WeddingEvent | null
  selectedEventId: number | null
  loading: boolean
  appMode: string
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  selectEvent: (id: number) => void
  refreshEvents: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [organizer, setOrganizer] = useState<Organizer | null>(null)
  const [events, setEvents] = useState<WeddingEvent[]>([])
  const [selectedEventId, setSelectedEventId] = useState<number | null>(() => {
    const saved = localStorage.getItem('ss_selected_event')
    return saved ? Number(saved) : null
  })
  const [loading, setLoading] = useState(true)
  const [appMode, setAppMode] = useState('LOCAL_DEMO')

  const refreshEvents = useCallback(async () => {
    if (!getToken('organizer')) return
    const data = await api.get<{ events: WeddingEvent[] }>('/api/events', 'organizer')
    setEvents(data.events)
    setSelectedEventId((prev) => {
      if (prev && data.events.some((e) => e.id === prev)) return prev
      const next = data.events[0]?.id ?? null
      if (next) localStorage.setItem('ss_selected_event', String(next))
      return next
    })
  }, [])

  useEffect(() => {
    const init = async () => {
      const token = getToken('organizer')
      if (!token) {
        setLoading(false)
        return
      }
      try {
        const me = await api.get<{ organizer: Organizer; app_mode: string }>('/api/auth/me', 'organizer')
        setOrganizer(me.organizer)
        setAppMode(me.app_mode)
        await refreshEvents()
      } catch {
        setToken('organizer', null)
        setOrganizer(null)
      } finally {
        setLoading(false)
      }
    }
    init()
  }, [refreshEvents])

  const login = async (email: string, password: string) => {
    const data = await api.post<{ access_token: string; organizer: Organizer; app_mode: string }>(
      '/api/auth/login',
      { email, password },
      'none',
    )
    setToken('organizer', data.access_token)
    setOrganizer(data.organizer)
    setAppMode(data.app_mode)
    await refreshEvents()
  }

  const logout = () => {
    setToken('organizer', null)
    setOrganizer(null)
    setEvents([])
    setSelectedEventId(null)
    localStorage.removeItem('ss_selected_event')
  }

  const selectEvent = (id: number) => {
    setSelectedEventId(id)
    localStorage.setItem('ss_selected_event', String(id))
  }

  const selectedEvent = events.find((e) => e.id === selectedEventId) ?? events[0] ?? null

  return (
    <AuthContext.Provider
      value={{
        organizer,
        events,
        selectedEvent,
        selectedEventId: selectedEvent?.id ?? null,
        loading,
        appMode,
        login,
        logout,
        selectEvent,
        refreshEvents,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
