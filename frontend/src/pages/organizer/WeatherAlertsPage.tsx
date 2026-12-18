import React, { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { CloudRain, Thermometer, Wind, Droplets, Send, CheckCircle2, ShieldAlert } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

export const WeatherAlertsPage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [condition, setCondition] = useState('Heavy Rain')
  const [tempC, setTempC] = useState('27')
  const [humidity, setHumidity] = useState('84')
  const [windKph, setWindKph] = useState('22')
  const [notes, setNotes] = useState('')
  const [alertMessage, setAlertMessage] = useState('')
  const [approved, setApproved] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [err, setErr] = useState('')

  const { data } = useQuery({
    queryKey: ['weather', selectedEvent?.id],
    queryFn: () => api.get<{ live_api_configured: boolean; weather: any; suggestions: string[] }>(`/api/events/${selectedEvent!.id}/weather`, 'organizer'),
    enabled: !!selectedEvent,
  })

  useEffect(() => {
    if (data?.suggestions?.[0] && !alertMessage) {
      setAlertMessage(data.suggestions[0])
    }
  }, [data, alertMessage])

  const handleSaveManual = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedEvent) return
    setErr('')
    setFeedback('')
    try {
      const res = await api.post<{ suggestions: string[] }>(
        `/api/events/${selectedEvent.id}/weather/manual`,
        {
          condition,
          temp_c: tempC ? Number(tempC) : null,
          humidity: humidity ? Number(humidity) : null,
          wind_kph: windKph ? Number(windKph) : null,
          notes,
        },
        'organizer',
      )
      setAlertMessage(res.suggestions[0] || '')
      setApproved(false)
      setFeedback('Weather reading saved. Review the suggested announcement and approve before broadcasting.')
      qc.invalidateQueries({ queryKey: ['weather', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const handleBroadcast = async () => {
    if (!selectedEvent || !approved) return
    setErr('')
    try {
      const res = await api.post<{ broadcast: { delivered_live: number; queued_offline: number } }>(
        `/api/events/${selectedEvent.id}/weather/broadcast`,
        {
          title: `Weather Alert: ${condition}`,
          message: alertMessage,
          condition,
          temp_c: tempC ? Number(tempC) : null,
          humidity: humidity ? Number(humidity) : null,
          wind_kph: windKph ? Number(windKph) : null,
          approved: true,
        },
        'organizer',
      )
      setFeedback(`Approved weather alert broadcast! (${res.broadcast.delivered_live} live, ${res.broadcast.queued_offline} queued).`)
      setApproved(false)
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const w = data?.weather

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Weather Alerts &amp; Intelligence</h1>
          <p className="text-sm text-slate-500">
            Weather suggestions never auto-send. Organizer approval is strictly required before alerting guests.
          </p>
        </div>
        <StatusBadge value={data?.live_api_configured ? 'CONFIRMED' : 'DEMO'} label={data?.live_api_configured ? 'LIVE WEATHER API' : 'MANUAL DEMO ENTRY'} />
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {feedback}
        </div>
      )}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{err}</div>}

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="card p-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500"><CloudRain className="h-3.5 w-3.5 text-sky-600" /> Condition</p>
          <p className="mt-1.5 text-lg font-bold text-royal-900">{w?.condition || 'Not recorded'}</p>
        </div>
        <div className="card p-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500"><Thermometer className="h-3.5 w-3.5 text-gold-600" /> Temperature</p>
          <p className="mt-1.5 text-lg font-bold text-royal-900">{w?.temp_c != null ? `${w.temp_c}°C` : '—'}</p>
        </div>
        <div className="card p-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500"><Droplets className="h-3.5 w-3.5 text-sky-600" /> Humidity</p>
          <p className="mt-1.5 text-lg font-bold text-royal-900">{w?.humidity != null ? `${w.humidity}%` : '—'}</p>
        </div>
        <div className="card p-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500"><Wind className="h-3.5 w-3.5 text-slate-600" /> Wind</p>
          <p className="mt-1.5 text-lg font-bold text-royal-900">{w?.wind_kph != null ? `${w.wind_kph} km/h` : '—'}</p>
        </div>
      </div>
      {w?.updated_at && (
        <p className="text-xs text-slate-500">
          Last updated: {new Date(w.updated_at).toLocaleString()} &bull; Source: <strong>{w.source}</strong>
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleSaveManual} className="card p-6 space-y-4">
          <h2 className="text-base font-semibold text-royal-900">Enter / Update Venue Weather (Manual Demo)</h2>
          <div>
            <label className="label-text">Weather Condition</label>
            <select className="input-field" value={condition} onChange={(e) => setCondition(e.target.value)}>
              <option>Heavy Rain</option>
              <option>Rain</option>
              <option>Thunderstorm</option>
              <option>High Temperature</option>
              <option>Strong Wind</option>
              <option>Cold Weather</option>
              <option>Clear</option>
            </select>
          </div>
          <div className="grid gap-3 grid-cols-3">
            <div>
              <label className="label-text">Temp (°C)</label>
              <input type="number" className="input-field" value={tempC} onChange={(e) => setTempC(e.target.value)} />
            </div>
            <div>
              <label className="label-text">Humidity (%)</label>
              <input type="number" className="input-field" value={humidity} onChange={(e) => setHumidity(e.target.value)} />
            </div>
            <div>
              <label className="label-text">Wind (km/h)</label>
              <input type="number" className="input-field" value={windKph} onChange={(e) => setWindKph(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="label-text">Notes</label>
            <input className="input-field" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g., Clouds gathering near outdoor lawn" />
          </div>
          <button type="submit" className="btn-primary w-full">Save Weather &amp; Generate Suggestion</button>
        </form>

        <div className="card p-6 space-y-4">
          <h2 className="text-base font-semibold text-royal-900">Suggested Announcement &amp; Approval</h2>
          <div className="space-y-2">
            {(data?.suggestions || []).map((s, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => setAlertMessage(s)}
                className="w-full rounded-xl border border-sky-200 bg-sky-50/70 p-3 text-left text-xs text-sky-900 transition hover:bg-sky-100"
              >
                {s}
              </button>
            ))}
          </div>
          <div>
            <label className="label-text">Broadcast Message</label>
            <textarea rows={3} className="input-field" value={alertMessage} onChange={(e) => setAlertMessage(e.target.value)} />
          </div>
          <label className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <input type="checkbox" className="mt-0.5" checked={approved} onChange={(e) => setApproved(e.target.checked)} />
            <span>
              <ShieldAlert className="mr-1 inline h-3.5 w-3.5" />
              I have reviewed this weather advisory and approve broadcasting it to all registered guests.
            </span>
          </label>
          <button onClick={handleBroadcast} disabled={!approved || !alertMessage.trim()} className="btn-gold w-full">
            <Send className="h-4 w-4" />
            Approve &amp; Broadcast Weather Alert
          </button>
        </div>
      </div>
    </div>
  )
}
