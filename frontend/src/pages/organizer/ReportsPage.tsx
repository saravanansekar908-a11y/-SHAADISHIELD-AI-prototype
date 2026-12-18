import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'

const COLORS = ['#1E1B4B', '#C99A2E', '#059669', '#0284C7', '#E11D48']

export const ReportsPage: React.FC = () => {
  const { selectedEvent } = useAuth()
  const { data } = useQuery({
    queryKey: ['reports', selectedEvent?.id],
    queryFn: () => api.get<any>(`/api/events/${selectedEvent!.id}/reports`, 'organizer'),
    enabled: !!selectedEvent,
  })

  if (!data) return <div className="card p-8 text-center text-sm text-slate-500">Loading reports...</div>

  const seatChartData = [
    { name: 'Available', count: data.seating.available },
    { name: 'Reserved', count: data.seating.reserved },
    { name: 'Occupied', count: data.seating.occupied },
  ]

  const langChartData = Object.entries(data.guests_by_language || {}).map(([code, count]) => ({
    name: code.toUpperCase(),
    count,
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Reports &amp; Audit Logs</h1>
        <p className="text-sm text-slate-500">Real-time database metrics for {data.event_name} ({data.event_code}).</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6">
          <h2 className="mb-4 text-base font-semibold text-royal-900">Seat Allocation Breakdown</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={seatChartData}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                  {seatChartData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="mb-4 text-base font-semibold text-royal-900">Guest Language Preferences</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={langChartData}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#C99A2E" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="mb-3 text-base font-semibold text-royal-900">Recent Audit Log</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-100 bg-ivory text-slate-500">
              <tr>
                <th className="px-3 py-2">Time</th>
                <th className="px-3 py-2">Actor</th>
                <th className="px-3 py-2">Action</th>
                <th className="px-3 py-2">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data.audit_logs || []).map((l: any) => (
                <tr key={l.id}>
                  <td className="px-3 py-2 text-slate-500">{l.created_at ? new Date(l.created_at).toLocaleString() : ''}</td>
                  <td className="px-3 py-2 font-semibold text-royal-900">{l.actor_role} ({l.actor_id})</td>
                  <td className="px-3 py-2 font-mono">{l.action}</td>
                  <td className="px-3 py-2 text-slate-500">{JSON.stringify(l.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
