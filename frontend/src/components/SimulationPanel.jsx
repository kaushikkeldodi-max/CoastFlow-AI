import React, { useMemo, useState } from 'react'
import { AlertTriangle, Loader2, Play, SlidersHorizontal, X } from 'lucide-react'
import { recordRecommendationApplied } from './DashboardSummary'

const SCENARIOS = [
  { value: 'cyclone', label: 'Cyclone', description: 'Reduce vessel speed and berth availability.' },
  { value: 'port_closure', label: 'Port closure', description: 'Close a port and reroute affected vessels.' },
  { value: 'crane_failure', label: 'Crane failure', description: 'Remove berth handling capacity.' },
  { value: 'vessel_bunching', label: 'Vessel bunching', description: 'Concentrate arrivals near one port.' },
  { value: 'demand_spike', label: 'Demand spike', description: 'Increase warehouse utilization.' },
]

function Metric({ label, before, after, suffix = '' }) {
  const delta = after - before
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5">
      <div className="text-[10px] uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 flex items-end justify-between gap-2">
        <div className="text-sm font-semibold text-white">
          {before.toFixed(1)} <span className="text-slate-500">→</span> {after.toFixed(1)}{suffix}
        </div>
        <div className={`text-[10px] font-semibold ${delta > 0 ? 'text-rose-300' : 'text-emerald-300'}`}>
          {delta >= 0 ? '+' : ''}{delta.toFixed(1)}
        </div>
      </div>
    </div>
  )
}

