import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Send, Sparkles, Eye, CheckCircle2, Clock, Radio, Languages } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'
import type { AnnouncementItem } from '../../types'

const TEMPLATE_VARS = [
  '{guest_name}',
  '{table_number}',
  '{seat_numbers}',
  '{event_name}',
  '{event_date}',
  '{event_time}',
]

const QUICK_MESSAGES = [
  'Welcome, {guest_name}! Please proceed to {table_number} (Seats: {seat_numbers}).',
  'Please proceed to your assigned tables.',
  'Dinner is now available.',
  'The ceremony begins in 10 minutes.',
  'Please move to the indoor hall.',
]

export const CommunicationCenterPage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [title, setTitle] = useState('Welcome Message')
  const [messageTemplate, setMessageTemplate] = useState('Welcome, {guest_name}! Please proceed to {table_number} (Seats: {seat_numbers}).')
  const [messageType, setMessageType] = useState<'TEXT' | 'WELCOME'>('WELCOME')
  const [previews, setPreviews] = useState<any[]>([])
  const [sending, setSending] = useState(false)
  const [confirmMode, setConfirmMode] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [err, setErr] = useState('')

  const { data } = useQuery({
    queryKey: ['announcements', selectedEvent?.id],
    queryFn: () =>
      api.get<{ announcements: AnnouncementItem[] }>(
        `/api/events/${selectedEvent!.id}/announcements`,
        'organizer',
      ),
    enabled: !!selectedEvent,
  })

  const handlePreview = async () => {
    if (!selectedEvent || !messageTemplate.trim()) return
    setErr('')
    try {
      const res = await api.post<{ previews: any[] }>(
        `/api/events/${selectedEvent.id}/announcements/preview`,
        { message_template: messageTemplate },
        'organizer',
      )
      setPreviews(res.previews)
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const handleBroadcast = async () => {
    if (!selectedEvent || !messageTemplate.trim()) return
    setSending(true)
    setErr('')
    setFeedback('')
    try {
      const res = await api.post<{ broadcast: { delivered_live: number; queued_offline: number; total_recipients: number } }>(
        `/api/events/${selectedEvent.id}/announcements`,
        {
          title,
          message_template: messageTemplate,
          message_type: messageType,
          is_personalized: messageTemplate.includes('{'),
          idempotency_key: `msg-${Date.now()}`,
        },
        'organizer',
      )
      const b = res.broadcast
      setFeedback(`Broadcast sent! ${b.delivered_live} delivered live via WebSocket, ${b.queued_offline} queued for offline guests (${b.total_recipients} total recipients).`)
      setConfirmMode(false)
      qc.invalidateQueries({ queryKey: ['announcements', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    } finally {
      setSending(false)
    }
  }

  const handleQuickTranslate = async (annId: number, lang: string) => {
    try {
      await api.post(`/api/announcements/${annId}/translate`, { target_language: lang }, 'organizer')
      qc.invalidateQueries({ queryKey: ['announcements', selectedEvent?.id] })
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const announcements = data?.announcements || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Communication Center</h1>
        <p className="text-sm text-slate-500">
          Organizer-only broadcast channel. Send one message to all confirmed guests with automatic name &amp; table personalization.
        </p>
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {feedback}
        </div>
      )}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{err}</div>}

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="card p-6 lg:col-span-3 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-royal-900">Compose Broadcast Announcement</h2>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
              <Radio className="h-3 w-3" />
              {selectedEvent?.stats.online_guests ?? 0} Guests Live
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="label-text">Title</label>
              <input className="input-field" value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <div>
              <label className="label-text">Type</label>
              <select className="input-field" value={messageType} onChange={(e) => setMessageType(e.target.value as any)}>
                <option value="WELCOME">Personalized Welcome</option>
                <option value="TEXT">General Announcement</option>
              </select>
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label className="label-text !mb-0">Message Template</label>
              <span className="text-[11px] text-slate-400">{messageTemplate.length} / 2000 chars</span>
            </div>
            <textarea
              rows={4}
              maxLength={2000}
              className="input-field"
              value={messageTemplate}
              onChange={(e) => {
                setMessageTemplate(e.target.value)
                setConfirmMode(false)
              }}
              placeholder="Write one message for all registered guests..."
            />
          </div>

          <div>
            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Insert Personalization Variable</p>
            <div className="flex flex-wrap gap-1.5">
              {TEMPLATE_VARS.map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setMessageTemplate((prev) => `${prev}${prev.endsWith(' ') || !prev ? '' : ' '}${v}`)}
                  className="rounded-lg border border-gold-400/40 bg-gold-50 px-2 py-1 font-mono text-[11px] font-semibold text-gold-600 transition hover:bg-gold-100"
                >
                  {v}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Quick Presets</p>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_MESSAGES.map((qm) => (
                <button
                  key={qm}
                  type="button"
                  onClick={() => setMessageTemplate(qm)}
                  className="rounded-lg border border-slate-200 bg-ivory px-2.5 py-1 text-[11px] text-slate-600 hover:border-royal-700 hover:text-royal-900"
                >
                  {qm.length > 42 ? `${qm.slice(0, 42)}…` : qm}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-3 border-t border-slate-100 pt-4">
            <button type="button" onClick={handlePreview} className="btn-secondary">
              <Eye className="h-4 w-4" />
              Preview Personalized
            </button>
            {!confirmMode ? (
              <button type="button" onClick={() => setConfirmMode(true)} disabled={!messageTemplate.trim()} className="btn-primary">
                <Send className="h-4 w-4" />
                Broadcast to All Guests
              </button>
            ) : (
              <div className="flex items-center gap-2 rounded-xl border border-gold-400/50 bg-gold-50 px-3 py-1.5">
                <span className="text-xs font-semibold text-royal-900">
                  Send to {selectedEvent?.stats.confirmed_registrations ?? 0} guest group(s)?
                </span>
                <button onClick={() => setConfirmMode(false)} className="text-xs text-slate-500 hover:underline">Cancel</button>
                <button onClick={handleBroadcast} disabled={sending} className="btn-gold !px-3 !py-1.5 text-xs">
                  {sending ? 'Sending...' : 'Confirm Send'}
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="card p-6 lg:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-gold-600" />
            <h2 className="text-base font-semibold text-royal-900">Personalized Preview</h2>
          </div>
          {previews.length === 0 ? (
            <p className="rounded-xl bg-ivory p-4 text-xs text-slate-500">
              Click <strong>Preview Personalized</strong> to see how each registered guest will receive their custom table and seat message.
            </p>
          ) : (
            <div className="space-y-3">
              {previews.map((p, idx) => (
                <div key={idx} className="rounded-xl border border-slate-200/80 bg-ivory p-3.5 text-xs">
                  <div className="mb-1 flex items-center justify-between font-semibold text-royal-900">
                    <span>{p.guest_name}</span>
                    <span className="text-[10px] text-gold-600">{p.table_number}</span>
                  </div>
                  <p className="leading-relaxed text-slate-700">{p.rendered_message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card p-6">
        <h2 className="mb-4 text-base font-semibold text-royal-900">Broadcast History &amp; Delivery Status</h2>
        <div className="space-y-4">
          {announcements.map((a) => (
            <div key={a.id} className="rounded-xl border border-slate-200/80 bg-ivory/60 p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold text-royal-900">{a.title}</h3>
                    <StatusBadge value={a.message_type} />
                    {a.is_personalized && <StatusBadge value="WELCOME" label="PERSONALIZED" />}
                  </div>
                  <p className="mt-1.5 text-sm text-slate-700">{a.message_template}</p>
                </div>
                <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                  <Clock className="h-3 w-3" />
                  {a.created_at ? new Date(a.created_at).toLocaleString() : ''}
                </span>
              </div>

              {a.delivery_stats && (
                <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] font-semibold">
                  <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-emerald-700">Delivered: {a.delivery_stats.DELIVERED}</span>
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-indigo-700">Read: {a.delivery_stats.READ}</span>
                  <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-amber-700">Queued (Offline): {a.delivery_stats.QUEUED}</span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-slate-600">Total: {a.delivery_stats.total}</span>

                  <div className="ml-auto flex items-center gap-1">
                    <Languages className="h-3.5 w-3.5 text-slate-400" />
                    {['ta', 'hi'].map((lang) => (
                      <button
                        key={lang}
                        onClick={() => handleQuickTranslate(a.id, lang)}
                        className="rounded border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600 hover:border-royal-700"
                      >
                        {lang}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {Object.keys(a.translations || {}).length > 0 && (
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  {Object.entries(a.translations).map(([lang, tr]) => (
                    <div key={lang} className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold uppercase text-royal-900">{lang}</span>
                        {tr.is_demo && <StatusBadge value="DEMO" label="DEMO TRANSLATION" />}
                      </div>
                      <p className="text-slate-700">{tr.translated_text}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
