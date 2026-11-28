import React from 'react'
import { Waves, Radio, Ship, Truck, Anchor, Package, SlidersHorizontal, Bell, Users, PackageCheck, Route } from 'lucide-react'

const STATUS_STYLES = {
  connected: {
    dot: 'bg-emerald-400',
    ping: 'bg-emerald-400 animate-ping',
    badge: 'bg-emerald-950/70 border-emerald-800/80 text-emerald-300',
    label: 'Live Connected',
  },
  connecting: {
    dot: 'bg-amber-400',
    ping: 'bg-amber-400 animate-ping',
    badge: 'bg-amber-950/70 border-amber-800/80 text-amber-300',
    label: 'Connecting...',
  },
  disconnected: {
    dot: 'bg-rose-500',
    ping: 'bg-rose-500',
    badge: 'bg-rose-950/70 border-rose-800/80 text-rose-300',
    label: 'Disconnected',
  },
}

export default function Header({
  connectionStatus,
  streamMode,
  vesselCount,
  truckCount,
  portCount,
  onToggleVessels,
  onToggleTrucks,
  onTogglePorts,
  onToggleStreamInfo,
  onToggleWarehouses,
  onToggleSimulator,
  onToggleAlerts,
  onToggleContacts,
  onToggleCargo,
  onToggleVoyage,
  onToggleRouteOptimization,
  alertCount,
  activePanel,
}) {
  const status = STATUS_STYLES[connectionStatus] || STATUS_STYLES.disconnected

  return (
    <header className="h-14 flex-shrink-0 border-b border-slate-800 bg-slate-950 px-4 sm:px-6 flex items-center justify-between z-[1000]">
      {/* Left: Brand */}
      <div className="flex items-center space-x-3">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
          <Waves className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="font-bold text-base sm:text-lg tracking-tight text-white">
              CoastFlow <span className="text-cyan-400">AI</span>
            </h1>
            <span className="hidden sm:inline-block text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400 font-semibold">
              Mumbai / JNPT
            </span>
          </div>
        </div>
      </div>

      {/* Right: Telemetry & Live Connection Indicator */}
      <div className="flex min-w-0 items-center space-x-2.5 overflow-x-auto sm:space-x-3">
        <button
          type="button"
          onClick={onToggleVessels}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'vessels'
            ? 'bg-cyan-950/70 border-cyan-700 text-cyan-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <Ship className="w-3.5 h-3.5 text-cyan-400" />
          <span className="font-semibold text-white">{vesselCount}</span>
          <span className="text-slate-400">Vessels</span>
        </button>
        <button
          type="button"
          onClick={onToggleVoyage}
          className={`flex flex-shrink-0 items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'voyage'
            ? 'bg-cyan-950 border-cyan-700 text-cyan-200'
            : 'bg-slate-900 border-slate-800 hover:bg-slate-800'
            }`}
        >
          <Route className="w-3.5 h-3.5 text-cyan-400" />
          <span className="text-slate-200">Voyage Tracker</span>
        </button>
        <button
          type="button"
          onClick={onToggleRouteOptimization}
          className={`flex flex-shrink-0 items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'route-optimization' ? 'bg-amber-950 border-amber-700 text-amber-200' : 'bg-slate-900 border-slate-800 hover:bg-slate-800'}`}
        >
          <Route className="w-3.5 h-3.5 text-amber-400" />
          <span className="text-slate-200">Route Optimizer</span>
        </button>
        <button
          type="button"
          onClick={onToggleTrucks}
          className={`flex flex-shrink-0 items-center space-x-1.5 rounded-lg border px-2.5 py-1 text-xs text-slate-300 transition-colors ${activePanel === 'trucks' ? 'bg-amber-950 border-amber-700 text-amber-200' : 'bg-slate-900 border-slate-800 hover:bg-slate-800'}`}
        >
          <Truck className="h-3.5 w-3.5 text-amber-400" />
          <span className="font-semibold text-white">{truckCount}</span>
          <span className="text-slate-400">Trucks</span>
        </button>
        <button
          type="button"
          onClick={onToggleSimulator}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'simulator'
            ? 'bg-amber-950/70 border-amber-700 text-amber-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <SlidersHorizontal className="w-3.5 h-3.5 text-amber-300" />
          <span className="text-slate-400">Simulator</span>
        </button>
        <button
          type="button"
          onClick={onToggleAlerts}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'alerts'
            ? 'bg-rose-950/70 border-rose-700 text-rose-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <Bell className="w-3.5 h-3.5 text-rose-300" />
          <span className="font-semibold text-white">{alertCount}</span>
          <span className="text-slate-400">Alerts</span>
        </button>
        <button
          type="button"
          onClick={onToggleContacts}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'contacts'
            ? 'bg-cyan-950/70 border-cyan-700 text-cyan-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <Users className="w-3.5 h-3.5 text-cyan-400" />
          <span className="text-slate-400">Contacts</span>
        </button>
        <button
          type="button"
          onClick={onToggleCargo}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'cargo'
            ? 'bg-emerald-950/70 border-emerald-700 text-emerald-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <PackageCheck className="w-3.5 h-3.5 text-emerald-400" />
          <span className="text-slate-400">Cargo</span>
        </button>
        <button
          type="button"
          onClick={onTogglePorts}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'ports'
            ? 'bg-blue-950/70 border-blue-700 text-blue-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <Anchor className="w-3.5 h-3.5 text-blue-400" />
          <span className="font-semibold text-white">{portCount}</span>
          <span className="text-slate-400">Ports</span>
        </button>
        <button
          type="button"
          onClick={onToggleWarehouses}
          className={`hidden md:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-xs text-slate-300 transition-colors ${activePanel === 'warehouses'
            ? 'bg-purple-950/70 border-purple-700 text-purple-200'
            : 'bg-slate-900/90 border-slate-800 hover:bg-slate-800/90'
            }`}
        >
          <Package className="w-3.5 h-3.5 text-purple-400" />
          <span className="text-slate-400">Storage</span>
        </button>

        {streamMode && (
          <button
            type="button"
            onClick={onToggleStreamInfo}
            className={`hidden sm:flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-[11px] font-mono uppercase tracking-wide transition-colors ${activePanel === 'stream'
              ? 'bg-cyan-950/70 border-cyan-700 text-cyan-200'
              : 'bg-slate-900/90 border-slate-800 text-cyan-300 hover:bg-slate-800/90'
              }`}
          >
            <Radio className="w-3 h-3 text-cyan-400" />
            <span>{streamMode === 'aisstream' ? 'AISStream Live' : 'AIS Simulator'}</span>
          </button>
        )}

        <div
          className={`flex items-center space-x-2 px-3 py-1 rounded-full border text-xs font-medium ${status.badge}`}
        >
          <span className="relative flex h-2 w-2">
            <span
              className={`absolute inline-flex h-full w-full rounded-full opacity-75 ${status.ping}`}
            />
            <span className={`relative inline-flex rounded-full h-2 w-2 ${status.dot}`} />
          </span>
          <span>{status.label}</span>
        </div>
      </div>
    </header>
  )
}
