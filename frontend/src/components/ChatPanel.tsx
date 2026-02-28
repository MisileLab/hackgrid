import { useState, useRef, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { useChat, createChatRoom, type Message } from '@/hooks/useChat'

interface ChatPanelProps {
  currentUserId: string
  currentUserName: string
  targetUserId: string
  targetUserName: string
  onClose: () => void
}

export function ChatPanel({
  currentUserId,
  currentUserName,
  targetUserId,
  targetUserName,
  onClose,
}: ChatPanelProps) {
  const [roomId, setRoomId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [inputValue, setInputValue] = useState('')
  
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  const {
    messages,
    isConnected,
    sendMessage,
    error: chatError,
  } = useChat({
    roomId,
    currentUserId,
    currentUserName,
  })

  // Create or get existing room
  useEffect(() => {
    const initRoom = async () => {
      try {
        setLoading(true)
        setError(null)
        const room = await createChatRoom(currentUserId, targetUserId)
        setRoomId(room.id)
      } catch (e) {
        const message = e instanceof Error ? e.message : '채팅방 연결 실패'
        setError(message)
      } finally {
        setLoading(false)
      }
    }
    
    initRoom()
  }, [currentUserId, targetUserId])

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    const content = inputValue.trim()
    if (!content) return
    
    sendMessage(content)
    setInputValue('')
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const formatTime = (dateString: string | undefined) => {
    if (!dateString) return ''
    try {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return ''
      return date.toLocaleTimeString('ko-KR', {
        hour: '2-digit',
        minute: '2-digit',
      })
    } catch {
      return ''
    }
  }

  return (
    <Card className="w-full max-w-md h-[500px] flex flex-col border-blue-100 dark:border-blue-900/30 shadow-lg bg-white dark:bg-slate-900">
      <CardHeader className="flex-shrink-0 border-b border-blue-100 dark:border-blue-900/30 pb-3">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <CardTitle className="text-lg">{targetUserName}</CardTitle>
            <Badge 
              variant={isConnected ? "default" : "secondary"} 
              className={`text-xs ${isConnected ? 'bg-green-500 hover:bg-green-600' : 'bg-gray-400'}`}
            >
              {isConnected ? '연결됨' : '연결 중...'}
            </Badge>
          </div>
          <Button variant="ghost" size="sm" onClick={onClose} className="h-8 w-8 p-0">
            ✕
          </Button>
        </div>
      </CardHeader>
      
      <CardContent className="flex-1 flex flex-col p-0 overflow-hidden">
        {loading ? (
          <div className="flex-1 flex items-center justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
          </div>
        ) : error || chatError ? (
          <div className="flex-1 flex items-center justify-center p-4">
            <p className="text-red-500 text-sm text-center">{error || chatError}</p>
          </div>
        ) : (
          <>
            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {messages.length === 0 ? (
                <div className="h-full flex items-center justify-center">
                  <p className="text-muted-foreground text-sm">대화를 시작하세요!</p>
                </div>
              ) : (
                messages.map((msg: Message) => (
                  <div
                    key={msg.id}
                    className={`flex ${msg.sender_id === currentUserId ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[75%] rounded-lg px-3 py-2 ${
                        msg.sender_id === currentUserId
                          ? 'bg-blue-500 text-white'
                          : 'bg-muted'
                      }`}
                    >
                      {msg.sender_id !== currentUserId && (
                        <p className="text-xs text-muted-foreground mb-1">{msg.sender_name}</p>
                      )}
                      <p className="text-sm break-words">{msg.content}</p>
                      <p className={`text-xs mt-1 ${msg.sender_id === currentUserId ? 'text-blue-100' : 'text-muted-foreground'}`}>
                        {formatTime(msg.created_at)}
                      </p>
                    </div>
                  </div>
                ))
              )}
              <div ref={messagesEndRef} />
            </div>
            
            {/* Input */}
            <div className="flex-shrink-0 border-t border-blue-100 dark:border-blue-900/30 p-3 flex gap-2">
              <Input
                placeholder="메시지를 입력하세요..."
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={!isConnected}
                className="flex-1"
              />
              <Button
                onClick={handleSend}
                disabled={!isConnected || !inputValue.trim()}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                전송
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}

// Chat Modal wrapper for easy use
interface ChatModalProps extends ChatPanelProps {
  isOpen: boolean
}

export function ChatModal({ isOpen, ...props }: ChatModalProps) {
  if (!isOpen) return null
  
  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <ChatPanel {...props} />
    </div>
  )
}
