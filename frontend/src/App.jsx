import React, { useMemo, useState } from 'react'
import { ChevronDown, ChevronUp, Navigation, Ship, Truck, Anchor, Radio, X, Package } from 'lucide-react'
import Header from './components/Header'
import MaritimeMap from './components/MaritimeMap'
import DemandChart from './components/DemandChart'
import SimulationPanel from './components/SimulationPanel'
import AlertPanel from './components/AlertPanel'
import ContactsPage from './components/ContactsPage'
import { PORTS } from './data/ports'
import { WAREHOUSES } from './data/warehouses'
import { useVesselStream } from './hooks/useVesselStream'
import DashboardSummary from './components/DashboardSummary'
import CargoEvidencePage from './components/CargoEvidencePage'
import VoyageForecastPage from './components/VoyageForecastPage'
import RouteOptimizationPage from './components/RouteOptimizationPage'
import useTruckStream from './hooks/useTruckStream'

const ROLE_FOCUS = {
  'Port Ops': { showPorts: true, showWarehouses: false, showVessels: true, alertTerms: null },
  'Shipping Line': { showPorts: true, showWarehouses: false, showVessels: true, alertTerms: null },
  Warehouse: { showPorts: false, showWarehouses: true, showVessels: false, alertTerms: ['warehouse', 'storage', 'demand', 'cargo', 'overflow'] },
  Trucking: { showPorts: false, showWarehouses: true, showVessels: false, alertTerms: ['truck', 'trucking', 'gate', 'road', 'cargo', 'warehouse'] },
}

