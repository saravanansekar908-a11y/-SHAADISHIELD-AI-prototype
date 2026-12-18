import React, { useState } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { CalendarDays, MapPin, Users, CheckCircle2, ArrowRight, ShieldCheck } from 'lucide-react'
import { api, setToken } from '../../services/api'
import { Logo } from '../../components/Logo'

export const GuestRegisterPage: React.FC = () => {
  const { qrToken } = useParams<{ qrToken: string }>()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [mobile, setMobile] = useState('')
  const [attendeeCount, setAttendeeCount] = useState(2)
  const [familyDetails, setFamilyDetails] = useState('')
  const [preferredLanguage, setPreferredLanguage] = useState('en')
  const [confirmed, setConfirmed] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [err, setErr] = useState('')
  const [result, setResult] = useState<any>(null)

  const { data, isLoading, error } = useQuery({
    queryKey: ['public-event', qrToken],
    queryFn: () => api.get<{ event: any }>(`/api/events/public/by-qr/${qrToken}`, 'none'),
    enabled: !!qrToken,
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!qrToken) return
    setErr('')
    setSubmitting(true)
    try {
      const res = await api.post<any>(
        `/api/public/register/${qrToken}`,
        {
          full_name: fullName,
          mobile_number: mobile,
          attendee_count: attendeeCount,
          family_details: familyDetails,
          preferred_language: preferredLanguage,
          confirmed,
        },
        'none',
      )
      setToken('guest', res.access_token)
      setResult(res)
    } catch (e: any) {
      setErr(e.message || 'Registration failed')
    } finally {
      setSubmitting(false)
    }
  }

  if (isLoading) {
    return <div className="flex min-h-screen items-center justify-center bg-ivory text-sm text-slate-500">Loading event details...</div>
  }
  if (error || !data?.event) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-ivory px-4 text-center">
        <Logo />
        <div className="card mt-6 max-w-md p-8">
          <h1 className="text-xl font-bold text-royal-900">Invalid Event QR Code</h1>
          <p className="mt-2 text-sm text-slate-500">This registration link is invalid or has expired.</p>
          <Link to="/" className="btn-primary mt-5">Return Home</Link>
        </div>
      </div>
    )
  }

  const ev = data.event

  if (result) {
    const g = result.guest
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-ivory px-4 py-10">
        <div className="card w-full max-w-lg p-8 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
            <CheckCircle2 className="h-8 w-8" />
          </div>
          <h1 className="mt-4 font-display text-2xl font-bold text-royal-900">Registration Confirmed!</h1>
          <p className="mt-1 text-sm text-slate-600">Welcome, <strong>{g.full_name}</strong>. We have reserved your seats automatically.</p>

          <div className="mt-6 rounded-2xl border border-gold-400/40 bg-gold-50 p-5 text-left">
            <p className="text-xs font-semibold uppercase tracking-wider text-gold-600">Your Automatic Seat Allocation</p>
            <p className="mt-1 text-lg font-bold text-royal-900">{g.seating.table_number}</p>
            <p className="mt-0.5 text-sm text-slate-700">Seats: <strong>{g.seating.seat_numbers}</strong></p>
            <div className="mt-3 space-y-1">
              {g.seating.seats_detail.map((s: any) => (
                <div key={s.assignment_id} className="flex items-center justify-between rounded-lg bg-white px-3 py-1.5 text-xs">
                  <span className="font-semibold text-royal-900">{s.seat_code}</span>
                  <span className="text-slate-600">{s.occupant_name}</span>
                </div>
              ))}
            </div>
          </div>

          <button onClick={() => navigate('/guest')} className="btn-primary mt-6 w-full !py-3">
            Open My Guest Dashboard
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-ivory px-4 py-8">
      <div className="mx-auto max-w-2xl">
        <div className="mb-6 flex items-center justify-between">
          <Logo />
          <Link to="/login" className="text-xs font-semibold text-royal-800 hover:underline">Organizer Login</Link>
        </div>

        <div className="mb-6 rounded-2xl bg-gradient-to-r from-royal-900 to-royal-800 p-6 text-white shadow-soft">
          <div className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-gold-400/20 px-2.5 py-0.5 text-[11px] font-semibold text-gold-400">
            <ShieldCheck className="h-3.5 w-3.5" />
            {ev.event_code} {ev.is_demo ? '• DEMO EVENT' : ''}
          </div>
          <h1 className="font-display text-2xl font-bold sm:text-3xl">{ev.event_name}</h1>
          <div className="mt-3 flex flex-wrap gap-4 text-xs text-indigo-100">
            <span className="inline-flex items-center gap-1.5"><CalendarDays className="h-3.5 w-3.5 text-gold-400" /> {ev.event_date} &bull; {ev.event_time}</span>
            <span className="inline-flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5 text-gold-400" /> {ev.venue_name}</span>
            <span className="inline-flex items-center gap-1.5"><Users className="h-3.5 w-3.5 text-gold-400" /> {ev.available_seats} seats available</span>
          </div>
        </div>

        <div className="card p-6 sm:p-8">
          <h2 className="text-lg font-bold text-royal-900">Guest Attendance Registration</h2>
          <p className="mt-1 text-xs text-slate-500">No password required. Confirm your attendance to receive instant individual seat allocation.</p>

          {err && <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{err}</div>}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="label-text">Full Name</label>
              <input required className="input-field" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="e.g., Arun Kumar" />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label-text">Mobile Number</label>
                <input required className="input-field" value={mobile} onChange={(e) => setMobile(e.target.value)} placeholder="10-digit mobile number" />
              </div>
              <div>
                <label className="label-text">Number of Attendees</label>
                <input required type="number" min={1} max={15} className="input-field" value={attendeeCount} onChange={(e) => setAttendeeCount(Number(e.target.value))} />
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label-text">Preferred Language</label>
                <select className="input-field" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)}>
                  <option value="en">English</option>
                  <option value="ta">Tamil (தமிழ்)</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                  <option value="te">Telugu (తెలుగు)</option>
                  <option value="kn">Kannada (ಕನ್ನಡ)</option>
                  <option value="ml">Malayalam (മലയാളം)</option>
                </select>
              </div>
              <div>
                <label className="label-text">Family / Group Details (Optional)</label>
                <input className="input-field" value={familyDetails} onChange={(e) => setFamilyDetails(e.target.value)} placeholder="e.g., Groom's family" />
              </div>
            </div>
            <label className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-ivory p-3 text-xs text-slate-700">
              <input type="checkbox" className="mt-0.5" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
              <span>I confirm that our group will attend this wedding event and request automatic seat allocation.</span>
            </label>
            <button type="submit" disabled={submitting} className="btn-gold w-full !py-3">
              {submitting ? 'Confirming & Allocating Seats...' : 'Confirm Registration'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
