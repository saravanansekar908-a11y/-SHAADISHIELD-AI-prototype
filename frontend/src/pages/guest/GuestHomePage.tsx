import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Armchair, Bell, CalendarDays, MapPin, Mic, Radio, ArrowRight } from 'lucide-react'
import { api, buildWsUrl, getToken } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

export const GuestHomePage: React.FC = () => {
  const qc = useQueryClient()
  const [liveConnected, setLiveConnected] = useState(false)
  const [liveAlert, setLiveAlert] = useState<string>('')

  const { data, isLoading, error } = useQuery({
    queryKey: ['guest-me'],
    queryFn: () => api.get<any>('/api/guest/me', 'guest'),
  })

  const { data: annData } = useQuery({
    queryKey: ['guest-announcements'],
    queryFn: () => api.get<{ announcements: any[] }>('/api/guest/announcements', 'guest'),
    enabled: !!data?.guest,
  })

  useEffect(() => {
    const eventId = data?.event?.id
    const token = getToken('guest')
    if (!eventId || !token) return

    let ws: WebSocket | null = null
    let closed = false
    const connect = () => {
      ws = new WebSocket(buildWsUrl(`/ws/guest/${eventId}?token=${encodeURIComponent(token)}`))
      ws.onopen = () => setLiveConnected(true)
      ws.onmessage = (ev) => {
        try {
          const payload = JSON.parse(ev.data)
          if (payload.type === 'NEW_ANNOUNCEMENT') {
            setLiveAlert(`New announcement: ${payload.announcement.title}`)
            qc.invalidateQueries({ queryKey: ['guest-announcements'] })
            qc.invalidateQueries({ queryKey: ['guest-me'] })
          }
        } catch {
          // ignore pong
        }
      }
      ws.onclose = () => {
        setLiveConnected(false)
        if (!closed) setTimeout(connect, 3000)
      }
    }
    connect()
    return () => {
      closed = true
      ws?.close()
    }
  }, [data?.event?.id, qc])

  if (isLoading) return <div className="card p-8 text-center text-sm text-slate-500">Loading your wedding pass...</div>
  if (error || !data?.guest) {
    return (
      <div className="card p-8 text-center">
        <p className="text-sm text-slate-600">Please register using your event QR link to access your Guest Dashboard.</p>
        <Link to="/register/demo-qr-evt1001-arun-priya" className="btn-primary mt-4">Open Demo QR Registration</Link>
      </div>
    )
  }

  const { guest, event, unread_count } = data
  const latest = (annData?.announcements || []).slice(0, 3)

  return (
    <div className="space-y-6">
      {liveAlert && (
        <div className="flex items-center justify-between rounded-xl border border-gold-400 bg-gold-50 px-4 py-3 text-sm font-semibold text-royal-900 shadow-sm">
          <span>🔔 {liveAlert}</span>
          <button onClick={() => setLiveAlert('')} className="text-xs text-slate-500">Dismiss</button>
        </div>
      )}

      <div className="rounded-2xl bg-gradient-to-r from-royal-900 to-royal-800 p-6 text-white shadow-soft">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="rounded-full bg-gold-400/20 px-3 py-0.5 text-[11px] font-semibold text-gold-400">
            {event.event_code} &bull; Welcome Pass
          </span>
          <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${liveConnected ? 'bg-emerald-500/20 text-emerald-300' : 'bg-white/10 text-indigo-200'}`}>
            <Radio className="h-3 w-3" />
            {liveConnected ? 'Live Updates Connected' : 'Reconnecting...'}
          </span>
        </div>
        <h1 className="mt-3 font-display text-2xl font-bold sm:text-3xl">Welcome, {guest.full_name}!</h1>
        <p className="mt-1 text-sm text-indigo-100">{event.event_name}</p>
        <div className="mt-3 flex flex-wrap gap-4 text-xs text-indigo-100/90">
          <span className="inline-flex items-center gap-1.5"><CalendarDays className="h-3.5 w-3.5 text-gold-400" /> {event.event_date} &bull; {event.event_time}</span>
          <span className="inline-flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5 text-gold-400" /> {event.venue_name}</span>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Registration Status</p>
          <div className="mt-2"><StatusBadge value={guest.status} /></div>
          <p className="mt-2 text-xs text-slate-500">{guest.attendee_count} attendee(s) registered</p>
        </div>
        <Link to="/guest/seats" className="card p-5 transition hover:border-gold-400">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-gold-600"><Armchair className="h-3.5 w-3.5" /> Assigned Table &amp; Seats</p>
          <p className="mt-2 text-lg font-bold text-royal-900">{guest.seating.table_number}</p>
          <p className="text-xs text-slate-500">{guest.seating.seat_numbers}</p>
        </Link>
        <Link to="/guest/announcements" className="card p-5 transition hover:border-gold-400">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-royal-700"><Bell className="h-3.5 w-3.5" /> Unread Updates</p>
          <p className="mt-2 text-2xl font-bold text-royal-900">{unread_count}</p>
          <p className="text-xs text-slate-500">Real-time organizer announcements</p>
        </Link>
      </div>

      <div className="card p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold text-royal-900">Latest Announcements</h2>
          <Link to="/guest/announcements" className="inline-flex items-center gap-1 text-xs font-semibold text-royal-800 hover:underline">
            View All <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="space-y-3">
          {latest.map((a) => (
            <div key={a.id} className="rounded-xl border border-slate-200/80 bg-ivory p-4">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-sm font-semibold text-royal-900">{a.title}</h3>
                <StatusBadge value={a.message_type} />
                {a.voice_message && <Mic className="h-3.5 w-3.5 text-purple-600" />}
              </div>
              <p className="mt-1 text-sm text-slate-700">{a.message}</p>
              <p className="mt-1 text-[11px] text-slate-400">{a.created_at ? new Date(a.created_at).toLocaleString() : ''}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
