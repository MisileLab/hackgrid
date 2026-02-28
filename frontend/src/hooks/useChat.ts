import { useState, useEffect, useRef, useCallback } from 'react'

export interface Message {
  id: string
  room_id: string
  sender_id: string
  sender_name: string
  content: string
  created_at: string
}

export interface ChatRoom {
  id: string
  participants: string[]
  created_at: string
  last_message: string | null
  last_message_at: string | null
}

interface UseChatOptions {
  roomId: string | null
  currentUserId: string
  currentUserName: string
  onMessage?: (message: Message) => void
  onError?: (error: string) => void
}

interface UseChatReturn {
  messages: Message[]
  isConnected: boolean
  sendMessage: (content: string) => void
  loadMessages: () => Promise<void>
  error: string | null
}

export function useChat({
  roomId,
  currentUserId,
  currentUserName,
  onMessage,
  onError,
}: UseChatOptions): UseChatReturn {
  const [messages, setMessages] = useState<Message[]>([])
  const [isConnected, setIsConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)
  
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<number | null>(null)
  const reconnectAttemptsRef = useRef(0)
  const maxReconnectAttempts = 5

  const connect = useCallback(() => {
    if (!roomId) return

    // Build WebSocket URL
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/api/chat/ws/${roomId}`

    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onopen = () => {
        setIsConnected(true)
        setError(null)
        reconnectAttemptsRef.current = 0
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          
          if (data.type === 'message') {
            const message: Message = {
              id: data.id,
              room_id: data.room_id,
              sender_id: data.sender_id,
              sender_name: data.sender_name,
              content: data.content,
              created_at: data.created_at,
            }
            setMessages(prev => [...prev, message])
            onMessage?.(message)
          } else if (data.type === 'error') {
            setError(data.message)
            onError?.(data.message)
          }
        } catch {
          // Ignore parse errors
        }
      }

      ws.onclose = (event) => {
        setIsConnected(false)
        
        // Attempt reconnect if not closed intentionally
        if (event.code !== 1000 && reconnectAttemptsRef.current < maxReconnectAttempts) {
          const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 30000)
          reconnectTimeoutRef.current = window.setTimeout(() => {
            reconnectAttemptsRef.current++
            connect()
          }, delay)
        }
      }

      ws.onerror = () => {
        setError('WebSocket 연결 실패')
      }
    } catch (e) {
      setError('WebSocket 연결 실패')
    }
  }, [roomId, onMessage, onError])

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }
    if (wsRef.current) {
      wsRef.current.close(1000)
      wsRef.current = null
    }
    setIsConnected(false)
  }, [])

  const sendMessage = useCallback((content: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      setError('연결이 끊어졌습니다')
      return
    }

    wsRef.current.send(JSON.stringify({
      type: 'message',
      sender_id: currentUserId,
      sender_name: currentUserName,
      content,
    }))
  }, [currentUserId, currentUserName])

  const loadMessages = useCallback(async () => {
    if (!roomId) return

    try {
      const res = await fetch(`/api/chat/rooms/${roomId}/messages?limit=50`)
      if (!res.ok) throw new Error('메시지를 불러오는데 실패했습니다.')
      
      const data = await res.json()
      setMessages(data.messages || [])
    } catch (e) {
      const message = e instanceof Error ? e.message : '알 수 없는 오류'
      setError(message)
    }
  }, [roomId])

  // Connect when roomId changes
  useEffect(() => {
    if (roomId) {
      loadMessages()
      connect()
    }

    return () => {
      disconnect()
    }
  }, [roomId, connect, disconnect, loadMessages])

  return {
    messages,
    isConnected,
    sendMessage,
    loadMessages,
    error,
  }
}

// API helpers
export async function createChatRoom(participant1Id: string, participant2Id: string): Promise<ChatRoom> {
  const res = await fetch('/api/chat/rooms', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      participant1_id: participant1Id,
      participant2_id: participant2Id,
    }),
  })
  
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '채팅방 생성 실패' }))
    throw new Error(error.detail || '채팅방 생성 실패')
  }
  
  return res.json()
}

export async function getUserChatRooms(userId: string): Promise<ChatRoom[]> {
  const res = await fetch(`/api/chat/rooms/user/${userId}`)
  
  if (!res.ok) {
    throw new Error('채팅방 목록을 불러오는데 실패했습니다.')
  }
  
  const data = await res.json()
  return data.rooms || []
}
