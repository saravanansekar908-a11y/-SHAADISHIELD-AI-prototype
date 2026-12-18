import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowRightLeft, History } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { Modal } from '../../components/Modal'
import { StatusBadge } from '../../components/StatusBadge'
import type { SeatLayoutSeat, SeatLayoutTable } from '../../types'

export const SeatAllocationPage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [selectedSeat, setSelectedSeat] = useState<SeatLayoutSeat | null>(null)
  const [targetSeatId, setTargetSeatId] = useState('')
  const [reason, setReason] = useState('Manual reassignment by organizer')
  const [showHistory, setShowHistory] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const { data } = useQuery({
    queryKey: ['seat-layout', selectedEvent?.id],
    queryFn: () =>
      api.get<{ summary: any; tables: SeatLayoutTable[] }>(
        `/api/events/${selectedEvent!.id}/seats/layout`,
        'organizer',
      ),
    enabled: !!selectedEvent,
  })

  const { data: historyData } = useQuery({
    queryKey: ['seat-history', selectedEvent?.id],
    queryFn: () => api.get<{ history: any[] }>(`/api/events/${selectedEvent!.id}/seats/history`, 'organizer'),
    enabled: !!selectedEvent && showHistory,
  })

  const tables = data?.tables || []
  const summary = data?.summary || { total_seats: 0, available_seats: 0, reserved_seats: 0, occupied_seats: 0, occupancy_pct: 0 }
  const availableSeats = tables.flatMap((t) => t.seats.filter((s) => s.status === 'AVAILABLE'))

  const handleReassign = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedEvent || !selectedSeat?.assignment_id || !targetSeatId) return
    setErr('')
    try {
      const res = await api.post<{ message: string }>(
        `/api/events/${selectedEvent.id}/seats/reassign`,
        { assignment_id: selectedSeat.assignment_id, target_seat_id: Number(targetSeatId), reason },
        'organizer',
      )
      setMsg(res.message)
      setSelectedSeat(null)
      setTargetSeatId('')
      qc.invalidateQueries({ queryKey: ['seat-layout', selectedEvent.id] })
      qc.invalidateQueries({ queryKey: ['seat-history', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Visual Seat Allocation</h1>
          <p className="text-sm text-slate-500">Live hall map showing individual seats, occupancy percentages, and manual reassignment.</p>
        </div>
        <button onClick={() => setShowHistory(true)} className="btn-secondary">
          <History className="h-4 w-4" />
          Allocation History
        </button>
      </div>

      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">{msg}</div>}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">{err}</div>}

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-slate-500">Total Seats</p>
          <p className="mt-1 text-2xl font-bold text-royal-900">{summary.total_seats}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-emerald-600">Available</p>
          <p className="mt-1 text-2xl font-bold text-emerald-700">{summary.available_seats}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-gold-600">Reserved</p>
          <p className="mt-1 text-2xl font-bold text-gold-600">{summary.reserved_seats}</p>
        </div>
        <div className="card p-4">
          <p className="text-xs font-semibold uppercase text-royal-700">Occupied ({summary.occupancy_pct}%)</p>
          <p className="mt-1 text-2xl font-bold text-royal-900">{summary.occupied_seats}</p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-xs font-medium text-slate-600">
        <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded border border-emerald-300 bg-emerald-100" /> Available</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded border border-gold-400 bg-gold-100" /> Reserved (Confirmed)</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded bg-royal-900" /> Occupied (Checked In)</span>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {tables.map((t) => (
          <div key={t.id} className="card p-5">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-royal-900">{t.table_label}</h3>
                <p className="text-xs text-slate-500">{t.zone} &bull; {t.available} free / {t.capacity} seats</p>
              </div>
              <span className="rounded-full bg-ivory px-2.5 py-1 text-xs font-bold text-royal-900">{t.occupancy_pct}%</span>
            </div>
            <div className="grid grid-cols-5 gap-2">
              {t.seats.map((s) => {
                const seatCls =
                  s.status === 'AVAILABLE'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                    : s.status === 'RESERVED'
                    ? 'border-gold-400/60 bg-gold-50 text-gold-600 hover:bg-gold-100'
                    : 'border-royal-900 bg-royal-900 text-white hover:bg-royal-800'
                return (
                  <button
                    key={s.id}
                    onClick={() => {
                      if (s.status !== 'AVAILABLE') {
                        setSelectedSeat(s)
                        setErr('')
                      }
                    }}
                    title={s.occupant_name ? `${s.seat_code}: ${s.occupant_name} (${s.status})` : `${s.seat_code}: Available`}
                    className={`rounded-lg border p-2 text-center text-[11px] font-semibold transition ${seatCls}`}
                  >
                    <div>S{String(s.seat_number).padStart(2, '0')}</div>
                    <div className="truncate text-[9px] font-normal opacity-80">
                      {s.occupant_name ? s.occupant_name.split(' ')[0] : 'Free'}
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        ))}
      </div>

      <Modal open={!!selectedSeat} title={`Manage Seat ${selectedSeat?.seat_code}`} onClose={() => setSelectedSeat(null)}>
        {selectedSeat && (
          <form onSubmit={handleReassign} className="space-y-4">
            <div className="rounded-xl bg-ivory p-4 text-sm">
              <p><strong>Occupant:</strong> {selectedSeat.occupant_name}</p>
              <p><strong>Household:</strong> {selectedSeat.guest_name}</p>
              <p className="mt-1"><StatusBadge value={selectedSeat.status} /></p>
            </div>
            <div>
              <label className="label-text">Reassign to Available Seat</label>
              <select required className="input-field" value={targetSeatId} onChange={(e) => setTargetSeatId(e.target.value)}>
                <option value="">Select target seat...</option>
                {availableSeats.map((s) => (
                  <option key={s.id} value={s.id}>{s.seat_code}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Reason</label>
              <input className="input-field" value={reason} onChange={(e) => setReason(e.target.value)} />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setSelectedSeat(null)} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">
                <ArrowRightLeft className="h-4 w-4" />
                Reassign Seat
              </button>
            </div>
          </form>
        )}
      </Modal>

      <Modal open={showHistory} title="Seat Allocation History" onClose={() => setShowHistory(false)} maxWidth="max-w-3xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-100 bg-ivory text-slate-500">
              <tr>
                <th className="px-3 py-2">Seat</th>
                <th className="px-3 py-2">Occupant</th>
                <th className="px-3 py-2">Mode</th>
                <th className="px-3 py-2">Active</th>
                <th className="px-3 py-2">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(historyData?.history || []).map((h) => (
                <tr key={h.id}>
                  <td className="px-3 py-2 font-semibold text-royal-900">{h.seat_code}</td>
                  <td className="px-3 py-2">{h.occupant_name}</td>
                  <td className="px-3 py-2">{h.assigned_by}</td>
                  <td className="px-3 py-2">{h.is_active ? <StatusBadge value="CONFIRMED" label="ACTIVE" /> : <StatusBadge value="CANCELLED" label="RELEASED" />}</td>
                  <td className="px-3 py-2 text-slate-500">{h.notes || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </div>
  )
}