export default function App() {
  const { vessels, connectionStatus, streamMode, alerts, alertsLoading, alertsError, reloadAlerts } = useVesselStream()
  const { trucks } = useTruckStream()
  const [selectedMmsi, setSelectedMmsi] = useState(null)
  const [panelOpen, setPanelOpen] = useState(true)
  const [activePanel, setActivePanel] = useState(null) // 'vessels' | 'ports' | 'stream' | 'warehouses' | null
  const [selectedWarehouseId, setSelectedWarehouseId] = useState(null)
  const [stakeholderRole, setStakeholderRole] = useState('Port Ops')
  const roleFocus = ROLE_FOCUS[stakeholderRole]
  const visiblePorts = roleFocus.showPorts ? PORTS : []
  const visibleWarehouses = roleFocus.showWarehouses ? WAREHOUSES : []
  const visibleVessels = roleFocus.showVessels ? vessels : []
  const relevantAlerts = useMemo(() => {
    if (!roleFocus.alertTerms) return alerts
    return alerts.filter((alert) => {
      const text = `${alert.type || ''} ${alert.description || ''} ${alert.reason || ''}`.toLowerCase()
      return roleFocus.alertTerms.some((term) => text.includes(term))
    })
  }, [alerts, roleFocus])

  const toggleActivePanel = (panel) => {
    setActivePanel((prev) => (prev === panel ? null : panel))
  }

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-slate-950 text-slate-100">
      <Header
        connectionStatus={connectionStatus}
        streamMode={streamMode}
        vesselCount={visibleVessels.length}
        truckCount={trucks.length}
        portCount={visiblePorts.length}
        activePanel={activePanel}
        onToggleVessels={() => {
          toggleActivePanel('vessels')
          setPanelOpen(true)
        }}
        onToggleTrucks={() => toggleActivePanel('trucks')}
        onTogglePorts={() => toggleActivePanel('ports')}
        onToggleStreamInfo={() => toggleActivePanel('stream')}
        onToggleWarehouses={() => toggleActivePanel('warehouses')}
        onToggleSimulator={() => toggleActivePanel('simulator')}
        onToggleAlerts={() => toggleActivePanel('alerts')}
        onToggleContacts={() => toggleActivePanel('contacts')}
        onToggleCargo={() => toggleActivePanel('cargo')}
        onToggleVoyage={() => toggleActivePanel('voyage')}
        onToggleRouteOptimization={() => toggleActivePanel('route-optimization')}
        alertCount={relevantAlerts.length}
      />

      <DashboardSummary
        role={stakeholderRole}
        onRoleChange={(nextRole) => { setStakeholderRole(nextRole); setActivePanel(null); setSelectedWarehouseId(null) }}
        vesselCount={visibleVessels.length}
        alertCount={relevantAlerts.length}
        connectionStatus={connectionStatus}
      />

      <main className="relative min-h-0 flex-1 w-full h-full">
        <MaritimeMap
          ports={visiblePorts}
          warehouses={visibleWarehouses}
          trucks={trucks}
          vessels={visibleVessels}
          selectedMmsi={selectedMmsi}
          selectedWarehouseId={selectedWarehouseId}
          onSelectVessel={setSelectedMmsi}
          onSelectWarehouse={(warehouseId) => {
            setSelectedWarehouseId(warehouseId)
            setActivePanel('warehouses')
          }}
        />

        {activePanel === 'contacts' && <ContactsPage onClose={() => setActivePanel(null)} />}

        {activePanel === 'cargo' && <CargoEvidencePage vessels={vessels} onClose={() => setActivePanel(null)} />}

        {activePanel === 'voyage' && <VoyageForecastPage vessels={vessels} onClose={() => setActivePanel(null)} />}

        {activePanel === 'route-optimization' && <RouteOptimizationPage onClose={() => setActivePanel(null)} />}

        {activePanel === 'simulator' && (
          <SimulationPanel
            ports={visiblePorts}
            warehouses={visibleWarehouses}
            onClose={() => setActivePanel(null)}
          />
        )}

        {activePanel === 'alerts' && (
          <AlertPanel alerts={relevantAlerts} alertsLoading={alertsLoading} alertsError={alertsError} onRetry={reloadAlerts} onClose={() => setActivePanel(null)} />
        )}

        {activePanel === 'trucks' && (
          <aside className="absolute top-16 right-4 z-[950] w-80 sm:w-96 rounded-xl border border-slate-700 bg-slate-950 shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5 text-xs font-semibold text-slate-200">
              <div className="flex items-center gap-2"><Truck className="h-4 w-4 text-amber-400" /><span>Inland Trucks</span><span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">{trucks.length}</span></div>
              <button onClick={() => setActivePanel(null)} className="text-slate-400 hover:text-white"><X className="h-4 w-4" /></button>
            </div>
            <div className="max-h-96 divide-y divide-slate-800/70 overflow-y-auto">
              {trucks.length === 0 && <div className="p-5 text-center text-xs text-slate-500">Waiting for truck simulator updates...</div>}
              {trucks.map((truck) => <div key={truck.id} className="p-3.5">
                <div className="flex items-start justify-between gap-3"><div><div className="text-xs font-semibold text-white">{truck.name}</div><div className="mt-1 text-[11px] text-slate-400">{truck.cargo?.type || 'General cargo'} · {truck.destination_warehouse?.name || 'Warehouse'}</div></div><span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${truck.status === 'delivered' ? 'bg-emerald-950 text-emerald-300' : 'bg-amber-950 text-amber-300'}`}>{truck.status.replace('_', ' ')}</span></div>
                <div className="mt-3 grid grid-cols-3 gap-2 text-[11px]"><div><div className="text-slate-600">Speed</div><div className="text-slate-300">{Number(truck.speed || 0).toFixed(1)} km/h</div></div><div><div className="text-slate-600">ETA</div><div className="text-slate-300">{truck.eta ? new Date(truck.eta).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '--'}</div></div><div><div className="text-slate-600">From</div><div className="truncate text-slate-300">{truck.origin_port}</div></div></div>
              </div>)}
            </div>
          </aside>
        )}

        {/* AIS Simulator / Stream Info Popover */}
        {activePanel === 'stream' && (
          <div className="absolute top-16 right-4 z-[950] w-72 rounded-xl bg-slate-950 border border-slate-700 shadow-2xl p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2 text-sm font-semibold text-white">
                <Radio className="w-4 h-4 text-cyan-400" />
                <span>Data Source</span>
              </div>
              <button onClick={() => setActivePanel(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              {streamMode === 'aisstream' ? (
                <>
                  Currently receiving <span className="text-cyan-300 font-semibold">live AIS data</span> from
                  AISStream.io for vessels near Mumbai / JNPT.
                </>
              ) : (
                <>
                  Live AIS feed unavailable — running on the{' '}
                  <span className="text-amber-300 font-semibold">built-in simulator</span>, which generates
                  realistic vessel movement so the dashboard keeps working.
                </>
              )}
            </p>
          </div>
        )}

        {/* Ports Panel */}
        {activePanel === 'ports' && (
          <aside className="absolute top-16 right-4 z-[950] w-72 sm:w-80 rounded-xl bg-slate-950 border border-slate-700 shadow-2xl overflow-hidden">
            <div className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-semibold text-slate-200 border-b border-slate-800/80">
              <div className="flex items-center space-x-2">
                <Anchor className="w-4 h-4 text-blue-400" />
                <span>Ports</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-blue-300">
                  {PORTS.length}
                </span>
              </div>
              <button onClick={() => setActivePanel(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="max-h-72 overflow-y-auto divide-y divide-slate-800/60">
              {visiblePorts.map((port) => (
                <div key={port.id || port.name} className="px-3.5 py-2.5">
                  <div className="text-xs font-semibold text-white truncate">{port.name}</div>
                  <div className="text-[11px] text-slate-400">
                    {port.available_berths ?? '--'} / {port.total_berths ?? '--'} berths available
                  </div>
                </div>
              ))}
            </div>
          </aside>
        )}

        {/* Warehouses Panel */}
        {activePanel === 'warehouses' && (
          <aside className="absolute top-16 right-4 z-[950] w-80 sm:w-96 rounded-xl bg-slate-950 border border-slate-700 shadow-2xl overflow-hidden">
            <div className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-semibold text-slate-200 border-b border-slate-800/80">
              <div className="flex items-center space-x-2">
                <Package className="w-4 h-4 text-purple-400" />
                <span>Storage &amp; Warehouses</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-purple-300">
                  {WAREHOUSES.length}
                </span>
              </div>
              <button
                onClick={() => {
                  setActivePanel(null)
                  setSelectedWarehouseId(null)
                }}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="max-h-96 overflow-y-auto">
              <div className="divide-y divide-slate-800/60">
                {WAREHOUSES.map((wh) => {
                  const isSelected = wh.id === selectedWarehouseId
                  const utilizationPct = Math.round((wh.current_utilization / wh.capacity) * 100)
                  return (
                    <button
                      key={wh.id}
                      type="button"
                      onClick={() => setSelectedWarehouseId(isSelected ? null : wh.id)}
                      className={`w-full text-left px-3.5 py-2.5 hover:bg-slate-900/90 transition ${isSelected ? 'bg-purple-950/40 border-l-2 border-l-purple-400' : ''
                        }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="text-xs font-semibold text-white">{wh.name}</div>
                        <div className="text-[11px] text-slate-400">
                          {wh.current_utilization} / {wh.capacity} ({utilizationPct}%)
                        </div>
                      </div>
                    </button>
                  )
                })}
              </div>

              {selectedWarehouseId != null && (
                <div className="p-3.5 border-t border-slate-800/80">
                  <div className="text-[11px] text-slate-400 mb-2">
                    14-day demand forecast
                  </div>
                  <DemandChart warehouseId={selectedWarehouseId} />
                </div>
              )}
            </div>
          </aside>
        )}

        {/* Floating Live Vessel Telemetry Overlay */}
        <aside className="absolute bottom-4 left-4 z-[900] w-72 sm:w-80 rounded-xl bg-slate-950 border border-slate-700 shadow-2xl overflow-hidden">
          <button
            type="button"
            onClick={() => setPanelOpen((prev) => !prev)}
            className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-semibold text-slate-200 hover:bg-slate-900/80 transition"
          >
            <div className="flex items-center space-x-2">
              <Ship className="w-4 h-4 text-cyan-400" />
              <span>Live Vessel Feed</span>
              <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-cyan-300">
                {visibleVessels.length}
              </span>
            </div>
            {panelOpen ? (
              <ChevronDown className="w-4 h-4 text-slate-400" />
            ) : (
              <ChevronUp className="w-4 h-4 text-slate-400" />
            )}
          </button>

          {panelOpen && (
            <div className="max-h-56 overflow-y-auto border-t border-slate-800/80 divide-y divide-slate-800/60">
              {visibleVessels.length === 0 ? (
                <div className="p-4 text-center text-xs text-slate-400">
                  {connectionStatus === 'connected'
                    ? 'Waiting for vessel position reports...'
                    : 'Connecting to /ws/vessels stream...'}
                </div>
              ) : (
                visibleVessels.map((vessel) => {
                  const isSelected = vessel.mmsi === selectedMmsi
                  return (
                    <button
                      key={vessel.mmsi}
                      type="button"
                      onClick={() => setSelectedMmsi(vessel.mmsi)}
                      className={`w-full text-left px-3.5 py-2.5 flex items-center justify-between hover:bg-slate-900/90 transition ${isSelected ? 'bg-cyan-950/40 border-l-2 border-l-cyan-400' : ''
                        }`}
                    >
                      <div className="min-w-0 pr-2">
                        <div className="text-xs font-semibold text-white truncate">
                          {vessel.name}
                        </div>
                        <div className="text-[11px] text-slate-400 truncate">
                          {vessel.destination_port || `MMSI ${vessel.mmsi}`}
                        </div>
                      </div>
                      <div className="flex-shrink-0 text-right font-mono text-[11px]">
                        <div className="text-cyan-300 font-semibold">
                          {vessel.speed != null ? `${Number(vessel.speed).toFixed(1)} kn` : '--'}
                        </div>
                        <div className="text-slate-500 flex items-center justify-end gap-1">
                          <Navigation
                            className="w-2.5 h-2.5"
                            style={{
                              transform: `rotate(${vessel.heading || 0}deg)`,
                            }}
                          />
                          <span>
                            {vessel.heading != null ? `${Math.round(vessel.heading)}°` : '--'}
                          </span>
                        </div>
                      </div>
                    </button>
                  )
                })
              )}
            </div>
          )}
        </aside>
      </main>
    </div>
  )
}
