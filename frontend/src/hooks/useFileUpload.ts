import { useState, useCallback, useRef } from 'react'
import { uploadFiles, deleteFile } from '../api/client'
import type { UploadedFile } from '../api/client'


export function useFileUpload() {
  const [files, setFiles]                 = useState<UploadedFile[]>([])
  const [selectedIds, setSelectedIds]     = useState<Set<string>>(new Set())
  const [uploading, setUploading]         = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [error, setError]                 = useState<string | null>(null)
  const progressTimer                     = useRef<ReturnType<typeof setInterval> | null>(null)

  const simulateProgress = () => {
    setUploadProgress(0)
    if (progressTimer.current) clearInterval(progressTimer.current)
    progressTimer.current = setInterval(() => {
      setUploadProgress(prev => {
        if (prev >= 85) {
          clearInterval(progressTimer.current!)
          return prev
        }
        return prev + Math.random() * 12
      })
    }, 200)
  }

  const handleUpload = useCallback(async (rawFiles: File[]) => {
    if (!rawFiles.length) return
    setError(null)
    setUploading(true)
    simulateProgress()

    try {
      const uploaded = await uploadFiles(rawFiles)
      setUploadProgress(100)
      setTimeout(() => setUploadProgress(0), 800)

      setFiles(prev => {
        const next = [...prev, ...uploaded]
        return next
      })
      // Auto-select newly uploaded files
      setSelectedIds(prev => {
        const next = new Set(prev)
        uploaded.forEach(f => next.add(f.id))
        return next
      })
    } catch (err: unknown) {
      setError((err as Error).message)
      setUploadProgress(0)
    } finally {
      setUploading(false)
      if (progressTimer.current) clearInterval(progressTimer.current)
    }
  }, [])

  const handleDelete = useCallback(async (fileId: string) => {
    try {
      await deleteFile(fileId)
      setFiles(prev => prev.filter(f => f.id !== fileId))
      setSelectedIds(prev => {
        const next = new Set(prev)
        next.delete(fileId)
        return next
      })
    } catch (err: unknown) {
      setError((err as Error).message)
    }
  }, [])

  const toggleSelect = useCallback((fileId: string) => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (next.has(fileId)) next.delete(fileId)
      else next.add(fileId)
      return next
    })
  }, [])

  return {
    files,
    selectedIds,
    uploading,
    uploadProgress,
    error,
    handleUpload,
    handleDelete,
    toggleSelect,
  }
}
