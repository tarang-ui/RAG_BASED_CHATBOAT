import React, {
  useRef,
  useEffect,
  useState,
} from 'react'
import type { KeyboardEvent, FormEvent } from 'react'
import type { Message } from '../hooks/useChat'
import { MessageBubble } from './MessageBubble'

interface ChatPanelProps {
  messages: Message[]
  streaming: boolean
  filesCount: number
  selectedCount: number
  onSend: (text: string) => void
  onCancel: () => void
  onClear: () => void
}

const SAMPLE_QUESTIONS = [
  '📌 Summarize the main topics covered',
  '🔍 What are the key insights from the document?',
  '📋 List the action items or recommendations',
  '❓ What problem does this document address?',
]

export const ChatPanel: React.FC<ChatPanelProps> = ({
  messages,
  streaming,
  filesCount,
  selectedCount,
  onSend,
  onCancel,
  onClear,
}) => {
  const [input, setInput]           = useState('')
  const bottomRef                   = useRef<HTMLDivElement>(null)
  const textareaRef                 = useRef<HTMLTextAreaElement>(null)

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Auto-resize textarea
  useEffect(() => {
    const ta = textareaRef.current
    if (!ta) return
    ta.style.height = 'auto'
    ta.style.height = `${Math.min(ta.scrollHeight, 140)}px`
  }, [input])

  const handleSubmit = (e?: FormEvent) => {
    e?.preventDefault()
    const text = input.trim()
    if (!text || streaming) return
    onSend(text)
    setInput('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const canSend = input.trim().length > 0 && !streaming && filesCount > 0

  return (
    <div className="chat-panel">
      {/* Messages */}
      <div className="messages-container" role="log" aria-live="polite" aria-label="Chat messages">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="chat-empty-icon" aria-hidden="true">🤖</div>
            <h2>Ask anything about your documents</h2>
            <p>
              {filesCount === 0
                ? 'Upload a document on the left to get started.'
                : `${selectedCount} file${selectedCount !== 1 ? 's' : ''} selected. Ask a question below.`}
            </p>
            {filesCount > 0 && (
              <div className="chat-empty-hints">
                {SAMPLE_QUESTIONS.map(q => (
                  <button
                    key={q}
                    id={`hint-${q.slice(0, 20).replace(/\s/g, '-')}`}
                    className="chat-empty-hint"
                    onClick={() => { setInput(q.replace(/^[^\s]+ /, '')); textareaRef.current?.focus() }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
          <>
            {messages.map(msg => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
          </>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Bar */}
      <div className="input-bar">
        <form className="input-bar-inner" onSubmit={handleSubmit} id="chat-form">
          <textarea
            ref={textareaRef}
            id="chat-input"
            className="chat-input"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              filesCount === 0
                ? 'Upload a document first…'
                : 'Ask a question about your documents… (Enter to send)'
            }
            disabled={filesCount === 0 || streaming}
            rows={1}
            aria-label="Chat input"
          />

          {streaming ? (
            <button
              id="stop-btn"
              type="button"
              className="send-btn"
              onClick={onCancel}
              aria-label="Stop generation"
              title="Stop"
              style={{ background: 'linear-gradient(135deg, #dc2626, #b91c1c)' }}
            >
              ⏹
            </button>
          ) : (
            <button
              id="send-btn"
              type="submit"
              className="send-btn"
              disabled={!canSend}
              aria-label="Send message"
              title="Send (Enter)"
            >
              ↑
            </button>
          )}
        </form>

        <div className="input-bar-meta">
          <div className="active-files-indicator">
            {filesCount > 0 ? (
              <>
                <span className="active-dot" />
                <span>
                  {selectedCount > 0
                    ? `Searching ${selectedCount} of ${filesCount} file${filesCount !== 1 ? 's' : ''}`
                    : `${filesCount} file${filesCount !== 1 ? 's' : ''} loaded — click to select`}
                </span>
              </>
            ) : (
              <span>No files loaded</span>
            )}
          </div>
          {messages.length > 0 && (
            <button
              id="clear-chat-btn"
              onClick={onClear}
              style={{
                background: 'none', border: 'none', cursor: 'pointer',
                color: 'var(--text-muted)', fontSize: '11px',
              }}
              aria-label="Clear chat history"
            >
              Clear chat
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
