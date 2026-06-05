import React, { useRef, useState } from 'react'
import type { DragEvent } from 'react'
import type { UploadedFile } from '../api/client'
import { FileChip } from './FileChip'

interface FileUploadPanelProps {
  files: UploadedFile[]
  selectedIds: Set<string>
  uploading: boolean
  uploadProgress: number
  error: string | null
  onUpload: (files: File[]) => void
  onDelete: (id: string) => void
  onToggleSelect: (id: string) => void
}

const ACCEPTED = '.pdf,.txt,.docx,.doc,.csv,.xlsx,.xls,.md'

export const FileUploadPanel: React.FC<FileUploadPanelProps> = ({
  files,
  selectedIds,
  uploading,
  uploadProgress,
  error,
  onUpload,
  onDelete,
  onToggleSelect,
}) => {
  const [dragOver, setDragOver] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragOver(false)
    const dropped = Array.from(e.dataTransfer.files)
    if (dropped.length) onUpload(dropped)
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = Array.from(e.target.files ?? [])
    if (selected.length) onUpload(selected)
    // Reset input so same file can be re-uploaded
    e.target.value = ''
  }

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <p className="sidebar-title">📂 Documents</p>

        {/* Drop Zone */}
        <div
          id="drop-zone"
          className={`drop-zone ${dragOver ? 'drag-over' : ''}`}
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          role="button"
          tabIndex={0}
          aria-label="Upload files"
          onKeyDown={e => { if (e.key === 'Enter') inputRef.current?.click() }}
        >
          <input
            ref={inputRef}
            type="file"
            id="file-input"
            multiple
            accept={ACCEPTED}
            onChange={handleChange}
            aria-hidden="true"
          />
          {uploading ? (
            <>
              <span className="drop-zone-icon">⏳</span>
              <p className="drop-zone-text">Uploading & indexing…</p>
              <div className="upload-progress">
                <div
                  className="upload-progress-bar"
                  style={{ width: `${Math.min(uploadProgress, 100)}%` }}
                />
              </div>
            </>
          ) : (
            <>
              <span className="drop-zone-icon">⬆️</span>
              <p className="drop-zone-text">Drop files or click to upload</p>
              <p className="drop-zone-sub">PDF, DOCX, TXT, CSV, XLSX, MD · up to 50 MB</p>
            </>
          )}
        </div>

        {/* Upload Error */}
        {error && (
          <div className="error-toast" style={{ marginTop: '10px' }}>
            ⚠️ {error}
          </div>
        )}
      </div>

      {/* File List */}
      {files.length === 0 ? (
        <div className="files-empty">
          <span className="files-empty-icon">🗂️</span>
          <p>No documents uploaded yet.</p>
          <p>Upload files above to start asking questions.</p>
        </div>
      ) : (
        <div className="file-list" role="list">
          {files.map(file => (
            <FileChip
              key={file.id}
              file={file}
              selected={selectedIds.has(file.id)}
              onToggle={onToggleSelect}
              onDelete={onDelete}
            />
          ))}
        </div>
      )}
    </div>
  )
}
