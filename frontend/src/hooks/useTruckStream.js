import { useEffect, useRef, useState } from 'react'

export default function useTruckStream() {
  const [trucksById, setTrucksById] = useState({})
  const [connectionStatus, setConnectionStatus] = useState('connecting')
  const wsRef = useRef(null)
  const retryRef = useRef(null)
  const unmountedRef = useRef(false)

  useEffect(() => {
    unmountedRef.current = false
    let retryDelay = 1500

    const connect = () => {
      if (unmountedRef.current) return
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const socket = new WebSocket(`${protocol}//${window.location.host}/ws/trucks`)
      wsRef.current = socket
      setConnectionStatus('connecting')

      socket.onopen = () => {
        retryDelay = 1500
        setConnectionStatus('connected')
        socket.send(JSON.stringify({ type: 'ping' }))
      }

      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data)
          if (payload.type === 'truck_update' && payload.truck?.id) {
            setTrucksById((current) => ({ ...current, [payload.truck.id]: payload.truck }))
          }
        } catch (error) {
          console.warn('Failed to parse /ws/trucks message:', error)
        }
      }

      socket.onclose = () => {
        if (unmountedRef.current) return
        setConnectionStatus('disconnected')
        retryRef.current = setTimeout(() => {
          retryDelay = Math.min(retryDelay * 1.5, 10000)
          connect()
        }, retryDelay)
      }
      socket.onerror = () => socket.close()
    }

    connect()
    return () => {
      unmountedRef.current = true
      if (retryRef.current) clearTimeout(retryRef.current)
      wsRef.current?.close()
    }
  }, [])

  return { trucks: Object.values(trucksById), connectionStatus }
}
