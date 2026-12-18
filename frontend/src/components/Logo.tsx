import React from 'react'
import { ShieldCheck } from 'lucide-react'

export const Logo: React.FC<{ dark?: boolean; compact?: boolean }> = ({ dark = false, compact = false }) => {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-royal-900 to-royal-700 text-gold-400 shadow-sm ring-1 ring-gold-400/30">
        <ShieldCheck className="h-5 w-5" strokeWidth={2.2} />
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className={`font-display text-lg font-bold tracking-tight ${dark ? 'text-white' : 'text-royal-900'}`}>
            ShaadiShield <span className="text-gold-500">AI</span>
          </div>
          <div className={`text-[10px] font-medium uppercase tracking-widest ${dark ? 'text-indigo-200/80' : 'text-slate-500'}`}>
            Smart Wedding Platform
          </div>
        </div>
      )}
    </div>
  )
}
