import React from 'react'
import type { UploadedFile } from '../api/client'

interface FileChipProps {
  file: UploadedFile
  selected: boolean
  onToggle: (id: string) => void
  onDelete: (id: string) => void
}

function getFileIcon(filename: string): string {
  const ext = filename.split('.').pop()?.toLowerCase()
  const icons: Record<string, string> = {
    pdf:  '📕',
    doc:  '📘',
    docx: '📘',
    txt:  '📄',
    md:   '📝',
    csv:  '📊',
    xlsx: '📊',
    xls:  '📊',
  }
  return icons[ext ?? ''] ?? '📄'
}

function formatBytes(bytes: number): string {
  if (bytes < 1024)        return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export const FileChip: React.FC<FileChipProps> = ({
  file,
  selected,
  onToggle,
  onDelete,
}) => {
  return (
    <div
      id={`file-chip-${file.id}`}
      className={`file-chip ${selected ? 'selected' : ''}`}
      onClick={() => onToggle(file.id)}
      role="button"
      tabIndex={0}
      onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') onToggle(file.id) }}
      aria-pressed={selected}
    >
      <span className="file-chip-icon" aria-hidden="true">
        {getFileIcon(file.filename)}
      </span>
      <div className="file-chip-info">
        <div className="file-chip-name" title={file.filename}>
          {file.filename}
        </div>
        <div className="file-chip-meta">
          {formatBytes(file.size_bytes)} · {file.chunk_count} chunks
        </div>
      </div>
      <button
        id={`delete-file-${file.id}`}
        className="file-chip-delete"
        onClick={e => { e.stopPropagation(); onDelete(file.id) }}
        aria-label={`Remove ${file.filename}`}
        title="Remove file"
      >
        ✕
      </button>
    </div>
  )
}
