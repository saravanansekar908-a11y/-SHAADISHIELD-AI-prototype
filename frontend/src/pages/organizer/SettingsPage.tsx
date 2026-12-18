import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Cloud, CheckCircle2, ShieldCheck } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../services/api'
import { StatusBadge } from '../../components/StatusBadge'

export const SettingsPage: React.FC = () => {
  const { organizer } = useAuth()
  const [fullName, setFullName] = useState(organizer?.full_name || '')
  const [phone, setPhone] = useState(organizer?.phone || '')
  const [company, setCompany] = useState(organizer?.company_name || '')
  const [saved, setSaved] = useState('')

  const { data: sys } = useQuery({
    queryKey: ['system-status'],
    queryFn: () => api.get<any>('/api/system/status', 'none'),
  })

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    await api.put('/api/auth/me', { full_name: fullName, phone, company_name: company }, 'organizer')
    setSaved('Profile updated.')
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">Settings &amp; AWS Integrations</h1>
        <p className="text-sm text-slate-500">Manage your organizer profile and inspect active Local Demo vs AWS adapter status.</p>
      </div>

      <form onSubmit={handleSave} className="card p-6 space-y-4">
        <h2 className="text-base font-semibold text-royal-900">Organizer Profile</h2>
        {saved && <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700"><CheckCircle2 className="h-4 w-4" />{saved}</div>}
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="label-text">Full Name</label>
            <input className="input-field" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div>
            <label className="label-text">Phone</label>
            <input className="input-field" value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          <div>
            <label className="label-text">Company / Team</label>
            <input className="input-field" value={company} onChange={(e) => setCompany(e.target.value)} />
          </div>
        </div>
        <div className="flex justify-end">
          <button type="submit" className="btn-primary">Save Profile</button>
        </div>
      </form>

      <div className="card p-6">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Cloud className="h-5 w-5 text-royal-900" />
            <h2 className="text-base font-semibold text-royal-900">Cloud Adapter Status</h2>
          </div>
          <StatusBadge value={sys?.app_mode === 'AWS' ? 'CONFIRMED' : 'LOCAL_DEMO'} label={sys?.app_mode || 'LOCAL_DEMO'} />
        </div>
        <p className="mb-4 text-xs text-slate-500">
          Database: <strong>{sys?.database || 'SQLite'}</strong>. All adapters can switch to live AWS services via environment variables in <code>.env</code> without changing application code.
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(sys?.adapters || {}).map(([key, info]: [string, any]) => (
            <div key={key} className="rounded-xl border border-slate-200 bg-ivory p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase text-royal-900">{key}</span>
                <StatusBadge value={info.configured ? 'CONFIRMED' : 'LOCAL_DEMO'} label={info.configured ? 'CONNECTED' : 'DEMO FALLBACK'} />
              </div>
              <p className="mt-2 text-sm font-semibold text-slate-800">{info.service}</p>
              <p className="text-xs text-slate-500">Active: {info.active_provider}</p>
            </div>
          ))}
        </div>
        <div className="mt-4 flex items-center gap-2 rounded-xl bg-royal-50/70 p-3 text-xs text-royal-900">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          No AWS credentials are exposed to the frontend. All secrets remain strictly server-side.
        </div>
      </div>
    </div>
  )
}
