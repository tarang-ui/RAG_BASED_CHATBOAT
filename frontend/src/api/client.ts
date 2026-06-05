// API client — all backend communication goes through here

const BASE_URL = import.meta.env.VITE_API_URL ?? ''

export interface UploadedFile {
  id: string
  filename: string
  chunk_count: number
  size_bytes: number
}

export interface ChatRequest {
  question: string
  file_ids?: string[]
}

export type StreamEvent =
  | { type: 'token';  content: string }
  | { type: 'done' }
  | { type: 'error';  content: string }

// ── File Endpoints ─────────────────────────────────────────────────────────

export async function uploadFiles(files: File[]): Promise<UploadedFile[]> {
  const form = new FormData()
  files.forEach(f => form.append('files', f))

  const res = await fetch(`${BASE_URL}/upload`, { method: 'POST', body: form })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }))
    throw new Error(err.detail ?? 'Upload failed')
  }
  const data = await res.json()
  return data.uploaded as UploadedFile[]
}

export async function listFiles(): Promise<UploadedFile[]> {
  const res = await fetch(`${BASE_URL}/files`)
  if (!res.ok) throw new Error('Failed to list files')
  const data = await res.json()
  return data.files as UploadedFile[]
}

export async function deleteFile(fileId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/files/${fileId}`, { method: 'DELETE' })
  if (!res.ok) throw new Error('Failed to delete file')
}

// ── Chat SSE Stream ────────────────────────────────────────────────────────

export function streamChat(
  req: ChatRequest,
  onToken: (token: string) => void,
  onDone: () => void,
  onError: (msg: string) => void,
): () => void {
  // We use fetch + ReadableStream because EventSource doesn't support POST
  const controller = new AbortController()

  ;(async () => {
    try {
      const res = await fetch(`${BASE_URL}/chat/stream`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify(req),
        signal:  controller.signal,
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Chat request failed' }))
        onError(err.detail ?? 'Chat request failed')
        return
      }

      const reader = res.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const raw = line.slice(6).trim()
          if (!raw) continue

          try {
            const event: StreamEvent = JSON.parse(raw)
            if (event.type === 'token') onToken(event.content)
            else if (event.type === 'done') { onDone(); return }
            else if (event.type === 'error') { onError(event.content); return }
          } catch {
            // skip malformed SSE lines
          }
        }
      }
      onDone()
    } catch (err: unknown) {
      if ((err as Error).name !== 'AbortError') {
        onError((err as Error).message ?? 'Connection error')
      }
    }
  })()

  // Return cancel function
  return () => controller.abort()
}
