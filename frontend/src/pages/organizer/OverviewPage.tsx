import React from 'react'
import { Link } from 'react-router-dom'
import {
  MailCheck,
  UserCheck,
  Users,
  CheckCircle2,
  Armchair,
  Megaphone,
  QrCode,
  Mic,
  CloudRain,
  ArrowRight,
  CalendarDays,
  MapPin,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { StatCard } from '../../components/StatCard'
import { StatusBadge } from '../../components/StatusBadge'

export const OverviewPage: React.FC = () => {
  const { selectedEvent } = useAuth()

  if (!selectedEvent) {
    return (
      <div className="card p-10 text-center">
        <h2 className="font-display text-2xl font-bold text-royal-900">Welcome to ShaadiShield AI</h2>
        <p className="mt-2 text-sm text-slate-500">Create your first wedding event to generate a QR code and manage guests.</p>
        <Link to="/organizer/events" className="btn-primary mt-5">
          Create Wedding Event
        </Link>
      </div>
    )
  }

  const s = selectedEvent.stats
  const occupancyPct = s.total_seats > 0 ? Math.round((s.allocated_seats / s.total_seats) * 100) : 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-2xl bg-gradient-to-r from-royal-900 to-royal-800 p-6 text-white shadow-soft sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-md bg-gold-400/20 px-2 py-0.5 font-mono text-xs font-semibold text-gold-400">
              {selectedEvent.event_code}
            </span>
            {selectedEvent.is_demo && <StatusBadge value="DEMO" label="DEMO DATA" />}
          </div>
          <h1 className="mt-2 font-display text-2xl font-bold sm:text-3xl">{selectedEvent.event_name}</h1>
          <div className="mt-2 flex flex-wrap gap-4 text-xs text-indigo-100/90">
            <span className="inline-flex items-center gap-1.5">
              <CalendarDays className="h-3.5 w-3.5 text-gold-400" />
              {selectedEvent.event_date} &bull; {selectedEvent.event_time}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-gold-400" />
              {selectedEvent.venue_name}
            </span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/organizer/qr" className="btn-gold !py-2 text-xs">
            <QrCode className="h-4 w-4" />
            View Event QR
          </Link>
          <Link
            to="/organizer/communications"
            className="inline-flex items-center gap-1.5 rounded-xl bg-white/10 px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/20"
          >
            <Megaphone className="h-4 w-4" />
            Broadcast Message
          </Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Invitations" value={s.total_invitations} subtitle="Invited households" icon={<MailCheck className="h-5 w-5" />} accent="royal" />
        <StatCard title="Confirmed Registrations" value={s.confirmed_registrations} subtitle="Groups confirmed via QR" icon={<UserCheck className="h-5 w-5" />} accent="sky" />
        <StatCard title="Registered Attendees" value={s.total_attendees} subtitle={`Out of ${s.total_seats} capacity`} icon={<Users className="h-5 w-5" />} accent="gold" />
        <StatCard title="Checked-In Attendees" value={s.checked_in_attendees} subtitle="Arrived at venue" icon={<CheckCircle2 className="h-5 w-5" />} accent="emerald" />
        <StatCard title="Allocated Seats" value={s.allocated_seats} subtitle={`${occupancyPct}% hall occupancy`} icon={<Armchair className="h-5 w-5" />} accent="royal" />
        <StatCard title="Available Seats" value={s.available_seats} subtitle={`${selectedEvent.num_tables} tables configured`} icon={<Armchair className="h-5 w-5" />} accent="emerald" />
        <StatCard title="Total Announcements" value={s.total_announcements} subtitle="Text, welcome, voice & weather" icon={<Megaphone className="h-5 w-5" />} accent="gold" />
        <StatCard title="Live Connected Guests" value={s.online_guests} subtitle="Active WebSocket sessions" icon={<Users className="h-5 w-5" />} accent="sky" />
      </div>

      <div className="card p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-royal-900">Hall Occupancy Progress</h2>
            <p className="text-xs text-slate-500">
              {s.allocated_seats} allocated / {s.total_seats} total seats ({s.available_seats} remaining)
            </p>
          </div>
          <span className="text-xl font-bold text-royal-900">{occupancyPct}%</span>
        </div>
        <div className="mt-3 h-3 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-gradient-to-r from-royal-900 via-royal-700 to-gold-500 transition-all duration-500"
            style={{ width: `${occupancyPct}%` }}
          />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { to: '/organizer/seats', title: 'Visual Seat Map', desc: 'Inspect tables & reassign seats', icon: Armchair },
          { to: '/organizer/voice', title: 'Voice Broadcast', desc: 'Record & share audio announcements', icon: Mic },
          { to: '/organizer/weather', title: 'Weather Alerts', desc: 'Draft & approve safety updates', icon: CloudRain },
          { to: '/organizer/attendance', title: 'Reception Check-In', desc: 'Check in arriving guests fast', icon: CheckCircle2 },
        ].map((item) => {
          const Icon = item.icon
          return (
            <Link key={item.to} to={item.to} className="card group flex items-center justify-between p-5 transition hover:border-gold-400/60 hover:shadow-soft">
              <div className="flex items-center gap-3.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-ivory text-royal-900 group-hover:bg-royal-900 group-hover:text-gold-400 transition">
                  <Icon className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-royal-900">{item.title}</p>
                  <p className="text-xs text-slate-500">{item.desc}</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-royal-900" />
            </Link>
          )
        })}
      </div>
    </div>
  )
}
