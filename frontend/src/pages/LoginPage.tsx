import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Lock, Mail, ArrowRight, Sparkles } from 'lucide-react'
import { Logo } from '../components/Logo'
import { useAuth } from '../context/AuthContext'

export const LoginPage: React.FC = () => {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('organizer@shaadishield.com')
  const [password, setPassword] = useState('Demo@12345')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email, password)
      navigate('/organizer')
    } catch (err: any) {
      setError(err.message || 'Login failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-ivory px-4 py-12">
      <Link to="/" className="mb-8">
        <Logo />
      </Link>
      <div className="card w-full max-w-md p-8">
        <div className="mb-6">
          <h1 className="font-display text-2xl font-bold text-royal-900">Organizer Sign In</h1>
          <p className="mt-1 text-sm text-slate-500">Access your events, seating map, and broadcast center.</p>
        </div>

        <div className="mb-5 rounded-xl border border-gold-400/40 bg-gold-50 p-3 text-xs text-slate-700">
          <div className="flex items-center gap-1.5 font-semibold text-gold-600">
            <Sparkles className="h-3.5 w-3.5" />
            Demo Organizer Credentials (Pre-filled)
          </div>
          <p className="mt-1 font-mono text-[11px]">organizer@shaadishield.com &bull; Demo@12345</p>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label-text">Email Address</label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field pl-9"
                placeholder="organizer@shaadishield.com"
              />
            </div>
          </div>

          <div>
            <label className="label-text">Password</label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field pl-9"
                placeholder="Enter password"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full !py-3">
            {submitting ? 'Signing in...' : 'Sign In to Dashboard'}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <div className="mt-6 border-t border-slate-100 pt-4 text-center text-xs text-slate-500">
          Are you a wedding guest?{' '}
          <Link to="/register/demo-qr-evt1001-arun-priya" className="font-semibold text-royal-800 hover:underline">
            Open the Event QR Registration Page
          </Link>
        </div>
      </div>
    </div>
  )
}
