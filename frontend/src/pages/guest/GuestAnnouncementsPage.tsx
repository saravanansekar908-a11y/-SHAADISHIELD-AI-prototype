import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, Languages } from 'lucide-react'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

const LANGS = [
  { code: 'en', label: 'English' },
  { code: 'ta', label: 'Tamil' },
  { code: 'hi', label: 'Hindi' },
  { code: 'te', label: 'Telugu' },
  { code: 'kn', label: 'Kannada' },
  { code: 'ml', label: 'Malayalam' },
]

export const GuestAnnouncementsPage: React.FC = () => {
  const qc = useQueryClient()
  const [selectedLang, setSelectedLang] = useState('en')
  const [translatingId, setTranslatingId] = useState<number | null>(null)

  const { data } = useQuery({
    queryKey: ['guest-announcements'],
    queryFn: () => api.get<{ announcements: any[] }>('/api/guest/announcements', 'guest'),
  })

  const handleMarkRead = async (notificationId: number) => {
    await api.post(`/api/guest/notifications/${notificationId}/read`, {}, 'guest')
    qc.invalidateQueries({ queryKey: ['guest-announcements'] })
    qc.invalidateQueries({ queryKey: ['guest-me'] })
  }

  const handleTranslate = async (annId: number, lang: string) => {
    setTranslatingId(annId)
    try {
      await api.post(`/api/announcements/${annId}/translate`, { target_language: lang }, 'guest')
      qc.invalidateQueries({ queryKey: ['guest-announcements'] })
    } finally {
      setTranslatingId(null)
    }
  }

  const items = data?.announcements || []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Event Announcements</h1>
          <p className="text-sm text-slate-500">Organizer broadcast updates with optional language translation.</p>
        </div>
        <div className="flex items-center gap-2">
          <Languages className="h-4 w-4 text-slate-500" />
          <select className="input-field !w-36 !py-1.5 text-xs" value={selectedLang} onChange={(e) => setSelectedLang(e.target.value)}>
            {LANGS.map((l) => (
              <option key={l.code} value={l.code}>{l.label}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="space-y-4">
        {items.map((a) => {
          const tr = selectedLang !== 'en' ? a.translations?.[selectedLang] : null
          return (
            <div key={a.id} className="card p-5 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-semibold text-royal-900">{a.title}</h3>
                  <StatusBadge value={a.message_type} />
                  <StatusBadge value={a.status} />
                </div>
                <span className="text-[11px] text-slate-400">{a.created_at ? new Date(a.created_at).toLocaleString() : ''}</span>
              </div>
              <p className="text-sm leading-relaxed text-slate-800">{a.message}</p>

              {selectedLang !== 'en' && (
                <div className="rounded-xl border border-indigo-100 bg-royal-50/50 p-3 text-xs">
                  {tr ? (
                    <>
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold uppercase text-royal-900">Translated ({selectedLang})</span>
                        {tr.is_demo && <StatusBadge value="DEMO" label="DEMO TRANSLATION" />}
                      </div>
                      <p className="text-slate-700">{tr.translated_text}</p>
                    </>
                  ) : (
                    <button
                      onClick={() => handleTranslate(a.id, selectedLang)}
                      disabled={translatingId === a.id}
                      className="font-semibold text-royal-800 hover:underline"
                    >
                      {translatingId === a.id ? 'Translating...' : `Translate to ${selectedLang.toUpperCase()}`}
                    </button>
                  )}
                </div>
              )}

              {a.status !== 'READ' && a.notification_id && (
                <div className="flex justify-end">
                  <button onClick={() => handleMarkRead(a.notification_id)} className="btn-secondary !py-1 text-xs">
                    <Check className="h-3.5 w-3.5" />
                    Mark as Read
                  </button>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
