import React from 'react'

const STYLES: Record<string, string> = {
  CONFIRMED: 'bg-blue-50 text-blue-700 border-blue-200',
  CHECKED_IN: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  INVITED: 'bg-amber-50 text-amber-700 border-amber-200',
  CANCELLED: 'bg-rose-50 text-rose-700 border-rose-200',
  AVAILABLE: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  RESERVED: 'bg-gold-50 text-gold-600 border-gold-400/40',
  OCCUPIED: 'bg-royal-50 text-royal-900 border-royal-700/30',
  DELIVERED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  READ: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  QUEUED: 'bg-amber-50 text-amber-700 border-amber-200',
  CREATED: 'bg-slate-100 text-slate-600 border-slate-200',
  FAILED: 'bg-rose-50 text-rose-700 border-rose-200',
  TEXT: 'bg-slate-100 text-slate-700 border-slate-200',
  WELCOME: 'bg-gold-50 text-gold-600 border-gold-400/50',
  VOICE: 'bg-purple-50 text-purple-700 border-purple-200',
  WEATHER: 'bg-sky-50 text-sky-700 border-sky-200',
  DEMO: 'bg-amber-50 text-amber-800 border-amber-300',
  LOCAL_DEMO: 'bg-amber-50 text-amber-800 border-amber-300',
  MANUAL: 'bg-slate-100 text-slate-700 border-slate-300',
}

export const StatusBadge: React.FC<{ value: string; label?: string }> = ({ value, label }) => {
  const key = (value || '').toUpperCase()
  const cls = STYLES[key] || 'bg-slate-100 text-slate-600 border-slate-200'
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${cls}`}>
      {label || value.replace(/_/g, ' ')}
    </span>
  )
}
