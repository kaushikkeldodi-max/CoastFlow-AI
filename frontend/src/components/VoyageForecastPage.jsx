import React, { useEffect, useState } from 'react'
import { AlertTriangle, CloudSun, Clock3, Loader2, MapPin, Route, Ship, Wind, X } from 'lucide-react'

function formatDate(value) {
  if (!value) return 'Not available'
  return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

function Metric({ label, value, tone = 'text-white', icon: Icon }) {
  return <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
    <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
      {Icon && <Icon className="h-4 w-4 text-cyan-400" />}{label}
    </div>
    <div className={`mt-2 text-sm font-semibold ${tone}`}>{value}</div>
  </div>
}

export default function VoyageForecastPage({ vessels, onClose }) {
  const [selectedMmsi, setSelectedMmsi] = useState(vessels[0]?.mmsi || '')
  const [forecast, setForecast] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!selectedMmsi) return
    let cancelled = false
    setLoading(true)
    setError(null)
    fetch(`/api/vessels/${selectedMmsi}/voyage-forecast`)
      .then(async (response) => {
        const raw = await response.text()
        let payload = null
        try { payload = raw ? JSON.parse(raw) : null } catch { throw new Error(`Forecast service returned invalid data (HTTP ${response.status})`) }
        if (!response.ok) throw new Error(payload?.detail || `Forecast unavailable (HTTP ${response.status})`)
        return payload
      })
      .then((payload) => { if (!cancelled) setForecast(payload) })
      .catch((loadError) => { if (!cancelled) setError(loadError.message) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [selectedMmsi])

  return <section className="workspace-surface fixed inset-0 z-[2000] overflow-y-auto bg-slate-950" style={{ backgroundColor: '#020617', opacity: 1 }}>
    <header className="flex items-center justify-between border-b border-slate-800 px-5 py-4 sm:px-8">
      <div className="flex items-center gap-3"><div className="rounded-xl bg-cyan-950 p-2 text-cyan-300"><Route className="h-5 w-5" /></div><div><h2 className="text-lg font-semibold text-white">Voyage Forecast</h2><p className="text-xs text-slate-400">Live tracking, weather outlook, arrival and departure estimates</p></div></div>
      <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close voyage forecast"><X className="h-5 w-5" /></button>
    </header>
    <div className="mx-auto max-w-6xl p-5 sm:p-8">
      <label className="block max-w-xl text-[10px] font-semibold uppercase tracking-wide text-slate-500">Tracked vessel<select value={selectedMmsi} onChange={(event) => setSelectedMmsi(event.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2.5 text-sm font-normal text-white"><option value="">Select a vessel</option>{vessels.map((vessel) => <option key={vessel.mmsi} value={vessel.mmsi}>{vessel.name} · {vessel.mmsi}</option>)}</select></label>
      {!selectedMmsi && <div className="mt-8 rounded-xl border border-dashed border-slate-700 p-10 text-center text-sm text-slate-400">Waiting for live vessel data...</div>}
      {loading && <div className="mt-8 flex items-center justify-center gap-2 p-10 text-xs text-slate-400"><Loader2 className="h-4 w-4 animate-spin" /> Loading voyage forecast...</div>}
      {error && <div className="mt-5 flex items-center gap-2 rounded-lg border border-rose-900 bg-rose-950 p-3 text-xs text-rose-300"><AlertTriangle className="h-4 w-4" />{error}</div>}
      {forecast && !loading && <>
        <div className="mt-6 flex flex-wrap items-center gap-4 rounded-xl border border-slate-700 bg-slate-900 p-4"><Ship className="h-6 w-6 text-cyan-400" /><div><div className="text-sm font-semibold text-white">{forecast.vessel.name}</div><div className="text-xs text-slate-400">{forecast.vessel.destination_port || 'Destination not reported'} · {forecast.tracking_status === 'live' ? 'Live tracking' : 'Cached data'}</div></div><div className="ml-auto flex items-center gap-2 text-xs text-slate-400"><MapPin className="h-4 w-4 text-cyan-400" />{Number(forecast.vessel.lat).toFixed(3)}°, {Number(forecast.vessel.lon).toFixed(3)}°</div></div>
        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Estimated arrival" value={formatDate(forecast.arrival.estimated_at)} icon={Clock3} /><Metric label="Arrival delay" value={`${forecast.arrival.delay_hours.toFixed(2)} hours`} tone={forecast.arrival.delay_hours > 0 ? 'text-amber-300' : 'text-emerald-300'} icon={Route} /><Metric label="Estimated departure" value={formatDate(forecast.departure.estimated_at)} icon={Clock3} /><Metric label="Departure delay" value={`${forecast.departure.delay_hours.toFixed(2)} hours`} tone={forecast.departure.delay_hours > 0 ? 'text-amber-300' : 'text-emerald-300'} icon={Ship} /></div>
        <div className="mt-5 grid gap-4 lg:grid-cols-[1.3fr_1fr]"><article className="rounded-xl border border-slate-800 bg-slate-900 p-5"><div className="flex items-center gap-2 text-sm font-semibold text-white"><CloudSun className="h-5 w-5 text-cyan-400" />Weather outlook</div><p className="mt-3 text-sm leading-relaxed text-slate-300">{forecast.weather.summary}</p><div className="mt-4 flex items-center gap-2 text-xs text-slate-400"><Wind className="h-4 w-4 text-cyan-400" />Risk score: <span className={forecast.weather.risk_score > 0.6 ? 'text-rose-300' : forecast.weather.risk_score > 0.25 ? 'text-amber-300' : 'text-emerald-300'}>{forecast.weather.risk_score.toFixed(2)}</span></div>{forecast.weather.events.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{forecast.weather.events.map((event, index) => <span key={`${event.type}-${index}`} className="rounded-full border border-amber-800 bg-amber-950 px-2.5 py-1 text-[11px] text-amber-200">{event.type} · {event.severity}</span>)}</div>}</article><article className="rounded-xl border border-slate-800 bg-slate-900 p-5"><div className="text-sm font-semibold text-white">Live movement</div><div className="mt-4 grid grid-cols-2 gap-3 text-xs"><Metric label="Speed" value={`${Number(forecast.vessel.speed || 0).toFixed(1)} kn`} icon={Wind} /><Metric label="Heading" value={`${Math.round(forecast.vessel.heading || 0)}°`} icon={Route} /></div><p className="mt-4 text-[11px] leading-relaxed text-slate-500">{forecast.estimate_note}</p></article></div>
      </>}
    </div>
  </section>
}
