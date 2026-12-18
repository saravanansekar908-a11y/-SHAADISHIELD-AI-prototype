import React, { useState } from 'react'
import { Plus, CalendarDays, MapPin, Users, Pencil, QrCode } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { Modal } from '../../components/Modal'
import { StatusBadge } from '../../components/StatusBadge'
import type { WeddingEvent } from '../../types'

const EMPTY_FORM = {
  event_name: '',
  bride_name: '',
  groom_name: '',
  event_date: '2026-12-28',
  event_time: '10:00 AM',
  venue_name: '',
  venue_address: '',
  num_tables: 20,
  seats_per_table: 10,
  description: '',
}

export const EventsPage: React.FC = () => {
  const { events, refreshEvents, selectEvent } = useAuth()
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<WeddingEvent | null>(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const openCreate = () => {
    setEditing(null)
    setForm(EMPTY_FORM)
    setError('')
    setModalOpen(true)
  }

  const openEdit = (ev: WeddingEvent) => {
    setEditing(ev)
    setForm({
      event_name: ev.event_name,
      bride_name: ev.bride_name,
      groom_name: ev.groom_name,
      event_date: ev.event_date,
      event_time: ev.event_time,
      venue_name: ev.venue_name,
      venue_address: ev.venue_address,
      num_tables: ev.num_tables,
      seats_per_table: ev.seats_per_table,
      description: ev.description,
    })
    setError('')
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      if (editing) {
        await api.put(`/api/events/${editing.id}`, form, 'organizer')
        setSuccess(`Updated "${form.event_name}" successfully.`)
      } else {
        const res = await api.post<{ event: WeddingEvent }>('/api/events', form, 'organizer')
        selectEvent(res.event.id)
        setSuccess(`Created "${res.event.event_name}" (${res.event.event_code}) with ${res.event.total_capacity} seats!`)
      }
      await refreshEvents()
      setModalOpen(false)
    } catch (err: any) {
      setError(err.message || 'Could not save event')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Event Management</h1>
          <p className="text-sm text-slate-500">Create and manage multiple wedding events, venues, and seating capacities.</p>
        </div>
        <button onClick={openCreate} className="btn-primary">
          <Plus className="h-4 w-4" />
          Create Wedding Event
        </button>
      </div>

      {success && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
          {success}
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        {events.map((ev) => (
          <div key={ev.id} className="card p-6 transition hover:shadow-soft">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-royal-50 px-2 py-0.5 font-mono text-xs font-bold text-royal-900">
                    {ev.event_code}
                  </span>
                  {ev.is_demo && <StatusBadge value="DEMO" label="DEMO" />}
                </div>
                <h2 className="mt-2 font-display text-xl font-bold text-royal-900">{ev.event_name}</h2>
                <p className="text-xs text-slate-500">
                  {ev.groom_name} &amp; {ev.bride_name}
                </p>
              </div>
              <button onClick={() => openEdit(ev)} className="btn-secondary !p-2" title="Edit event">
                <Pencil className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 space-y-1.5 text-xs text-slate-600">
              <p className="flex items-center gap-2">
                <CalendarDays className="h-3.5 w-3.5 text-gold-600" />
                {ev.event_date} at {ev.event_time}
              </p>
              <p className="flex items-center gap-2">
                <MapPin className="h-3.5 w-3.5 text-gold-600" />
                {ev.venue_name}
              </p>
              <p className="flex items-center gap-2">
                <Users className="h-3.5 w-3.5 text-gold-600" />
                {ev.stats.allocated_seats}/{ev.total_capacity} seats allocated ({ev.num_tables} tables &times; {ev.seats_per_table} seats)
              </p>
            </div>

            <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
              <button onClick={() => selectEvent(ev.id)} className="btn-secondary !py-1.5 text-xs">
                Set Active
              </button>
              <Link
                to="/organizer/qr"
                onClick={() => selectEvent(ev.id)}
                className="btn-primary !py-1.5 text-xs"
              >
                <QrCode className="h-3.5 w-3.5" />
                QR Code
              </Link>
            </div>
          </div>
        ))}
      </div>

      <Modal open={modalOpen} title={editing ? 'Edit Wedding Event' : 'Create New Wedding Event'} onClose={() => setModalOpen(false)} maxWidth="max-w-2xl">
        {error && <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="label-text">Event Name</label>
            <input required className="input-field" value={form.event_name} onChange={(e) => setForm({ ...form, event_name: e.target.value })} placeholder="e.g., Vikram & Ananya Wedding" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label-text">Bride Name</label>
              <input required className="input-field" value={form.bride_name} onChange={(e) => setForm({ ...form, bride_name: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Groom Name</label>
              <input required className="input-field" value={form.groom_name} onChange={(e) => setForm({ ...form, groom_name: e.target.value })} />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label-text">Event Date</label>
              <input required type="date" className="input-field" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Event Time</label>
              <input required className="input-field" value={form.event_time} onChange={(e) => setForm({ ...form, event_time: e.target.value })} placeholder="10:30 AM" />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label-text">Venue Name</label>
              <input required className="input-field" value={form.venue_name} onChange={(e) => setForm({ ...form, venue_name: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Venue Address</label>
              <input required className="input-field" value={form.venue_address} onChange={(e) => setForm({ ...form, venue_address: e.target.value })} />
            </div>
          </div>
          {!editing && (
            <div className="grid gap-4 rounded-xl bg-ivory p-4 sm:grid-cols-3">
              <div>
                <label className="label-text">Number of Tables</label>
                <input required type="number" min={1} max={500} className="input-field" value={form.num_tables} onChange={(e) => setForm({ ...form, num_tables: Number(e.target.value) })} />
              </div>
              <div>
                <label className="label-text">Seats Per Table</label>
                <input required type="number" min={1} max={30} className="input-field" value={form.seats_per_table} onChange={(e) => setForm({ ...form, seats_per_table: Number(e.target.value) })} />
              </div>
              <div className="flex flex-col justify-center">
                <span className="label-text">Auto Total Capacity</span>
                <span className="text-xl font-bold text-royal-900">{form.num_tables * form.seats_per_table} seats</span>
              </div>
            </div>
          )}
          <div>
            <label className="label-text">Event Description</label>
            <textarea rows={3} className="input-field" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">{saving ? 'Saving...' : editing ? 'Save Changes' : 'Create Event & Generate QR'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