export default function SimulationPanel({ ports, warehouses, onClose }) {
  const [scenarioType, setScenarioType] = useState('cyclone')
  const [form, setForm] = useState({
    portId: '',
    warehouseId: '',
    increasePct: 25,
    berthsAffected: 1,
    vesselsAffected: 3,
  })
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [appliedRecommendation, setAppliedRecommendation] = useState(null)

  const selectedScenario = useMemo(
    () => SCENARIOS.find((scenario) => scenario.value === scenarioType),
    [scenarioType],
  )

  const updateForm = (key, value) => setForm((previous) => ({ ...previous, [key]: value }))

  const runSimulation = async () => {
    setLoading(true)
    setError(null)
    try {
      const parameters = {}
      if (['port_closure', 'crane_failure', 'vessel_bunching'].includes(scenarioType)) {
        parameters.port_id = form.portId || ports[0]?.id
      }
      if (scenarioType === 'crane_failure') parameters.berths_affected = Number(form.berthsAffected)
      if (scenarioType === 'vessel_bunching') parameters.vessels_affected = Number(form.vesselsAffected)
      if (scenarioType === 'demand_spike') {
        parameters.warehouse_id = form.warehouseId || warehouses[0]?.id
        parameters.increase_pct = Number(form.increasePct)
      }

      const response = await fetch('/api/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scenario_type: scenarioType, parameters }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`)
      setResult(payload)
    } catch (err) {
      setError(err.message)
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <aside className="absolute top-16 right-4 z-[950] w-[min(92vw,30rem)] max-h-[calc(100vh-5rem)] overflow-y-auto rounded-xl border border-slate-800/90 bg-slate-950/95 p-4 shadow-2xl backdrop-blur-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <SlidersHorizontal className="h-4 w-4 text-amber-300" />
            Scenario Simulator
          </div>
          <p className="mt-1 text-[11px] text-slate-400">Run an isolated what-if analysis against the current system state.</p>
        </div>
        <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close simulator">
          <X className="h-4 w-4" />
        </button>
      </div>

      <label className="mt-4 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
        Scenario
        <select
          value={scenarioType}
          onChange={(event) => { setScenarioType(event.target.value); setResult(null); setError(null) }}
          className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white outline-none focus:border-amber-400"
        >
          {SCENARIOS.map((scenario) => <option key={scenario.value} value={scenario.value}>{scenario.label}</option>)}
        </select>
      </label>
      <p className="mt-1 text-[11px] text-slate-400">{selectedScenario.description}</p>

      {['port_closure', 'crane_failure', 'vessel_bunching'].includes(scenarioType) && (
        <label className="mt-3 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
          Target port
          <select value={form.portId} onChange={(event) => updateForm('portId', event.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white">
            <option value="">Nearest / default port</option>
            {ports.map((port) => <option key={port.id} value={port.id}>{port.name}</option>)}
          </select>
        </label>
      )}

      {scenarioType === 'crane_failure' && (
        <NumberField label="Berths affected" value={form.berthsAffected} onChange={(value) => updateForm('berthsAffected', value)} />
      )}
      {scenarioType === 'vessel_bunching' && (
        <NumberField label="Vessels affected" value={form.vesselsAffected} onChange={(value) => updateForm('vesselsAffected', value)} />
      )}
      {scenarioType === 'demand_spike' && (
        <>
          <label className="mt-3 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
            Target warehouse
            <select value={form.warehouseId} onChange={(event) => updateForm('warehouseId', event.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white">
              <option value="">All warehouses</option>
              {warehouses.map((warehouse) => <option key={warehouse.id} value={warehouse.id}>{warehouse.name}</option>)}
            </select>
          </label>
          <NumberField label="Demand increase (%)" value={form.increasePct} onChange={(value) => updateForm('increasePct', value)} />
        </>
      )}

      <button type="button" onClick={runSimulation} disabled={loading} className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg bg-amber-400 px-3 py-2 text-xs font-bold text-slate-950 transition hover:bg-amber-300 disabled:cursor-wait disabled:opacity-60">
        {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
        {loading ? 'Running scenario...' : 'Run simulation'}
      </button>

      {error && <div className="mt-3 rounded-lg border border-rose-900/70 bg-rose-950/30 p-2.5 text-xs text-rose-300">{error}</div>}

      {result && (
        <div className="mt-4 space-y-3 border-t border-slate-800 pt-3">
          <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Before → after</div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <Metric label="Average delay" before={result.before.average_delay_hours} after={result.after.average_delay_hours} suffix=" h" />
            <Metric label="Berth utilization" before={result.before.berth_utilization_pct} after={result.after.berth_utilization_pct} suffix="%" />
            <Metric label="Warehouse overflow risk" before={result.before.warehouse_overflow_risk_pct} after={result.after.warehouse_overflow_risk_pct} suffix="%" />
            <Metric label="Average weather risk" before={result.before.average_risk_score} after={result.after.average_risk_score} suffix="" />
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-2.5 text-[11px] text-slate-300">
            {result.summary.map((note) => <div key={note}>• {note}</div>)}
          </div>
          <div>
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-white"><AlertTriangle className="h-3.5 w-3.5 text-amber-300" /> Ranked response options</div>
            <div className="space-y-2">
              {result.recommendations.map((recommendation) => (
                <div key={recommendation.rank} className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5">
                  <div className="flex items-start justify-between gap-2"><div className="flex gap-2 text-xs font-semibold text-white"><span className="text-amber-300">{recommendation.rank}.</span>{recommendation.title}</div><button type="button" disabled={appliedRecommendation === recommendation.rank} onClick={() => { recordRecommendationApplied(recommendation); setAppliedRecommendation(recommendation.rank) }} className="flex-shrink-0 rounded border border-emerald-800/70 px-2 py-1 text-[10px] text-emerald-300 hover:bg-emerald-950/50 disabled:cursor-default disabled:opacity-70">{appliedRecommendation === recommendation.rank ? 'Applied' : 'Apply'}</button></div>
                  <div className="mt-1 text-[10px] text-slate-400">Time: {recommendation.estimated_time} · Cost: {recommendation.estimated_cost} · Safety: {recommendation.safety_tradeoff}</div>
                  <div className="mt-1 text-[10px] text-slate-500">{recommendation.tradeoff}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}

function NumberField({ label, value, onChange }) {
  return (
    <label className="mt-3 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
      {label}
      <input type="number" min="1" value={value} onChange={(event) => onChange(event.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white" />
    </label>
  )
}
