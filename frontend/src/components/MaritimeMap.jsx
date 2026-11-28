import React, { useEffect, useMemo, useRef } from 'react';
import L from 'leaflet';
import useEtaPrediction from '../hooks/useEtaPrediction';
import { MapContainer, Marker, Polyline, Popup, TileLayer } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { MUMBAI_JNPT_CENTER } from '../data/ports';

const HEADING_SMOOTHING_ALPHA = 0.45;

function createShipIcon(isSelected = false) {
  const fill = isSelected ? '#38bdf8' : '#22d3ee';
  const stroke = isSelected ? '#ffffff' : '#083344';
  const glow = isSelected
    ? 'drop-shadow(0 0 8px rgba(56,189,248,0.95))'
    : 'drop-shadow(0 0 4px rgba(34,211,238,0.65))';

  return L.divIcon({
    className: 'custom-vessel-icon',
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -12],
    html: `
      <div class="vessel-rotator" style="width:24px;height:24px;display:flex;align-items:center;justify-content:center;filter:${glow};transition:transform 0.6s cubic-bezier(0.22, 1, 0.36, 1);will-change:transform;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 2L18 19L12 15.5L6 19L12 2Z" fill="${fill}" stroke="${stroke}" stroke-width="1.6" stroke-linejoin="round"/>
        </svg>
      </div>
    `,
  });
}

function createTruckIcon() {
  return L.divIcon({
    className: 'custom-truck-icon',
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -14],
    html: '<div style="width:28px;height:28px;border-radius:8px;background:#f59e0b;border:2px solid #fffbeb;display:flex;align-items:center;justify-content:center;box-shadow:0 0 10px rgba(245,158,11,.75)"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#451a03" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h11v10H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/></svg></div>',
  });
}

