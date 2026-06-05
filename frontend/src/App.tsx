import { useFileUpload } from './hooks/useFileUpload'
import { useChat } from './hooks/useChat'
import { FileUploadPanel } from './components/FileUploadPanel'
import { ChatPanel } from './components/ChatPanel'
import './index.css'

function App() {
  const {
    files,
    selectedIds,
    uploading,
    uploadProgress,
    error: uploadError,
    handleUpload,
    handleDelete,
    toggleSelect,
  } = useFileUpload()

  const {
    messages,
    streaming,
    sendMessage,
    cancelStream,
    clearMessages,
  } = useChat()

  const selectedFileIds = [...selectedIds]

  const handleSend = (text: string) => {
    // If no files selected but some exist, query all
    const ids = selectedFileIds.length > 0 ? selectedFileIds : files.map(f => f.id)
    sendMessage(text, ids)
  }

  return (
    <div className="app-shell">
      {/* ── Header ── */}
      <header className="header" role="banner">
        <div className="header-brand">
          <div className="header-logo" aria-hidden="true">📄</div>
          <h1 className="header-title">FileAI Assistant</h1>
        </div>
        <span className="header-badge">Powered by Groq · llama-3.3-70b</span>
      </header>

      {/* ── Sidebar ── */}
      <FileUploadPanel
        files={files}
        selectedIds={selectedIds}
        uploading={uploading}
        uploadProgress={uploadProgress}
        error={uploadError}
        onUpload={handleUpload}
        onDelete={handleDelete}
        onToggleSelect={toggleSelect}
      />

      {/* ── Chat ── */}
      <ChatPanel
        messages={messages}
        streaming={streaming}
        filesCount={files.length}
        selectedCount={selectedFileIds.length}
        onSend={handleSend}
        onCancel={cancelStream}
        onClear={clearMessages}
      />
    </div>
  )
}

export default App
