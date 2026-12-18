import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { Armchair } from 'lucide-react'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

export const GuestSeatsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['guest-me'],
    queryFn: () => api.get<any>('/api/guest/me', 'guest'),
  })

  if (isLoading) return <div className="card p-8 text-center text-sm text-slate-500">Loading your seats...</div>
  const guest = data?.guest
  if (!guest) return null

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">My Assigned Seats</h1>
        <p className="text-sm text-slate-500">Individual seats automatically reserved for your group.</p>
      </div>

      <div className="card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Primary Guest</p>
            <h2 className="text-xl font-bold text-royal-900">{guest.full_name}</h2>
            <p className="text-xs text-slate-500">{guest.attendee_count} attendee(s) &bull; {guest.seating.table_number}</p>
          </div>
          <StatusBadge value={guest.status} />
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {guest.seating.seats_detail.map((s: any) => (
            <div key={s.assignment_id} className="flex items-center gap-4 rounded-xl border border-gold-400/40 bg-gold-50/70 p-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-royal-900 text-gold-400">
                <Armchair className="h-6 w-6" />
              </div>
              <div>
                <p className="text-sm font-bold text-royal-900">{s.seat_code}</p>
                <p className="text-xs text-slate-600">{s.table_label} &bull; {s.zone}</p>
                <p className="mt-0.5 text-xs font-semibold text-royal-800">{s.occupant_name}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