function TruckMarker({ truck }) {
  const route = (truck.route || []).map((point) => [point.lat, point.lon]);
  return <>
    {route.length > 1 && <Polyline positions={route} pathOptions={{ color: '#f59e0b', weight: 2, dashArray: '6 8', opacity: 0.8 }} />}
    <Marker position={[truck.current_lat, truck.current_lon]} icon={createTruckIcon()} zIndexOffset={700}>
      <Popup>
        <div className="space-y-2 p-3.5 text-xs">
          <div><div className="text-[10px] uppercase tracking-wider text-amber-300">Inland truck</div><h3 className="text-sm font-bold text-white">{truck.name}</h3></div>
          <div className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 space-y-1">
            <div><span className="text-slate-500">Cargo: </span><span className="text-slate-200">{truck.cargo ? `${truck.cargo.type} (${truck.cargo.quantity} ${truck.cargo.unit})` : 'General cargo'}</span></div>
            <div><span className="text-slate-500">Destination: </span><span className="text-amber-200">{truck.destination_warehouse?.name || 'Warehouse'}</span></div>
            <div><span className="text-slate-500">Speed: </span>{Number(truck.speed || 0).toFixed(1)} km/h</div>
            <div><span className="text-slate-500">ETA: </span>{truck.eta ? new Date(truck.eta).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Calculating...'}</div>
          </div>
        </div>
      </Popup>
    </Marker>
  </>;
}

function VesselMarker({ vessel, isSelected, onSelect }) {
  const { data: etaData, loading: etaLoading, error: etaError } = useEtaPrediction(vessel.mmsi);

  const markerRef = useRef(null);
  const smoothedHeadingRef = useRef(null);

  const icon = useMemo(() => createShipIcon(isSelected), [isSelected]);

  useEffect(() => {
    const raw = vessel.heading;
    if (raw !== null && raw !== undefined && Number.isFinite(Number(raw))) {
      const target = ((Number(raw) % 360) + 360) % 360;
      if (smoothedHeadingRef.current === null) {
        // Initialize with the first heading value (normalized)
        smoothedHeadingRef.current = target;
      } else {
        // Compute the shortest angular difference and apply exponential smoothing
        const currentWrapped = ((smoothedHeadingRef.current % 360) + 360) % 360;
        const delta = ((target - currentWrapped + 540) % 360) - 180;
        const step = Math.abs(delta) < 0.25 ? delta : delta * HEADING_SMOOTHING_ALPHA;
        smoothedHeadingRef.current += step;
        // Keep the smoothed heading within 0‑360° to avoid overflow
        smoothedHeadingRef.current = ((smoothedHeadingRef.current % 360) + 360) % 360;
      }
    } else if (smoothedHeadingRef.current === null) {
      smoothedHeadingRef.current = 0;
    }

    const el = markerRef.current?.getElement()?.querySelector('.vessel-rotator');
    if (el) {
      el.style.transform = `rotate(${smoothedHeadingRef.current.toFixed(2)}deg)`;
    }
  }, [vessel.heading, isSelected]);

  return (
    <Marker
      ref={markerRef}
      position={[vessel.lat, vessel.lon]}
      icon={icon}
      zIndexOffset={isSelected ? 1000 : 800}
      eventHandlers={{ click: () => onSelect && onSelect(vessel.mmsi) }}
    >
      <Popup>
        <div className="p-3.5 space-y-2.5 text-xs">
          <div className="pr-4">
            <div className="text-[10px] font-mono uppercase tracking-wider text-cyan-400">
              MMSI {vessel.mmsi}
            </div>
            <h3 className="text-sm font-bold text-white leading-snug mt-0.5">
              {vessel.name}
            </h3>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-lg bg-slate-950/90 border border-slate-800 px-2.5 py-1.5">
              <div className="text-[10px] text-slate-400 uppercase">Speed</div>
              <div className="text-sm font-semibold text-white">
                {formatSpeed(vessel.speed)}
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/90 border border-slate-800 px-2.5 py-1.5">
              <div className="text-[10px] text-slate-400 uppercase">Heading</div>
              <div className="text-sm font-semibold text-white">
                {formatHeading(vessel.heading)}
              </div>
            </div>
          </div>

          <div className="rounded-lg bg-slate-950/90 border border-slate-800 px-2.5 py-2 space-y-1">
            <div className="text-[10px] text-slate-400 uppercase">Destination Port</div>
            <div className="text-xs font-medium text-cyan-300">
              {vessel.destination_port || 'Not Reported'}
            </div>
          </div>

          {/* ETA Prediction Section */}
          <div className="rounded-lg bg-slate-950/90 border border-slate-800 px-2.5 py-2 space-y-1">
            <div className="text-[10px] text-slate-400 uppercase">ETA Delay Prediction</div>
            {etaLoading && <div className="text-xs text-slate-400">Loading…</div>}
            {etaError && <div className="text-xs text-red-400">Error: {etaError}</div>}
            {etaData && (
              <div className="text-sm text-white">
                <div>Delay: {etaData.predicted_delay_hours.toFixed(2)} h</div>
                <div>Confidence: {(etaData.confidence_score * 100).toFixed(0)}%</div>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between text-[10px] text-slate-500 pt-0.5">
            <span>{Number(vessel.lat).toFixed(4)}°N, {Number(vessel.lon).toFixed(4)}°E</span>
            {vessel.last_updated && (
              <span>
                <span>{new Date(vessel.last_updated).toLocaleTimeString()}</span>
              </span>
            )}
          </div>
        </div>
      </Popup>
    </Marker>
  );
}

function createPortIcon(port) {
  const ratio = port.total_berths > 0 ? port.available_berths / port.total_berths : 0;
  let badgeBg = 'rgba(16, 185, 129, 0.2)';
  let badgeBorder = 'rgba(52, 211, 153, 0.7)';
  let badgeText = '#6ee7b7';

  if (port.available_berths === 0) {
    badgeBg = 'rgba(244, 63, 94, 0.22)';
    badgeBorder = 'rgba(251, 113, 133, 0.75)';
    badgeText = '#fda4af';
  } else if (ratio <= 0.25) {
    badgeBg = 'rgba(245, 158, 11, 0.22)';
    badgeBorder = 'rgba(251, 191, 36, 0.75)';
    badgeText = '#fcd34d';
  }

  return L.divIcon({
    className: 'custom-port-icon',
    iconSize: [140, 32],
    iconAnchor: [14, 16],
    popupAnchor: [0, -14],
    html: `
      <div style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap;pointer-events:auto;">
        <div style="width:26px;height:26px;border-radius:9999px;background:#0f172a;border:2px solid #3b82f6;display:flex;align-items:center;justify-content:center;box-shadow:0 0 12px rgba(59,130,246,0.55);">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="5" r="3"/>
            <line x1="12" y1="22" x2="12" y2="8"/>
            <path d="M5 12H2a10 10 0 0 0 20 0h-3"/>
          </svg>
        </div>
        <span style="padding:2px 7px;border-radius:9999px;background:${badgeBg};border:1px solid ${badgeBorder};color:${badgeText};font-size:10px;font-weight:700;backdrop-filter:blur(6px);letter-spacing:0.02em;box-shadow:0 2px 6px rgba(0,0,0,0.45);">
          ${port.code} • ${port.available_berths}/${port.total_berths} Berths
        </span>
      </div>
    `,
  });
}

function createWarehouseIcon(warehouse, isSelected = false) {
  const fill = isSelected ? '#c084fc' : '#a855f7';
  const border = isSelected ? '#f5d0fe' : '#581c87';
  const utilization = warehouse.capacity > 0
    ? Math.round((warehouse.current_utilization / warehouse.capacity) * 100)
    : 0;

  return L.divIcon({
    className: 'custom-warehouse-icon',
    iconSize: [34, 34],
    iconAnchor: [17, 17],
    popupAnchor: [0, -17],
    html: `
      <div style="width:34px;height:34px;border-radius:10px;background:#1e1033;border:2px solid ${border};display:flex;align-items:center;justify-content:center;box-shadow:0 0 ${isSelected ? 16 : 10}px rgba(168,85,247,0.65);position:relative;">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="${fill}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 21V8l9-5 9 5v13"/><path d="M3 10h18M7 21v-7h4v7M13 14h4v7"/>
        </svg>
        <span style="position:absolute;transform:translate(20px,-20px);padding:1px 4px;border-radius:9999px;background:#581c87;color:#f3e8ff;font-size:9px;font-weight:700;">${utilization}%</span>
      </div>
    `,
  });
}

function formatHeading(heading) {
  if (heading === null || heading === undefined) return 'N/A';
  return `${Math.round(heading)}°`;
}

function formatSpeed(speed) {
  if (speed === null || speed === undefined) return 'N/A';
  return `${Number(speed).toFixed(1)} kn`;
}

export default function MaritimeMap({
  ports,
  warehouses = [],
  vessels,
  trucks = [],
  selectedMmsi,
  selectedWarehouseId,
  onSelectVessel,
  onSelectWarehouse,
}) {
  const portIcons = useMemo(() => {
    const map = {};
    ports.forEach((p) => {
      map[p.id] = createPortIcon(p);
    });
    return map;
  }, [ports]);

  const warehouseIcons = useMemo(() => {
    const map = {};
    warehouses.forEach((warehouse) => {
      map[warehouse.id] = createWarehouseIcon(
        warehouse,
        warehouse.id === selectedWarehouseId,
      );
    });
    return map;
  }, [warehouses, selectedWarehouseId]);

  return (
    <MapContainer
      center={MUMBAI_JNPT_CENTER}
      zoom={12}
      minZoom={8}
      maxZoom={18}
      className="h-full w-full z-0"
      zoomControl={true}
    >
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        className="dark-map-tiles"
      />

      {/* Port Markers */}
      {ports.map((port) => (
        <Marker
          key={port.id}
          position={[port.lat, port.lon]}
          icon={portIcons[port.id]}
          zIndexOffset={500}
        >
          <Popup>
            <div className="p-3.5 space-y-2.5 text-xs">
              <div className="flex items-start justify-between pr-4">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-blue-400">
                    Port Terminal • {port.code}
                  </span>
                  <h3 className="text-sm font-bold text-white leading-snug mt-0.5">
                    {port.name}
                  </h3>
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/90 border border-slate-800 p-2.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Available Berths</span>
                  <span className="font-bold text-emerald-400">
                    {port.available_berths} / {port.total_berths}
                  </span>
                </div>
                <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-500 rounded-full"
                    style={{ width: `${(port.available_berths / port.total_berths) * 100}%` }}
                  />
                </div>
                <div className="flex items-center justify-between text-[11px] text-slate-500">
                  <span>Occupancy: {(1 - port.available_berths / port.total_berths) * 100}%</span>
                  <span>
                    {port.lat.toFixed(4)}°N, {port.lon.toFixed(4)}°E
                  </span>
                </div>
              </div>
            </div>
          </Popup>
        </Marker>
      ))}

      {/* Warehouse markers */}
      {warehouses.map((warehouse) => {
        const utilization = warehouse.capacity > 0
          ? Math.round((warehouse.current_utilization / warehouse.capacity) * 100)
          : 0;

        return (
          <Marker
            key={warehouse.id}
            position={[warehouse.lat, warehouse.lon]}
            icon={warehouseIcons[warehouse.id]}
            zIndexOffset={warehouse.id === selectedWarehouseId ? 950 : 450}
            eventHandlers={{
              click: () => onSelectWarehouse && onSelectWarehouse(warehouse.id),
            }}
          >
            <Popup>
              <div className="p-3.5 space-y-2.5 text-xs">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-purple-400">
                    Distribution center
                  </span>
                  <h3 className="text-sm font-bold text-white leading-snug mt-0.5">
                    {warehouse.name}
                  </h3>
                </div>
                <div className="rounded-lg bg-slate-950/90 border border-slate-800 p-2.5 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Utilization</span>
                    <span className="font-bold text-purple-300">{utilization}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-purple-500 rounded-full"
                      style={{ width: `${Math.min(utilization, 100)}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <span>{warehouse.current_utilization} / {warehouse.capacity} units</span>
                    <span>{warehouse.lat.toFixed(3)}°, {warehouse.lon.toFixed(3)}°</span>
                  </div>
                </div>
              </div>
            </Popup>
          </Marker>
        );
      })}

      {/* Live Vessel Markers */}
      {/* Inland truck routes and live markers */}
      {trucks.map((truck) => <TruckMarker key={truck.id} truck={truck} />)}

      {vessels.map((vessel) => (
        <VesselMarker
          key={vessel.mmsi}
          vessel={vessel}
          isSelected={vessel.mmsi === selectedMmsi}
          onSelect={onSelectVessel}
        />
      ))}
    </MapContainer>
  );
}
