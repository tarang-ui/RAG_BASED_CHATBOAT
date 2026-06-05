import React from 'react'
import type { Message } from '../hooks/useChat'

interface MessageBubbleProps {
  message: Message
}

/**
 * Parses the backend's "Answer: ... \n Source: ..." format
 * and renders with highlighted labels.
 */
function parseAnswerSource(text: string): { answer: string; source: string } | null {
  const answerMatch = text.match(/^Answer:\s*([\s\S]*?)(?:\n+Source:\s*([\s\S]*))?$/i)
  if (!answerMatch) return null
  return {
    answer: (answerMatch[1] ?? '').trim(),
    source: (answerMatch[2] ?? '').trim(),
  }
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser      = message.role === 'user'
  const isStreaming = message.streaming

  const renderContent = () => {
    if (isUser) {
      return <span>{message.content}</span>
    }

    // For error messages
    if (message.error) {
      return (
        <span style={{ color: 'var(--error)' }}>
          ⚠️ {message.content}
        </span>
      )
    }

    // Try to parse Answer: / Source: format
    const parsed = message.content ? parseAnswerSource(message.content) : null

    if (parsed) {
      return (
        <>
          <div className="answer-label">Answer</div>
          <div style={{ whiteSpace: 'pre-wrap' }}>
            {parsed.answer}
            {isStreaming && <span className="typing-cursor" aria-hidden="true" />}
          </div>
          {parsed.source && !isStreaming && (
            <div className="source-label">
              <span>📎</span>
              <span className="source-badge">
                📄 {parsed.source}
              </span>
            </div>
          )}
        </>
      )
    }

    // Fallback — raw streaming content
    return (
      <span style={{ whiteSpace: 'pre-wrap' }}>
        {message.content || <span style={{ color: 'var(--text-muted)' }}>Thinking…</span>}
        {isStreaming && message.content && (
          <span className="typing-cursor" aria-hidden="true" />
        )}
      </span>
    )
  }

  return (
    <div
      id={`message-${message.id}`}
      className={`message message-${message.role}`}
      role="article"
      aria-label={`${message.role} message`}
    >
      <div className={`message-bubble ${isStreaming ? 'streaming' : ''}`}>
        {renderContent()}
      </div>
    </div>
  )
}
