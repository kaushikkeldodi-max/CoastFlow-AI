import { useEffect, useRef, useState } from 'react'

/**
 * Connects to the backend /ws/vessels WebSocket endpoint and maintains
 * a live dictionary of vessels keyed by MMSI.
 */
export function useVesselStream() {
  const [vesselsByMmsi, setVesselsByMmsi] = useState({})
  const [connectionStatus, setConnectionStatus] = useState('connecting') // 'connecting' | 'connected' | 'disconnected'
  const [streamMode, setStreamMode] = useState(null) // 'aisstream' | 'simulator' | null
  const [lastMessageAt, setLastMessageAt] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [alertsLoading, setAlertsLoading] = useState(true)
  const [alertsError, setAlertsError] = useState(null)

  const wsRef = useRef(null)
  const reconnectTimerRef = useRef(null)
  const pingTimerRef = useRef(null)
  const unmountedRef = useRef(false)

  useEffect(() => {
    unmountedRef.current = false
    let retryDelayMs = 1500

    const getWebSocketUrl = () => {
      const configuredBase = import.meta.env.VITE_WS_BASE_URL
      if (configuredBase) {
        return `${configuredBase.replace(/\/$/, '')}/ws/vessels`
      }
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      return `${protocol}//${window.location.host}/ws/vessels`
    }

    const clearTimers = () => {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current)
        reconnectTimerRef.current = null
      }
      if (pingTimerRef.current) {
        clearInterval(pingTimerRef.current)
        pingTimerRef.current = null
      }
    }

    const connect = () => {
      if (unmountedRef.current) return
      clearTimers()
      setConnectionStatus('connecting')

      const ws = new WebSocket(getWebSocketUrl())
      wsRef.current = ws

      ws.onopen = () => {
        if (unmountedRef.current) return
        retryDelayMs = 1500
        setConnectionStatus('connected')

        // Periodic keepalive ping
        pingTimerRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'ping' }))
          }
        }, 25000)
      }

      ws.onmessage = (event) => {
        if (unmountedRef.current) return
        try {
          const payload = JSON.parse(event.data)

          if (payload.type === 'connection_ack') {
            if (payload.mode) setStreamMode(payload.mode)
            return
          }

          if (payload.type === 'pong') {
            if (payload.mode) setStreamMode(payload.mode)
            return
          }

          if (payload.type === 'risk_alert' && payload.alert) {
            setAlerts((previous) => [
              payload.alert,
              ...previous.filter((item) => item.id !== payload.alert.id),
            ].slice(0, 50))
            return
          }

          if (payload.type === 'vessel_update' && payload.vessel) {
            const vessel = payload.vessel
            if (payload.source) setStreamMode(payload.source)
            setLastMessageAt(new Date())

            setVesselsByMmsi((prev) => ({
              ...prev,
              [vessel.mmsi]: vessel,
            }))
          }
        } catch (err) {
          console.warn('Failed to parse /ws/vessels message:', err)
        }
      }

      ws.onclose = () => {
        if (unmountedRef.current) return
        clearTimers()
        setConnectionStatus('disconnected')

        reconnectTimerRef.current = setTimeout(() => {
          retryDelayMs = Math.min(retryDelayMs * 1.5, 10000)
          connect()
        }, retryDelayMs)
      }

      ws.onerror = () => {
        ws.close()
      }
    }

    connect()

    return () => {
      unmountedRef.current = true
      clearTimers()
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [])

  const reloadAlerts = () => {
    setAlertsLoading(true)
    setAlertsError(null)
    return fetch('/api/alerts')
      .then((response) => {
        if (!response.ok) throw new Error(`Alerts unavailable (HTTP ${response.status})`)
        return response.json()
      })
      .then((data) => {
        if (Array.isArray(data)) setAlerts(data)
        else throw new Error('Alerts service returned an invalid response')
      })
      .catch((error) => setAlertsError(error.message || 'Could not load alerts.'))
      .finally(() => setAlertsLoading(false))
  }

  useEffect(() => {
    let cancelled = false
    reloadAlerts()
    return () => { cancelled = true }
  }, [])

  const vessels = Object.values(vesselsByMmsi)

  return {
    vessels,
    connectionStatus,
    streamMode,
    lastMessageAt,
    alerts,
    alertsLoading,
    alertsError,
    reloadAlerts,
  }
}

