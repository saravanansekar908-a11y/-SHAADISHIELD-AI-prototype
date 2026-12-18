import React, { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Mic, Square, RotateCcw, Send, Edit3, CheckCircle2, Play } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api, fetchAuthorizedAudioBlobUrl } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'
import type { VoiceMessageInfo } from '../../types'

const AuthorizedAudioPlayer: React.FC<{ audioPath: string }> = ({ audioPath }) => {
  const [src, setSrc] = useState<string>('')
  const [loading, setLoading] = useState(false)

  const handleLoad = async () => {
    if (src) return
    setLoading(true)
    try {
      const url = await fetchAuthorizedAudioBlobUrl(audioPath, 'organizer')
      setSrc(url)
    } finally {
      setLoading(false)
    }
  }

  return src ? (
    <audio controls src={src} className="h-9 w-full max-w-sm" autoPlay />
  ) : (
    <button onClick={handleLoad} disabled={loading} className="btn-secondary !py-1.5 text-xs">
      <Play className="h-3.5 w-3.5" />
      {loading ? 'Loading audio...' : 'Load & Play Recording'}
    </button>
  )
}

export const VoiceAnnouncementsPage: React.FC = () => {
  const { selectedEvent, refreshEvents } = useAuth()
  const qc = useQueryClient()
  const [recording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string>('')
  const [title, setTitle] = useState('Live Voice Announcement')
  const [language, setLanguage] = useState('en')
  const [manualTranscript, setManualTranscript] = useState('')
  const [uploading, setUploading] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [err, setErr] = useState('')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editText, setEditText] = useState('')

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<BlobPart[]>([])
  const timerRef = useRef<number | null>(null)

  const { data } = useQuery({
    queryKey: ['voice-messages', selectedEvent?.id],
    queryFn: () => api.get<{ voice_messages: VoiceMessageInfo[] }>(`/api/events/${selectedEvent!.id}/voice`, 'organizer'),
    enabled: !!selectedEvent,
  })

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current)
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  const startRecording = async () => {
    setErr('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mr = new MediaRecorder(stream)
      chunksRef.current = []
      mr.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data)
      }
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mr.mimeType || 'audio/webm' })
        setAudioBlob(blob)
        if (previewUrl) URL.revokeObjectURL(previewUrl)
        setPreviewUrl(URL.createObjectURL(blob))
        stream.getTracks().forEach((t) => t.stop())
      }
      mediaRecorderRef.current = mr
      mr.start()
      setRecording(true)
      setSeconds(0)
      timerRef.current = window.setInterval(() => setSeconds((s) => s + 1), 1000)
    } catch {
      setErr('Microphone access was denied or unavailable in this browser. You can also upload an audio file below.')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop()
      setRecording(false)
      if (timerRef.current) window.clearInterval(timerRef.current)
    }
  }

  const resetRecording = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl('')
    setAudioBlob(null)
    setSeconds(0)
  }

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setAudioBlob(file)
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl(URL.createObjectURL(file))
  }

  const handleSend = async () => {
    if (!selectedEvent || !audioBlob) return
    setUploading(true)
    setErr('')
    setFeedback('')
    try {
      const fd = new FormData()
      fd.append('audio', audioBlob, audioBlob instanceof File ? audioBlob.name : 'announcement.webm')
      fd.append('title', title)
      fd.append('source_language', language)
      fd.append('duration_seconds', String(seconds || 1))
      if (manualTranscript.trim()) fd.append('manual_transcript', manualTranscript.trim())
      fd.append('broadcast', 'true')

      const res = await api.post<any>(`/api/events/${selectedEvent.id}/voice`, fd, 'organizer')
      setFeedback(`Voice announcement saved (${res.voice_message.storage_provider}) and broadcast to registered guests!`)
      resetRecording()
      setManualTranscript('')
      qc.invalidateQueries({ queryKey: ['voice-messages', selectedEvent.id] })
      refreshEvents()
    } catch (e: any) {
      setErr(e.message)
    } finally {
      setUploading(false)
    }
  }

  const handleSaveTranscript = async (id: number) => {
    try {
      await api.put(`/api/voice/${id}/transcription`, { text: editText, language }, 'organizer')
      setEditingId(null)
      qc.invalidateQueries({ queryKey: ['voice-messages', selectedEvent?.id] })
      setFeedback('Transcription updated and synced with the linked announcement.')
    } catch (e: any) {
      setErr(e.message)
    }
  }

  const formatTime = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
  const voices = data?.voice_messages || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Voice Recording &amp; Broadcasting</h1>
        <p className="text-sm text-slate-500">
          Record directly from your microphone, review playback, supply or edit the transcript (Demo Mode is clearly labeled), and broadcast live.
        </p>
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {feedback}
        </div>
      )}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{err}</div>}

      <div className="card p-6 space-y-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label-text">Announcement Title</label>
            <input className="input-field" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <label className="label-text">Source Language</label>
            <select className="input-field" value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option value="en">English</option>
              <option value="ta">Tamil</option>
              <option value="hi">Hindi</option>
              <option value="te">Telugu</option>
              <option value="kn">Kannada</option>
              <option value="ml">Malayalam</option>
            </select>
          </div>
        </div>

        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-ivory p-8 text-center">
          <div className={`mb-4 flex h-16 w-16 items-center justify-center rounded-full transition ${recording ? 'animate-pulse bg-rose-600 text-white' : 'bg-royal-900 text-gold-400'}`}>
            <Mic className="h-7 w-7" />
          </div>
          <p className="font-mono text-2xl font-bold text-royal-900">{formatTime(seconds)}</p>
          <p className="mt-1 text-xs text-slate-500">
            {recording ? 'Recording in progress...' : audioBlob ? 'Recording ready for preview & broadcast' : 'Click Start Recording or upload an audio file'}
          </p>

          <div className="mt-5 flex flex-wrap justify-center gap-3">
            {!recording && !audioBlob && (
              <>
                <button onClick={startRecording} className="btn-primary">
                  <Mic className="h-4 w-4" />
                  Start Recording
                </button>
                <label className="btn-secondary cursor-pointer">
                  Upload Audio File
                  <input type="file" accept="audio/*" className="hidden" onChange={handleFileUpload} />
                </label>
              </>
            )}
            {recording && (
              <button onClick={stopRecording} className="btn-danger !bg-rose-600 !text-white">
                <Square className="h-4 w-4" />
                Stop Recording
              </button>
            )}
            {!recording && audioBlob && (
              <button onClick={resetRecording} className="btn-secondary">
                <RotateCcw className="h-4 w-4" />
                Retake
              </button>
            )}
          </div>

          {previewUrl && (
            <div className="mt-5 w-full max-w-md">
              <audio controls src={previewUrl} className="w-full" />
            </div>
          )}
        </div>

        <div>
          <label className="label-text">Transcript (Optional in Demo Mode — Recommended for Clarity)</label>
          <textarea
            rows={2}
            className="input-field"
            value={manualTranscript}
            onChange={(e) => setManualTranscript(e.target.value)}
            placeholder="Type the exact spoken message so guests can read & translate it. If blank in Local Demo Mode, it will be marked for manual edit."
          />
        </div>

        <div className="flex justify-end">
          <button onClick={handleSend} disabled={!audioBlob || uploading} className="btn-gold">
            <Send className="h-4 w-4" />
            {uploading ? 'Uploading & Broadcasting...' : 'Send Voice Announcement'}
          </button>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="mb-4 text-base font-semibold text-royal-900">Voice Announcement History</h2>
        <div className="space-y-4">
          {voices.map((v) => (
            <div key={v.id} className="rounded-xl border border-slate-200 bg-ivory/60 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-semibold text-royal-900">{v.title}</h3>
                  <p className="text-xs text-slate-500">
                    Storage: {v.storage_provider} &bull; Duration: {Math.round(v.duration_seconds)}s &bull; Language: {v.source_language.toUpperCase()}
                  </p>
                </div>
                {v.transcription?.is_demo && <StatusBadge value="DEMO" label="DEMO TRANSCRIPT" />}
              </div>

              <AuthorizedAudioPlayer audioPath={v.audio_url} />

              <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-semibold uppercase tracking-wider text-slate-400">
                    Transcription ({v.transcription?.provider || 'NONE'})
                  </span>
                  <button
                    onClick={() => {
                      setEditingId(v.id)
                      setEditText(v.transcription?.text || '')
                    }}
                    className="inline-flex items-center gap-1 font-semibold text-royal-800 hover:underline"
                  >
                    <Edit3 className="h-3 w-3" /> Edit
                  </button>
                </div>
                {editingId === v.id ? (
                  <div className="space-y-2">
                    <textarea rows={2} className="input-field text-xs" value={editText} onChange={(e) => setEditText(e.target.value)} />
                    <div className="flex justify-end gap-2">
                      <button onClick={() => setEditingId(null)} className="btn-secondary !py-1 text-xs">Cancel</button>
                      <button onClick={() => handleSaveTranscript(v.id)} className="btn-primary !py-1 text-xs">Save Transcript</button>
                    </div>
                  </div>
                ) : (
                  <p className="text-slate-700">{v.transcription?.text || 'No transcript yet.'}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
