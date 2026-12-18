import React from 'react'

interface StatCardProps {
  title: string
  value: string | number
  subtitle?: string
  icon: React.ReactNode
  accent?: 'royal' | 'gold' | 'emerald' | 'sky' | 'rose'
}

const ACCENT_MAP = {
  royal: 'bg-royal-50 text-royal-900',
  gold: 'bg-gold-50 text-gold-600',
  emerald: 'bg-emerald-50 text-emerald-700',
  sky: 'bg-sky-50 text-sky-700',
  rose: 'bg-rose-50 text-rose-700',
}

export const StatCard: React.FC<StatCardProps> = ({ title, value, subtitle, icon, accent = 'royal' }) => (
  <div className="card p-5 transition hover:shadow-soft">
    <div className="flex items-start justify-between gap-3">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
        <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${ACCENT_MAP[accent]}`}>
        {icon}
      </div>
    </div>
  </div>
)
