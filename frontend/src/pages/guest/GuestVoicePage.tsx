import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Mic, Play, Languages } from 'lucide-react'
import { api, fetchAuthorizedAudioBlobUrl } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

const GuestAudioPlayer: React.FC<{ audioPath: string }> = ({ audioPath }) => {
  const [src, setSrc] = useState('')
  const [loading, setLoading] = useState(false)
  const load = async () => {
    if (src) return
    setLoading(true)
    try {
      setSrc(await fetchAuthorizedAudioBlobUrl(audioPath, 'guest'))
    } finally {
      setLoading(false)
    }
  }
  return src ? (
    <audio controls src={src} className="h-10 w-full max-w-md" autoPlay />
  ) : (
    <button onClick={load} disabled={loading} className="btn-primary !py-2 text-xs">
      <Play className="h-3.5 w-3.5" />
      {loading ? 'Loading Audio...' : 'Play Voice Message'}
    </button>
  )
}

export const GuestVoicePage: React.FC = () => {
  const qc = useQueryClient()
  const [targetLang, setTargetLang] = useState('ta')

  const { data } = useQuery({
    queryKey: ['guest-announcements'],
    queryFn: () => api.get<{ announcements: any[] }>('/api/guest/announcements', 'guest'),
  })

  const voiceItems = (data?.announcements || []).filter((a) => !!a.voice_message)

  const handleTranslate = async (annId: number) => {
    await api.post(`/api/announcements/${annId}/translate`, { target_language: targetLang }, 'guest')
    qc.invalidateQueries({ queryKey: ['guest-announcements'] })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-royal-900">Voice Announcements</h1>
          <p className="text-sm text-slate-500">Listen to organizer recordings and read transcripts or translations.</p>
        </div>
        <select className="input-field !w-36 !py-1.5 text-xs" value={targetLang} onChange={(e) => setTargetLang(e.target.value)}>
          <option value="ta">Tamil</option>
          <option value="hi">Hindi</option>
          <option value="te">Telugu</option>
          <option value="kn">Kannada</option>
          <option value="ml">Malayalam</option>
        </select>
      </div>

      {voiceItems.length === 0 ? (
        <div className="card p-8 text-center text-sm text-slate-500">No voice announcements yet.</div>
      ) : (
        <div className="space-y-4">
          {voiceItems.map((a) => {
            const vm = a.voice_message
            const tr = a.translations?.[targetLang]
            return (
              <div key={a.id} className="card p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-100 text-purple-700">
                      <Mic className="h-4 w-4" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-royal-900">{vm.title}</h3>
                      <p className="text-xs text-slate-500">
                        Duration: {Math.round(vm.duration_seconds)}s &bull; Language: {vm.source_language.toUpperCase()}
                      </p>
                    </div>
                  </div>
                  {vm.transcription?.is_demo && <StatusBadge value="DEMO" label="DEMO TRANSCRIPT" />}
                </div>

                <GuestAudioPlayer audioPath={vm.audio_url} />

                <div className="rounded-xl bg-ivory p-4 text-sm">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Original Transcript</p>
                  <p className="mt-1 text-slate-800">{vm.transcription?.text || a.message}</p>
                </div>

                {tr ? (
                  <div className="rounded-xl border border-indigo-100 bg-royal-50/60 p-4 text-sm">
                    <div className="mb-1 flex items-center justify-between">
                      <span className="text-[11px] font-semibold uppercase tracking-wider text-royal-800">
                        Translation ({targetLang.toUpperCase()})
                      </span>
                      {tr.is_demo && <StatusBadge value="DEMO" label="DEMO TRANSLATION" />}
                    </div>
                    <p className="text-slate-800">{tr.translated_text}</p>
                  </div>
                ) : (
                  <button onClick={() => handleTranslate(a.id)} className="btn-secondary !py-1.5 text-xs">
                    <Languages className="h-3.5 w-3.5" />
                    Translate Transcript to {targetLang.toUpperCase()}
                  </button>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
