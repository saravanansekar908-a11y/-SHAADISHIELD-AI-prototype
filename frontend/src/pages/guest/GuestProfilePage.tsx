import React, { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2 } from 'lucide-react'
import { api } from '../../services/api'

export const GuestProfilePage: React.FC = () => {
  const qc = useQueryClient()
  const { data } = useQuery({
    queryKey: ['guest-me'],
    queryFn: () => api.get<any>('/api/guest/me', 'guest'),
  })
  const [lang, setLang] = useState('en')
  const [notes, setNotes] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (data?.guest) {
      setLang(data.guest.preferred_language || 'en')
      setNotes(data.guest.family_details || '')
    }
  }, [data])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    await api.put('/api/guest/me', { preferred_language: lang, family_details: notes }, 'guest')
    setSaved(true)
    qc.invalidateQueries({ queryKey: ['guest-me'] })
    setTimeout(() => setSaved(false), 2500)
  }

  const g = data?.guest
  if (!g) return null

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-royal-900">My Profile</h1>
        <p className="text-sm text-slate-500">Update your preferred announcement language or group note.</p>
      </div>
      <form onSubmit={handleSave} className="card p-6 space-y-4">
        {saved && <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700"><CheckCircle2 className="h-4 w-4" /> Profile saved!</div>}
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label-text">Full Name</label>
            <input disabled className="input-field bg-slate-50" value={g.full_name} />
          </div>
          <div>
            <label className="label-text">Mobile Number</label>
            <input disabled className="input-field bg-slate-50" value={g.mobile_number} />
          </div>
        </div>
        <div>
          <label className="label-text">Preferred Language</label>
          <select className="input-field" value={lang} onChange={(e) => setLang(e.target.value)}>
            <option value="en">English</option>
            <option value="ta">Tamil</option>
            <option value="hi">Hindi</option>
            <option value="te">Telugu</option>
            <option value="kn">Kannada</option>
            <option value="ml">Malayalam</option>
          </select>
        </div>
        <div>
          <label className="label-text">Family / Group Details</label>
          <input className="input-field" value={notes} onChange={(e) => setNotes(e.target.value)} />
        </div>
        <div className="flex justify-end">
          <button type="submit" className="btn-primary">Save Preferences</button>
        </div>
      </form>
    </div>
  )
}
