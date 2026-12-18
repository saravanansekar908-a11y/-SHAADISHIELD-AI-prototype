import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Search, UserPlus, Ban, Eye } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'
import { Modal } from '../../components/Modal'
import type { Guest } from '../../types'

export const GuestsPage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedGuest, setSelectedGuest] = useState<Guest | null>(null)
  const [inviteOpen, setInviteOpen] = useState(false)
  const [invForm, setInvForm] = useState({ invitee_name: '', mobile_number: '', expected_attendees: 2 })
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['guests', selectedEvent?.id, search, statusFilter],
    queryFn: () =>
      api.get<{ guests: Guest[] }>(
        `/api/events/${selectedEvent!.id}/guests?search=${encodeURIComponent(search)}&status_filter=${statusFilter}`,
        'organizer',
      ),
    enabled: !!selectedEvent,
  })

  const handleCancelGuest = async (g: Guest) => {
    if (!selectedEvent) return
    setErr('')
    try {
      const res = await api.post<{ message: string; released_seats: number }>(
        `/api/events/${selectedEvent.id}/guests/${g.id}/cancel`,
        {},
        'organizer',
      )
      setMsg(`${res.message} (${res.released_seats} seat(s) returned to pool).`)
      qc.invalidateQueries({ queryKey: ['guests', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const handleCreateInvite = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedEvent) return
    setErr('')
    try {
      await api.post(`/api/events/${selectedEvent.id}/invitations`, invForm, 'organizer')
      setMsg(`Invitation added for ${invForm.invitee_name}.`)
      setInviteOpen(false)
      setInvForm({ invitee_name: '', mobile_number: '', expected_attendees: 2 })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const guests = data?.guests || []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Guest Management</h1>
          <p className="text-sm text-slate-500">View registered households, assigned individual seats, and manage cancellations.</p>
        </div>
        <button onClick={() => setInviteOpen(true)} className="btn-primary">
          <UserPlus className="h-4 w-4" />
          Add Invitation
        </button>
      </div>

      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">{msg}</div>}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">{err}</div>}

      <div className="card p-4">
        <div className="flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input className="input-field pl-9" placeholder="Search by guest name or mobile..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <select className="input-field !w-48" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="CONFIRMED">Confirmed</option>
            <option value="CHECKED_IN">Checked In</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-ivory text-xs uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Guest</th>
                <th className="px-4 py-3.5">Mobile</th>
                <th className="px-4 py-3.5">Attendees</th>
                <th className="px-4 py-3.5">Table &amp; Seats</th>
                <th className="px-4 py-3.5">Language</th>
                <th className="px-4 py-3.5">Status</th>
                <th className="px-4 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading && (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">Loading guests...</td></tr>
              )}
              {!isLoading && guests.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">No guests match your filter.</td></tr>
              )}
              {guests.map((g) => (
                <tr key={g.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3.5">
                    <div className="font-semibold text-royal-900">{g.full_name}</div>
                    {g.family_details && <div className="text-xs text-slate-500">{g.family_details}</div>}
                  </td>
                  <td className="px-4 py-3.5 font-mono text-xs text-slate-600">{g.mobile_number}</td>
                  <td className="px-4 py-3.5 font-semibold text-slate-800">{g.attendee_count}</td>
                  <td className="px-4 py-3.5">
                    <div className="text-xs font-semibold text-royal-900">{g.seating.table_number}</div>
                    <div className="text-[11px] text-slate-500">{g.seating.seat_numbers}</div>
                  </td>
                  <td className="px-4 py-3.5 uppercase text-xs font-semibold text-slate-600">{g.preferred_language}</td>
                  <td className="px-4 py-3.5"><StatusBadge value={g.status} /></td>
                  <td className="px-4 py-3.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button onClick={() => setSelectedGuest(g)} className="btn-secondary !p-1.5" title="View details">
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      {g.status !== 'CANCELLED' && (
                        <button onClick={() => handleCancelGuest(g)} className="btn-danger !p-1.5" title="Cancel & release seats">
                          <Ban className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={!!selectedGuest} title="Guest Details & Individual Seats" onClose={() => setSelectedGuest(null)}>
        {selectedGuest && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="text-lg font-bold text-royal-900">{selectedGuest.full_name}</h4>
                <p className="text-xs text-slate-500">{selectedGuest.mobile_number} &bull; Language: {selectedGuest.preferred_language.toUpperCase()}</p>
              </div>
              <StatusBadge value={selectedGuest.status} />
            </div>
            <div className="rounded-xl bg-ivory p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Assigned Individual Seats</p>
              <div className="mt-2 space-y-1.5">
                {selectedGuest.seating.seats_detail.length === 0 ? (
                  <p className="text-sm text-slate-500">No active seat assignments.</p>
                ) : (
                  selectedGuest.seating.seats_detail.map((s) => (
                    <div key={s.assignment_id} className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs shadow-sm">
                      <span className="font-semibold text-royal-900">{s.seat_code} ({s.table_label})</span>
                      <span className="text-slate-600">{s.occupant_name}</span>
                      <StatusBadge value={s.seat_status} />
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={inviteOpen} title="Add Invitation Record" onClose={() => setInviteOpen(false)}>
        <form onSubmit={handleCreateInvite} className="space-y-4">
          <div>
            <label className="label-text">Invitee Name</label>
            <input required className="input-field" value={invForm.invitee_name} onChange={(e) => setInvForm({ ...invForm, invitee_name: e.target.value })} />
          </div>
          <div>
            <label className="label-text">Mobile Number</label>
            <input required className="input-field" value={invForm.mobile_number} onChange={(e) => setInvForm({ ...invForm, mobile_number: e.target.value })} />
          </div>
          <div>
            <label className="label-text">Expected Attendees</label>
            <input required type="number" min={1} max={20} className="input-field" value={invForm.expected_attendees} onChange={(e) => setInvForm({ ...invForm, expected_attendees: Number(e.target.value) })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setInviteOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Save Invitation</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
