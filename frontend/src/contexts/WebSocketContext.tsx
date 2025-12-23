import React, { createContext, useContext, useEffect, useState, useRef, useCallback, ReactNode } from 'react'
import { useAuth } from './AuthContext'

interface WebSocketMessage {
  type: string
  [key: string]: any
}

interface WebSocketContextType {
  connected: boolean
  sendMessage: (message: WebSocketMessage) => void
  sendTyping: (recipientId: number) => void
  onMessage: (callback: (message: WebSocketMessage) => void) => void
}

const WebSocketContext = createContext<WebSocketContextType | undefined>(undefined)

export const useWebSocket = () => {
  const context = useContext(WebSocketContext)
  if (!context) {
    throw new Error('useWebSocket must be used within WebSocketProvider')
  }
  return context
}

interface WebSocketProviderProps {
  children: ReactNode
}

export const WebSocketProvider: React.FC<WebSocketProviderProps> = ({ children }) => {
  const { sessionToken } = useAuth()
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const messageCallbacks = useRef<Set<(message: WebSocketMessage) => void>>(new Set())
  const intentionalDisconnect = useRef(false)

  const connect = useCallback(() => {
    if (!sessionToken || wsRef.current?.readyState === WebSocket.OPEN) {
      return
    }

    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${wsProtocol}//localhost:8000/ws/${sessionToken}`

    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onopen = () => {
        console.log('WebSocket connected')
        setConnected(true)
        if (reconnectTimeoutRef.current) {
          clearTimeout(reconnectTimeoutRef.current)
          reconnectTimeoutRef.current = null
        }
      }

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          
          // Handle ping/pong
          if (message.type === 'pong') {
            // Pong received, connection is alive
            return
          }

          // Call all registered callbacks
          messageCallbacks.current.forEach(callback => {
            try {
              callback(message)
            } catch (error) {
              console.error('Error in WebSocket callback:', error)
            }
          })
        } catch (error) {
          console.error('Error parsing WebSocket message:', error)
        }
      }

      ws.onerror = (error) => {
        console.error('WebSocket error:', error)
        setConnected(false)
      }

      ws.onclose = () => {
        console.log('WebSocket disconnected')
        setConnected(false)
        
        // Only attempt to reconnect if not an intentional disconnect
        if (!intentionalDisconnect.current && !reconnectTimeoutRef.current) {
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectTimeoutRef.current = null
            if (!intentionalDisconnect.current) {  // Double check still wanted
              connect()
            }
          }, 3000)
        }
      }
    } catch (error) {
      console.error('Error creating WebSocket:', error)
    }
  }, [sessionToken])

  useEffect(() => {
    if (sessionToken) {
      intentionalDisconnect.current = false;
      connect()
    } else {
      // No session token means intentional disconnect (logout)
      intentionalDisconnect.current = true;
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
        reconnectTimeoutRef.current = null
      }
      setConnected(false)
    }

    return () => {
      intentionalDisconnect.current = true;
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
        reconnectTimeoutRef.current = null
      }
      setConnected(false)
    }
  }, [sessionToken, connect])

  const sendMessage = useCallback((message: WebSocketMessage) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    } else {
      console.warn('WebSocket is not connected')
    }
  }, [])

  const sendTyping = useCallback((recipientId: number) => {
    sendMessage({
      type: 'typing',
      recipient_id: recipientId
    })
  }, [sendMessage])

  const onMessage = useCallback((callback: (message: WebSocketMessage) => void) => {
    messageCallbacks.current.add(callback)
    
    return () => {
      messageCallbacks.current.delete(callback)
    }
  }, [])

  const value: WebSocketContextType = {
    connected,
    sendMessage,
    sendTyping,
    onMessage
  }

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  )
}

