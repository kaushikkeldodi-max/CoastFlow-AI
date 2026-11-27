import React, { useState, useEffect } from 'react'
import {
  Waves,
  Activity,
  Radio,
  Database,
  Cpu,
  Layers,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Anchor,
  Compass,
  ArrowUpRight
} from 'lucide-react'

export default function App() {
  const [healthData, setHealthData] = useState(null)
  const [healthLoading, setHealthLoading] = useState(false)
  const [healthError, setHealthError] = useState(null)

  const [wsConnected, setWsConnected] = useState(false)
  const [wsMessages, setWsMessages] = useState([])
  const [socket, setSocket] = useState(null)

  // Fetch /api/health
  const checkHealth = async () => {
    setHealthLoading(true)
    setHealthError(null)
    try {
      const res = await fetch('/api/health')
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      setHealthData(data)
    } catch (err) {
      setHealthError(err.message || 'Failed to connect to backend')
    } finally {
      setHealthLoading(false)
    }
  }

  // Connect WebSocket
  const toggleWebSocket = () => {
    if (socket) {
      socket.close()
      setSocket(null)
      setWsConnected(false)
      return
    }

    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrl = `${protocol}//${window.location.host}/ws`
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        setWsConnected(true)
        setWsMessages(prev => [
          { time: new Date().toLocaleTimeString(), text: 'Connected to CoastFlow WebSocket server' },
          ...prev.slice(0, 8)
        ])
      }

      ws.onmessage = (event) => {
        try {
          const parsed = JSON.parse(event.data)
          setWsMessages(prev => [
            { time: new Date().toLocaleTimeString(), text: JSON.stringify(parsed, null, 2) },
            ...prev.slice(0, 8)
          ])
        } catch {
          setWsMessages(prev => [
            { time: new Date().toLocaleTimeString(), text: event.data },
            ...prev.slice(0, 8)
          ])
        }
      }

      ws.onclose = () => {
        setWsConnected(false)
        setSocket(null)
      }

      ws.onerror = () => {
        setWsConnected(false)
      }

      setSocket(ws)
    } catch (err) {
      console.error('WS Connection error:', err)
    }
  }

  const sendWsPing = () => {
    if (socket && wsConnected) {
      socket.send(JSON.stringify({ type: 'ping' }))
    }
  }

  const simulateVesselPacket = () => {
    if (socket && wsConnected) {
      socket.send(JSON.stringify({
        type: 'simulate_feed',
        mmsi: '368924000',
        ship_name: 'COASTAL DEFENDER',
      }))
    }
  }

  useEffect(() => {
    checkHealth()
  }, [])

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      {/* Top Navigation */}
      <header className="border-b border-slate-800 bg-slate-900/60 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <Waves className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-lg tracking-tight bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
                  CoastFlow AI
                </span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-cyan-950 border border-cyan-800 text-cyan-400 font-mono">
                  v0.1.0
                </span>
              </div>
              <p className="text-xs text-slate-400">Maritime Intelligence & Coastal Flow Prediction</p>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            <div className="hidden md:flex items-center space-x-2 text-xs">
              <span className={`inline-block w-2.5 h-2.5 rounded-full ${healthData?.status === 'healthy' ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
              <span className="text-slate-400">Backend:</span>
              <span className="text-slate-200 font-medium">{healthData?.status || 'Connecting...'}</span>
            </div>

            <button
              onClick={checkHealth}
              disabled={healthLoading}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 transition-colors border border-slate-700"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${healthLoading ? 'animate-spin' : ''}`} />
              <span>Ping Health</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Hero Section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-b from-slate-900 to-slate-950 border border-slate-800 p-8 shadow-2xl">
          <div className="absolute top-0 right-0 -mt-10 -mr-10 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
          <div className="relative z-10 max-w-3xl">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-cyan-950/80 border border-cyan-800/80 text-cyan-300 text-xs font-medium mb-4">
              <Compass className="w-3.5 h-3.5" />
              <span>Spatial PostGIS + Real-time AIS + Hydrodynamic ML</span>
            </div>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight mb-3">
              Intelligent Maritime Telemetry & Coastal Dynamics
            </h1>
            <p className="text-slate-400 text-sm sm:text-base leading-relaxed mb-6">
              CoastFlow AI merges live AIS vessel streams, geospatial PostgreSQL/PostGIS querying, and deep-learning models to predict vessel trajectory anomalies, ETA forecasts, and near-shore hydrodynamic current vectors.
            </p>
            <div className="flex flex-wrap gap-3">
              <a
                href="/docs"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold shadow-lg shadow-cyan-600/25 transition"
              >
                <span>FastAPI Swagger Docs</span>
                <ArrowUpRight className="w-3.5 h-3.5" />
              </a>
              <a
                href="#websocket-stream"
                className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-semibold transition"
              >
                <Radio className="w-3.5 h-3.5 text-cyan-400" />
                <span>Test WebSocket Stream</span>
              </a>
            </div>
          </div>
        </div>

        {/* System Architecture Highlights */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-slate-700 transition">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Storage Engine</span>
              <Database className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-lg font-bold text-white">PostgreSQL + PostGIS</div>
            <p className="text-xs text-slate-400 mt-1">Spatial indexing & geometry queries with GiST indexes</p>
          </div>

          <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-slate-700 transition">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Backend Core</span>
              <Activity className="w-5 h-5 text-cyan-400" />
            </div>
            <div className="text-lg font-bold text-white">FastAPI Async</div>
            <p className="text-xs text-slate-400 mt-1">High-throughput ASGI endpoints & WebSocket handling</p>
          </div>

          <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-slate-700 transition">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">ML Pipeline</span>
              <Cpu className="w-5 h-5 text-indigo-400" />
            </div>
            <div className="text-lg font-bold text-white">Models & Inference</div>
            <p className="text-xs text-slate-400 mt-1">Dedicated <code className="text-indigo-300">/backend/models</code> artifact repository</p>
          </div>

          <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-slate-700 transition">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Frontend UI</span>
              <Layers className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-lg font-bold text-white">React + Vite + Tailwind</div>
            <p className="text-xs text-slate-400 mt-1">Lightning-fast HMR and streamlined UI components</p>
          </div>
        </div>

        {/* Live Status and WebSocket Interactive Panel */}
        <div id="websocket-stream" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Health Check Card */}
          <div className="p-6 rounded-xl bg-slate-900 border border-slate-800 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <Activity className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-base font-semibold text-white">Backend Health Status</h2>
                </div>
                <span className="text-xs font-mono text-slate-500">GET /api/health</span>
              </div>

              {healthLoading ? (
                <div className="py-8 flex flex-col items-center justify-center text-slate-400 text-xs space-y-2">
                  <RefreshCw className="w-6 h-6 animate-spin text-cyan-400" />
                  <span>Querying backend endpoint...</span>
                </div>
              ) : healthError ? (
                <div className="p-4 rounded-lg bg-red-950/40 border border-red-800/60 text-red-300 text-xs flex items-start space-x-3">
                  <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Backend Unreachable</p>
                    <p className="text-red-400 mt-0.5">{healthError}</p>
                    <p className="text-slate-400 mt-2">
                      Make sure backend is running: <code className="bg-slate-800 px-1.5 py-0.5 rounded text-slate-200">python run.py</code>
                    </p>
                  </div>
                </div>
              ) : healthData ? (
                <div className="space-y-3">
                  <div className="flex items-center space-x-2 text-emerald-400 text-xs font-medium">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Endpoint responding with 200 OK</span>
                  </div>
                  <pre className="p-4 rounded-lg bg-slate-950 border border-slate-800 font-mono text-xs text-slate-300 overflow-x-auto">
                    {JSON.stringify(healthData, null, 2)}
                  </pre>
                </div>
              ) : null}
            </div>

            <div className="pt-4 mt-4 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
              <span>Environment: <strong className="text-slate-200">{healthData?.environment || 'unknown'}</strong></span>
              <button
                onClick={checkHealth}
                className="text-cyan-400 hover:text-cyan-300 font-medium underline"
              >
                Re-check
              </button>
            </div>
          </div>

          {/* WebSocket Live Stream Card */}
          <div className="p-6 rounded-xl bg-slate-900 border border-slate-800 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <Radio className="w-5 h-5 text-blue-400" />
                  <h2 className="text-base font-semibold text-white">Real-Time WebSocket Stream</h2>
                </div>
                <span className={`text-xs px-2.5 py-1 rounded-full font-mono flex items-center space-x-1.5 ${wsConnected ? 'bg-emerald-950 border border-emerald-800 text-emerald-400' : 'bg-slate-800 text-slate-400'}`}>
                  <span className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-emerald-400 animate-ping' : 'bg-slate-500'}`} />
                  <span>{wsConnected ? 'CONNECTED' : 'DISCONNECTED'}</span>
                </span>
              </div>

              <div className="flex flex-wrap gap-2 mb-4">
                <button
                  onClick={toggleWebSocket}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${wsConnected ? 'bg-red-900/60 hover:bg-red-800 text-red-200 border border-red-700' : 'bg-blue-600 hover:bg-blue-500 text-white'}`}
                >
                  {wsConnected ? 'Disconnect Socket' : 'Connect Socket'}
                </button>
                <button
                  onClick={sendWsPing}
                  disabled={!wsConnected}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 border border-slate-700 transition"
                >
                  Send Ping
                </button>
                <button
                  onClick={simulateVesselPacket}
                  disabled={!wsConnected}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 border border-slate-700 transition"
                >
                  Simulate AIS Packet
                </button>
              </div>

              <div className="rounded-lg bg-slate-950 border border-slate-800 p-3 h-48 overflow-y-auto font-mono text-xs text-slate-300 space-y-2">
                {wsMessages.length === 0 ? (
                  <div className="h-full flex items-center justify-center text-slate-500 text-center">
                    Connect the WebSocket to view real-time events and AIS packets.
                  </div>
                ) : (
                  wsMessages.map((msg, idx) => (
                    <div key={idx} className="border-b border-slate-900 pb-1 last:border-0">
                      <span className="text-slate-500">[{msg.time}]</span>{' '}
                      <span className="text-cyan-300">{msg.text}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="pt-4 mt-4 border-t border-slate-800 text-xs text-slate-400 flex items-center justify-between">
              <span>Endpoint: <code className="text-slate-300">/ws</code> or <code className="text-slate-300">/api/ws/stream</code></span>
              <span>Packets Received: {wsMessages.length}</span>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 bg-slate-950 py-6 text-center text-xs text-slate-500">
        <p>CoastFlow AI • Maritime Intelligence, PostGIS Spatial Analytics & Flow Prediction</p>
      </footer>
    </div>
  )
}
