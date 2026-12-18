import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { CalendarClock, MapPin } from 'lucide-react'
import { api } from '../../services/api'

export const GuestSchedulePage: React.FC = () => {
  const { data } = useQuery({
    queryKey: ['guest-me'],
    queryFn: () => api.get<any>('/api/guest/me', 'guest'),
  })

  const schedule = data?.event?.schedule || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Wedding Schedule</h1>
        <p className="text-sm text-slate-500">{data?.event?.event_name} &bull; {data?.event?.event_date}</p>
      </div>

      <div className="space-y-3">
        {schedule.map((item: any, idx: number) => (
          <div key={idx} className="card flex flex-col gap-3 p-5 sm:flex-row sm:items-center">
            <div className="flex items-center gap-2 rounded-xl bg-royal-50 px-3.5 py-2 text-xs font-bold text-royal-900 sm:w-32 sm:justify-center">
              <CalendarClock className="h-4 w-4 text-gold-600" />
              {item.time}
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-royal-900">{item.title}</h3>
              <p className="mt-0.5 text-sm text-slate-600">{item.description}</p>
              <p className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500">
                <MapPin className="h-3.5 w-3.5 text-gold-600" />
                {item.location}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
