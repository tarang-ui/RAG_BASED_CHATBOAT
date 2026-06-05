import { useState, useCallback, useRef } from 'react'
import { streamChat } from '../api/client'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  streaming?: boolean
  error?: boolean
}

export function useChat() {
  const [messages, setMessages]   = useState<Message[]>([])
  const [streaming, setStreaming] = useState(false)
  const cancelRef                 = useRef<(() => void) | null>(null)

  const addMessage = (msg: Omit<Message, 'id'>): string => {
    const id = crypto.randomUUID()
    setMessages(prev => [...prev, { ...msg, id }])
    return id
  }

  const updateMessage = (id: string, patch: Partial<Message>) => {
    setMessages(prev =>
      prev.map(m => (m.id === id ? { ...m, ...patch } : m))
    )
  }

  const sendMessage = useCallback(
    (question: string, fileIds?: string[]) => {
      if (!question.trim() || streaming) return

      // Add user message
      addMessage({ role: 'user', content: question })

      // Add placeholder assistant message
      const assistantId = addMessage({
        role: 'assistant',
        content: '',
        streaming: true,
      })

      setStreaming(true)
      let accumulated = ''

      cancelRef.current = streamChat(
        { question, file_ids: fileIds && fileIds.length > 0 ? fileIds : undefined },
        // onToken
        (token) => {
          accumulated += token
          updateMessage(assistantId, { content: accumulated, streaming: true })
        },
        // onDone
        () => {
          updateMessage(assistantId, { content: accumulated, streaming: false })
          setStreaming(false)
          cancelRef.current = null
        },
        // onError
        (errMsg) => {
          updateMessage(assistantId, {
            content: `Error: ${errMsg}`,
            streaming: false,
            error: true,
          })
          setStreaming(false)
          cancelRef.current = null
        },
      )
    },
    [streaming],
  )

  const cancelStream = useCallback(() => {
    cancelRef.current?.()
    cancelRef.current = null
    setStreaming(false)
    // Mark last streaming message as done
    setMessages(prev =>
      prev.map(m => m.streaming ? { ...m, streaming: false } : m)
    )
  }, [])

  const clearMessages = useCallback(() => {
    setMessages([])
  }, [])

  return {
    messages,
    streaming,
    sendMessage,
    cancelStream,
    clearMessages,
  }
}
