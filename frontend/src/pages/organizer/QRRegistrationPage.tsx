import React, { useState } from 'react'
import { Copy, Download, ExternalLink, Share2, Check, ShieldCheck } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'

export const QRRegistrationPage: React.FC = () => {
  const { selectedEvent } = useAuth()
  const [copied, setCopied] = useState(false)

  if (!selectedEvent) {
    return <div className="card p-8 text-center text-sm text-slate-500">Select or create an event first.</div>
  }

  const regUrl = `${window.location.origin}/register/${selectedEvent.qr_token}`
  const qrImgSrc = `/api/events/${selectedEvent.id}/qr`

  const handleCopy = async () => {
    await navigator.clipboard.writeText(regUrl)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleShare = async () => {
    if (navigator.share) {
      await navigator.share({
        title: `${selectedEvent.event_name} — Guest Registration`,
        text: `Register your attendance for ${selectedEvent.event_name} using this link:`,
        url: regUrl,
      }).catch(() => {})
    } else {
      handleCopy()
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Single Event QR Registration</h1>
        <p className="text-sm text-slate-500">
          One unique QR code for the entire event. Every invited guest scans this same code to register and receive automatic seat assignments.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="card flex flex-col items-center p-8 text-center lg:col-span-2">
          <div className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-gold-50 px-3 py-1 text-xs font-semibold text-gold-600 ring-1 ring-gold-400/30">
            <ShieldCheck className="h-3.5 w-3.5" />
            {selectedEvent.event_code} &bull; Single Event QR
          </div>
          <div className="rounded-2xl border-2 border-royal-900/10 bg-white p-4 shadow-sm">
            <img src={qrImgSrc} alt={`QR Code for ${selectedEvent.event_name}`} className="h-60 w-60 object-contain" />
          </div>
          <h2 className="mt-4 font-display text-lg font-bold text-royal-900">{selectedEvent.event_name}</h2>
          <p className="text-xs text-slate-500">{selectedEvent.event_date} &bull; {selectedEvent.venue_name}</p>

          <div className="mt-5 flex w-full flex-col gap-2">
            <a href={qrImgSrc} download={`${selectedEvent.event_code}-qr.png`} className="btn-primary w-full">
              <Download className="h-4 w-4" />
              Download QR Code (PNG)
            </a>
            <button onClick={handleShare} className="btn-secondary w-full">
              <Share2 className="h-4 w-4" />
              Share Registration Link
            </button>
          </div>
        </div>

        <div className="card flex flex-col justify-between p-6 lg:col-span-3">
          <div className="space-y-5">
            <div>
              <h3 className="text-base font-semibold text-royal-900">Guest Registration URL</h3>
              <p className="mt-1 text-xs text-slate-500">
                No guest account or password required. The URL contains only a non-sensitive opaque event token.
              </p>
              <div className="mt-3 flex gap-2">
                <input readOnly value={regUrl} className="input-field font-mono text-xs" />
                <button onClick={handleCopy} className="btn-primary shrink-0">
                  {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  {copied ? 'Copied' : 'Copy'}
                </button>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl bg-ivory p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Confirmed Groups</p>
                <p className="mt-1 text-2xl font-bold text-royal-900">{selectedEvent.stats.confirmed_registrations}</p>
              </div>
              <div className="rounded-xl bg-ivory p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Available Seats</p>
                <p className="mt-1 text-2xl font-bold text-emerald-700">{selectedEvent.stats.available_seats}</p>
              </div>
            </div>

            <div className="rounded-xl border border-indigo-100 bg-royal-50/50 p-4 text-xs leading-relaxed text-slate-700">
              <p className="font-semibold text-royal-900">How it works during your live presentation:</p>
              <ol className="mt-2 list-decimal space-y-1 pl-4">
                <li>Click <strong>Preview Registration Page</strong> below (or scan the QR with your phone).</li>
                <li>Enter a guest name, mobile number, attendee count (e.g., 4), and preferred language.</li>
                <li>Click <strong>Confirm Registration</strong> to automatically reserve 4 consecutive seats.</li>
                <li>The Guest Dashboard opens immediately with their assigned table, seats, and live broadcasts.</li>
              </ol>
            </div>
          </div>

          <div className="mt-6 flex justify-end border-t border-slate-100 pt-4">
            <a href={`/register/${selectedEvent.qr_token}`} target="_blank" rel="noreferrer" className="btn-gold">
              <ExternalLink className="h-4 w-4" />
              Preview Registration Page
            </a>
          </div>
        </div>
      </div>
    </div>
  )
}
