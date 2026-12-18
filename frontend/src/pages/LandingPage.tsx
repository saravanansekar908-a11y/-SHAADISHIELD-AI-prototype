import React from 'react'
import { Link } from 'react-router-dom'
import {
  QrCode,
  Armchair,
  MessageSquareText,
  Mic,
  CloudRain,
  ShieldCheck,
  ArrowRight,
  Sparkles,
  CheckCircle2,
} from 'lucide-react'
import { Logo } from '../components/Logo'

const FEATURES = [
  { icon: QrCode, title: 'Single Event QR Code', desc: 'Generate one unique QR code per wedding. Hundreds of guests register seamlessly in seconds.' },
  { icon: Armchair, title: 'Atomic Seat Allocation', desc: 'Automatically assigns consecutive individual seats at the same table with zero double-booking.' },
  { icon: MessageSquareText, title: 'Real-Time Broadcasting', desc: 'Send personalized welcome messages and live announcements to all connected guests via WebSockets.' },
  { icon: Mic, title: 'Voice Announcements', desc: 'Record directly in the browser, store audio securely, transcribe, and translate for multilingual guests.' },
  { icon: CloudRain, title: 'Weather Intelligence', desc: 'Track venue weather, generate suggested safety announcements, and broadcast with organizer approval.' },
  { icon: ShieldCheck, title: 'AWS-Ready Architecture', desc: 'Runs in Local Demo Mode immediately with adapters ready for S3, Transcribe, Translate, SNS, SQS, and Aurora.' },
]

export const LandingPage: React.FC = () => (
  <div className="min-h-screen bg-ivory">
    <header className="border-b border-slate-200/70 bg-white/80 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Logo />
        <div className="flex items-center gap-3">
          <Link to="/register/demo-qr-evt1001-arun-priya" className="btn-secondary !py-2 text-xs sm:text-sm">
            Try Guest QR Demo
          </Link>
          <Link to="/login" className="btn-primary !py-2 text-xs sm:text-sm">
            Organizer Login
          </Link>
        </div>
      </div>
    </header>

    <section className="relative overflow-hidden bg-royal-900 py-16 text-white sm:py-24">
      <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-gold-500/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-indigo-400/20 blur-3xl" />
      <div className="relative mx-auto max-w-6xl px-4 sm:px-6">
        <div className="max-w-3xl">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-gold-400/30 bg-gold-400/10 px-3.5 py-1 text-xs font-semibold text-gold-400">
            <Sparkles className="h-3.5 w-3.5" />
            AI-Powered Smart Wedding Management Platform
          </div>
          <h1 className="font-display text-4xl font-bold leading-tight tracking-tight sm:text-5xl lg:text-6xl">
            Orchestrate Every Guest, Seat &amp; Announcement in Real Time.
          </h1>
          <p className="mt-5 text-base leading-relaxed text-indigo-100/90 sm:text-lg">
            ShaadiShield AI unifies one-QR guest registration, atomic individual seat allocation, personalized
            welcome messaging, voice broadcasts, multilingual transcripts, and weather alerts in one elegant SaaS console.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link to="/login" className="btn-gold !px-6 !py-3 text-sm">
              Open Organizer Dashboard
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/register/demo-qr-evt1001-arun-priya"
              className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/20"
            >
              <QrCode className="h-4 w-4 text-gold-400" />
              Scan Demo Event QR
            </Link>
          </div>
          <div className="mt-8 flex flex-wrap gap-6 text-xs text-indigo-200">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-gold-400" />
              Demo Organizer: organizer@shaadishield.com / Demo@12345
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-gold-400" />
              Event EVT1001 Seeded (100 Seats, 15 Guests)
            </span>
          </div>
        </div>
      </div>
    </section>

    <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <div className="mb-10 max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-gold-600">End-to-End Platform</p>
        <h2 className="mt-2 font-display text-3xl font-bold text-royal-900">
          Built for High-Scale Weddings &amp; Live Demonstrations
        </h2>
      </div>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((f) => {
          const Icon = f.icon
          return (
            <div key={f.title} className="card p-6 transition hover:-translate-y-0.5 hover:shadow-soft">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-royal-50 text-royal-900">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-royal-900">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.desc}</p>
            </div>
          )
        })}
      </div>
    </section>

    <footer className="border-t border-slate-200/80 bg-white py-6 text-center text-xs text-slate-500">
      ShaadiShield AI — Local Demo Mode enabled with AWS-ready service adapters.
    </footer>
  </div>
)
