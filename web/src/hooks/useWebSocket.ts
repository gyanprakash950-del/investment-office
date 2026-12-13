import { useEffect, useRef, useCallback, useState } from 'react'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws'

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [connected, setConnected] = useState(false)
  const reconnectAttempts = useRef(0)
  const maxReconnectAttempts = 10
  const baseReconnectDelay = 1000

  // Use refs to break circular dependency between connect and scheduleReconnect
  const connectRef = useRef<() => WebSocket | null>(() => null)
  const scheduleReconnectRef = useRef<() => void>(() => {})

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return wsRef.current
    }

    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => {
      console.log('WebSocket connected')
      setConnected(true)
      reconnectAttempts.current = 0
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
      setConnected(false)
      scheduleReconnectRef.current()
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    return ws
  }, [])

  const scheduleReconnect = useCallback(() => {
    if (reconnectAttempts.current >= maxReconnectAttempts) {
      console.log('Max reconnect attempts reached')
      return
    }

    const delay = baseReconnectDelay * Math.pow(2, reconnectAttempts.current)
    reconnectTimeoutRef.current = setTimeout(() => {
      reconnectAttempts.current++
      connectRef.current()
    }, delay)
  }, [])

  // Assign to refs after both are defined
  connectRef.current = connect
  scheduleReconnectRef.current = scheduleReconnect

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setConnected(false)
  }, [])

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  useEffect(() => {
    connectRef.current()
    return () => disconnect()
  }, [disconnect])

  return { connected, connect: connectRef.current, disconnect, send }
}