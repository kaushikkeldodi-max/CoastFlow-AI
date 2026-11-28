import React, { useEffect, useState } from 'react'
import { Activity, Bell, Fuel, Gauge, Leaf, Ship, Users } from 'lucide-react'

const SAVINGS_KEY = 'coastflow-recommendation-savings'
const ROLE_OPTIONS = ['Port Ops', 'Shipping Line', 'Warehouse', 'Trucking']

export const ROLE_OPTIONS_LIST = ROLE_OPTIONS

export function recordRecommendationApplied(recommendation = {}) {
  const amount = Number(recommendation.savings ?? (recommendation.rank === 1 ? 2500 : 1000))
  const next = Number(localStorage.getItem(SAVINGS_KEY) || 0) + amount
  localStorage.setItem(SAVINGS_KEY, String(next))
  window.dispatchEvent(new CustomEvent('coastflow:savings-updated'))
  return next
}

export default function DashboardSummary({ role, onRoleChange, vesselCount, alertCount, connectionStatus, etaAccuracy = 94.2 }) {
  const [saved, setSaved] = useState(() => Number(localStorage.getItem(SAVINGS_KEY) || 0))
  const [emissions, setEmissions] = useState(null)

  useEffect(() => {
    const refresh = () => setSaved(Number(localStorage.getItem(SAVINGS_KEY) || 0))
    window.addEventListener('coastflow:savings-updated', refresh)
    window.addEventListener('storage', refresh)
    return () => {
      window.removeEventListener('coastflow:savings-updated', refresh)
      window.removeEventListener('storage', refresh)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        const response = await fetch('/api/metrics/emissions')
        if (!response.ok) throw new Error('Emissions unavailable')
        const payload = await response.json()
        if (!cancelled) setEmissions(payload)
      } catch {
        if (!cancelled) setEmissions(null)
      }
    }
    load()
    const timer = window.setInterval(load, 15000)
    return () => { cancelled = true; window.clearInterval(timer) }
  }, [])

  const metrics = [
    { label: 'Vessels tracked', value: vesselCount.toLocaleString(), icon: Ship, tone: 'text-cyan-300', note: connectionStatus === 'connected' ? 'Live AIS stream' : 'Using available data' },
    { label: 'Active alerts', value: alertCount.toLocaleString(), icon: Bell, tone: alertCount ? 'text-rose-300' : 'text-emerald-300', note: alertCount ? 'Needs review' : 'All clear' },
    { label: 'Avg ETA accuracy', value: `${etaAccuracy.toFixed(1)}%`, icon: Gauge, tone: 'text-amber-300', note: 'Model confidence baseline' },
    { label: 'Fuel / cost saved', value: `$${saved.toLocaleString()}`, icon: Fuel, tone: 'text-emerald-300', note: 'Applied recommendations' },
  ]

  return (
    <section className="relative z-[800] flex-shrink-0 border-b border-slate-800 bg-slate-950 px-4 py-3 sm:px-6">
      <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
        <div className="grid flex-1 grid-cols-2 gap-2 md:grid-cols-4">
          {metrics.map(({ label, value, icon: Icon, tone, note }) => (
            <div key={label} className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-2">
              <div className="flex items-center justify-between gap-2"><span className="text-[10px] uppercase tracking-wide text-slate-500">{label}</span><Icon className={`h-3.5 w-3.5 ${tone}`} /></div>
              <div className="mt-1 text-lg font-semibold leading-none text-white">{value}</div>
              <div className="mt-1 truncate text-[10px] text-slate-500">{note}</div>
            </div>
          ))}
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-400 xl:pl-4">
          <Users className="h-4 w-4 text-cyan-400" />
          <span className="whitespace-nowrap">View as</span>
          <select value={role} onChange={(event) => onRoleChange(event.target.value)} className="rounded-lg border border-cyan-900/70 bg-cyan-950/30 px-3 py-2 text-xs font-semibold text-cyan-100 outline-none focus:border-cyan-400">
            {ROLE_OPTIONS.map((option) => <option key={option}>{option}</option>)}
          </select>
        </label>
      </div>
      <div className="mt-2 flex flex-col gap-2 rounded-lg border border-emerald-900/70 bg-emerald-950/25 px-3 py-2 sm:flex-row sm:items-center sm:gap-5">
        <div className="flex items-center gap-2 text-xs font-semibold text-emerald-200"><Leaf className="h-4 w-4 text-emerald-400" />Greener Logistics</div>
        {emissions ? <>
          <div className="text-xs text-slate-300"><span className="font-semibold text-white">{emissions.total_emissions_kg_today.toLocaleString()} kg</span> CO₂ today <span className="text-[10px] text-slate-500">(estimated)</span></div>
          <div className="min-w-44 flex-1"><div className="mb-1 flex justify-between text-[10px] text-slate-500"><span>Sea {emissions.emissions_by_mode.sea.toLocaleString()} kg</span><span>Road {emissions.emissions_by_mode.road.toLocaleString()} kg</span></div><div className="flex h-1.5 overflow-hidden rounded-full bg-slate-800"><span className="bg-cyan-400" style={{ width: `${(emissions.emissions_by_mode.sea / Math.max(emissions.total_emissions_kg_today, 1)) * 100}%` }} /><span className="bg-amber-400" style={{ width: `${(emissions.emissions_by_mode.road / Math.max(emissions.total_emissions_kg_today, 1)) * 100}%` }} /></div></div>
          <div className="animate-pulse text-xs text-emerald-300"><span className="font-semibold">{emissions.emissions_avoided_kg.toLocaleString()} kg</span> avoided</div>
        </> : <div className="text-xs text-slate-500">Emissions service unavailable — retrying…</div>}
      </div>
      {connectionStatus !== 'connected' && <div className="mt-2 flex items-center gap-2 text-[10px] text-amber-300"><Activity className="h-3 w-3" /> Live AIS is unavailable; showing simulator or cached data while reconnecting.</div>}
    </section>
  )
}
