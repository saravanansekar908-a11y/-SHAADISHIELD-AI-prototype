import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Search, UserCheck, CheckCircle2 } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'
import type { Guest } from '../../types'

export const AttendancePage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [feedback, setFeedback] = useState('')
  const [err, setErr] = useState('')

  const { data } = useQuery({
    queryKey: ['attendance', selectedEvent?.id, search],
    queryFn: () =>
      api.get<{ stats: any; guests: Guest[] }>(
        `/api/events/${selectedEvent!.id}/attendance?search=${encodeURIComponent(search)}`,
        'organizer',
      ),
    enabled: !!selectedEvent,
  })

  const handleCheckIn = async (guest: Guest) => {
    if (!selectedEvent) return
    setErr('')
    setFeedback('')
    try {
      const res = await api.post<{ message: string }>(
        `/api/events/${selectedEvent.id}/attendance/${guest.id}/check-in`,
        {},
        'organizer',
      )
      setFeedback(res.message)
      qc.invalidateQueries({ queryKey: ['attendance', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const stats = data?.stats || {}
  const guests = data?.guests || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Attendance Management</h1>
        <p className="text-sm text-slate-500">Reception desk check-in with duplicate prevention and live seat occupancy updates.</p>
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          {feedback}
        </div>
      )}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">{err}</div>}

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-slate-500">Invited</p>
          <p className="mt-1 text-2xl font-bold text-royal-900">{stats.invited_total ?? 0}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-blue-600">Confirmed Attendees</p>
          <p className="mt-1 text-2xl font-bold text-blue-700">{stats.confirmed_attendees ?? 0}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-emerald-600">Checked In</p>
          <p className="mt-1 text-2xl font-bold text-emerald-700">{stats.checked_in_attendees ?? 0}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-amber-600">Not Yet Arrived</p>
          <p className="mt-1 text-2xl font-bold text-amber-700">{stats.not_yet_arrived_attendees ?? 0}</p>
        </div>
      </div>

      <div className="card p-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input className="input-field pl-9" placeholder="Search guest by name or mobile number..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-ivory text-xs uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Guest</th>
                <th className="px-4 py-3.5">Mobile</th>
                <th className="px-4 py-3.5">Count</th>
                <th className="px-4 py-3.5">Table / Seats</th>
                <th className="px-4 py-3.5">Status</th>
                <th className="px-4 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {guests.map((g) => (
                <tr key={g.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-semibold text-royal-900">{g.full_name}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{g.mobile_number}</td>
                  <td className="px-4 py-3 font-semibold">{g.attendee_count}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{g.seating.table_number} ({g.seating.seat_numbers})</td>
                  <td className="px-4 py-3"><StatusBadge value={g.status} /></td>
                  <td className="px-4 py-3 text-right">
                    {g.status === 'CHECKED_IN' ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
                        <CheckCircle2 className="h-4 w-4" /> Checked In
                      </span>
                    ) : (
                      <button onClick={() => handleCheckIn(g)} className="btn-primary !px-3 !py-1.5 text-xs">
                        <UserCheck className="h-3.5 w-3.5" />
                        Check In
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
