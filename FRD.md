# Functional Requirements Document (FRD)
## FileAI Assistant — File-Based AI Chatbot

**Version:** 1.0.0  
**Date:** June 2026  
**Status:** Released  
**Repository:** [tarang-ui/RAG_BASED_CHATBOAT](https://github.com/tarang-ui/RAG_BASED_CHATBOAT)

---

## 1. System Overview

FileAI Assistant is a two-tier application:

- **Backend:** Python FastAPI server with a RAG (Retrieval-Augmented Generation) engine. Responsible for file ingestion, text chunking, vector embedding, similarity search, and streaming LLM responses via Groq.
- **Frontend:** React 18 + Vite + TypeScript single-page application. Responsible for file upload UI, chat interface, SSE streaming display, and source citation rendering.

```
┌─────────────────────────────────────────────────────┐
│                   Browser (React + Vite)            │
│  FileUploadPanel  │  ChatPanel                      │
│  useFileUpload()  │  useChat()                      │
│  api/client.ts    │  (fetch + ReadableStream SSE)   │
└────────────────────────────┬────────────────────────┘
                             │ HTTP / SSE
                             ▼
┌─────────────────────────────────────────────────────┐
│               FastAPI Backend (app.py)              │
│  POST /upload  GET /files  DELETE /files/{id}       │
│  POST /chat/stream                                  │
│                    │                                │
│            rag_engine.py                            │
│  FileParser → TextChunker → FAISS → Groq API       │
└─────────────────────────────────────────────────────┘
```

---

## 2. Module Breakdown

### 2.1 Backend Modules

| Module | File | Responsibility |
|--------|------|----------------|
| API Server | `backend/app.py` | HTTP routes, CORS, SSE streaming, request validation |
| RAG Engine | `backend/rag_engine.py` | File parsing, chunking, embedding, FAISS index, retrieval |
| Environment | `backend/.env` | Groq API key (never committed) |
| Template | `backend/.env.template` | Safe placeholder for onboarding |

### 2.2 Frontend Modules

| Module | File | Responsibility |
|--------|------|----------------|
| Entry Point | `src/main.tsx` | React DOM render |
| Root Component | `src/App.tsx` | Layout orchestration, hook wiring |
| API Client | `src/api/client.ts` | HTTP fetch wrappers, SSE stream parsing |
| Upload Hook | `src/hooks/useFileUpload.ts` | Upload state, progress simulation, delete |
| Chat Hook | `src/hooks/useChat.ts` | Message history, streaming lifecycle, cancel |
| Upload Panel | `src/components/FileUploadPanel.tsx` | Drag-drop zone, file list |
| File Chip | `src/components/FileChip.tsx` | Individual file display, icon, delete |
| Chat Panel | `src/components/ChatPanel.tsx` | Message list, input bar, sample hints |
| Message Bubble | `src/components/MessageBubble.tsx` | Rendering Answer/Source format, typing cursor |
| Design System | `src/index.css` | CSS custom properties, glassmorphism, animations |

---

## 3. Functional Requirements

---

### FR-01: File Upload

**Trigger:** User drops files onto the drop zone OR clicks it and selects files.

**Behaviour:**
1. Files are validated for allowed extensions: `.pdf`, `.txt`, `.docx`, `.doc`, `.csv`, `.xlsx`, `.xls`, `.md`.
2. Files exceeding 50 MB are rejected with an error message.
3. Valid files are sent via `POST /upload` as `multipart/form-data`.
4. A simulated progress bar animates from 0% → 85% during upload, then snaps to 100% on completion.
5. Each successfully uploaded file is added to the file list and **auto-selected** for querying.
6. Unsupported file types return HTTP `400` with a descriptive error message.

**Backend processing per file:**
1. Save to a temporary file on disk.
2. Parse text using format-specific parsers (PyMuPDF / python-docx / pandas / plain text).
3. Split text into ~500-word overlapping chunks (80-word overlap).
4. Encode chunks with `sentence-transformers/all-MiniLM-L6-v2`.
5. Normalize embeddings and add to FAISS `IndexFlatIP`.
6. Store `StoredFile` metadata: `id`, `filename`, `chunk_count`, `size_bytes`.
7. Delete the temporary file.
8. Return `{ uploaded: [{ id, filename, chunk_count, size_bytes }] }`.

---

### FR-02: File Listing

**Endpoint:** `GET /files`

**Response:**
```json
{
  "files": [
    { "id": "uuid", "filename": "report.pdf", "chunk_count": 42, "size_bytes": 204800 }
  ]
}
```

Used by the frontend on initial load to restore the in-memory file state if the page is refreshed while the server is running.

---

### FR-03: File Deletion

**Trigger:** User clicks the ✕ button on a file chip.

**Behaviour:**
1. Sends `DELETE /files/{file_id}`.
2. Backend removes the file's chunks from memory and rebuilds the FAISS index without them.
3. Frontend removes the chip from the list and deselects the file.
4. If the file does not exist, returns HTTP `404`.

**FAISS Rebuild Logic:**
- FAISS `IndexFlatIP` does not support selective deletion.
- All remaining chunks are re-encoded and a new index is built from scratch.
- Chunk-to-file mapping (`_chunk_file_ids`) is rebuilt accordingly.

---

### FR-04: File Selection / Deselection

**Trigger:** User clicks a file chip in the sidebar.

**Behaviour:**
- Clicking a non-selected chip **selects** it (highlighted violet border).
- Clicking a selected chip **deselects** it.
- If **no files are selected**, all uploaded files are queried when a message is sent.
- If **one or more files are selected**, only those file IDs are passed to the chat endpoint.

---

### FR-05: Chat — Send Message

**Trigger:** User types in the input textarea and presses **Enter** (or clicks ↑ button).

**Validation:**
- Empty messages are ignored.
- If no files are uploaded, the input is disabled with placeholder "Upload a document first…".

**Frontend flow:**
1. User message appended to message list immediately.
2. A blank assistant message placeholder is added with `streaming: true`.
3. `POST /chat/stream` is called with `{ question, file_ids }`.
4. Tokens stream in via `ReadableStream` (SSE) and are appended to the placeholder message.

---

### FR-06: Chat — SSE Streaming

**Endpoint:** `POST /chat/stream`

**Request body:**
```json
{
  "question": "What is the main conclusion?",
  "file_ids": ["uuid-1", "uuid-2"]   // optional; omit to query all files
}
```

**Backend flow:**
1. Validate question is non-empty and at least one file is loaded.
2. Embed the question using `all-MiniLM-L6-v2`.
3. Search FAISS index for top-6 most similar chunks.
4. If `file_ids` provided, filter results to only chunks from those files.
5. Build system prompt with retrieved context excerpts.
6. Call Groq `llama-3.3-70b-versatile` with `stream=True`, `temperature=0.1`, `max_tokens=1024`.
7. Stream SSE events in this format:

```
data: {"type": "token", "content": "The "}
data: {"type": "token", "content": "main "}
...
data: {"type": "done"}
```

**Error event:**
```
data: {"type": "error", "content": "API error message"}
```

**Frontend SSE parsing:**
- Uses `fetch()` + `ReadableStream` instead of `EventSource` (to support POST).
- Lines prefixed with `data: ` are parsed as JSON.
- `token` events append to the current assistant message.
- `done` event marks the message as complete (`streaming: false`).
- `error` event displays the error inside the message bubble.

---

### FR-07: Strict File-Grounded System Prompt

Every chat request uses a system prompt enforcing file-only answers:

**When context is found:**
```
You are a File-Based AI Assistant. Your ONLY job is to answer questions
using the file content provided below.

STRICT RULES:
1. Answer ONLY from the provided context excerpts.
2. Do NOT use any external knowledge or training data.
3. Do NOT make assumptions or invent information.
4. If the answer is not found, respond EXACTLY:
   "Answer: I cannot find this information in the uploaded file.\nSource: N/A"
5. If unrelated to file, respond EXACTLY:
   "Answer: I can only answer questions based on the uploaded file.\nSource: N/A"

RESPONSE FORMAT:
Answer: <concise, accurate response>
Source: <filename(s) where the answer was found>

CONTEXT FROM UPLOADED FILES:
--- Excerpt 1 (from: report.pdf) ---
<chunk text>
...
```

**When no relevant context is found:**  
A pre-built fallback prompt that directly instructs the model to output the "not found" response without hallucinating.

---

### FR-08: Answer / Source Rendering

**Trigger:** Assistant message content received.

**Parsing logic:**
- Regex: `/^Answer:\s*([\s\S]*?)(?:\n+Source:\s*([\s\S]*))?$/i`
- If match found:
  - **"ANSWER"** label rendered in cyan above the answer text.
  - **Source badge** rendered below the answer with 📄 icon and filename.
  - Source is only shown after streaming completes (not mid-stream).
- If no match (e.g. network error): raw content is displayed as-is.

---

### FR-09: Stop Streaming

**Trigger:** User clicks the ⏹ stop button (appears only during streaming).

**Behaviour:**
1. `AbortController.abort()` is called on the active fetch request.
2. The current assistant message is marked `streaming: false`.
3. Whatever tokens were received so far remain visible.
4. Input is re-enabled immediately.

---

### FR-10: Clear Chat

**Trigger:** User clicks "Clear chat" link (visible only when messages exist).

**Behaviour:**
- All messages are removed from the React state.
- The FAISS index and uploaded files are NOT affected.
- The empty state (with sample hints) is re-displayed.

---

### FR-11: Sample Question Hints

**Trigger:** Shown in the empty chat panel when at least 1 file is uploaded.

**Hints displayed:**
1. 📌 Summarize the main topics covered
2. 🔍 What are the key insights from the document?
3. 📋 List the action items or recommendations
4. ❓ What problem does this document address?

**Behaviour:** Clicking a hint pre-fills the input textarea (excluding the emoji prefix) and focuses the textarea.

---

### FR-12: Health Check

**Endpoint:** `GET /health`

**Response:**
```json
{ "status": "ok", "files_loaded": 3 }
```

Used to confirm the backend is alive and how many files are currently indexed.

---

## 4. Data Flow Diagram

```
User uploads file.pdf
        │
        ▼
POST /upload (multipart)
        │
        ▼
FileParser → raw text (PyMuPDF)
        │
        ▼
TextChunker → ["chunk1", "chunk2", ..., "chunkN"]
  chunk_size=500 words, overlap=80 words
        │
        ▼
SentenceTransformer.encode() → float32 embeddings [N × 384]
        │
        ▼
FAISS IndexFlatIP.add(embeddings)
        │
        ▼
StoredFile saved in memory
        │
        ▼
Response: { id, filename, chunk_count, size_bytes }


User sends: "What is the conclusion?"
        │
        ▼
POST /chat/stream
        │
        ▼
SentenceTransformer.encode(query) → query vector [1 × 384]
        │
        ▼
FAISS.search(query_vector, top_k=6) → [(score, idx), ...]
        │
        ▼
Retrieved chunks filtered by file_ids → context_blocks
        │
        ▼
build_system_prompt(context_blocks) → system_prompt string
        │
        ▼
Groq API (llama-3.3-70b-versatile, stream=True, temp=0.1)
        │
        ▼ SSE token stream
Frontend ReadableStream parser → append to message bubble
        │
        ▼
Stream done → parse Answer / Source → render citation badge
```

---

## 5. API Reference

### `POST /upload`
| Field | Type | Description |
|-------|------|-------------|
| `files` | `UploadFile[]` | One or more files (multipart/form-data) |

**Response `200`:**
```json
{ "uploaded": [{ "id": "uuid", "filename": "doc.pdf", "chunk_count": 18, "size_bytes": 45000 }] }
```
**Error `400`:** Unsupported file type  
**Error `413`:** File exceeds 50 MB  
**Error `422`:** No text could be extracted from file

---

### `GET /files`
**Response `200`:**
```json
{ "files": [{ "id": "uuid", "filename": "doc.pdf", "chunk_count": 18, "size_bytes": 45000 }] }
```

---

### `DELETE /files/{file_id}`
**Response `200`:** `{ "status": "deleted", "file_id": "uuid" }`  
**Error `404`:** File not found

---

### `POST /chat/stream`
**Request:**
```json
{ "question": "string", "file_ids": ["uuid1", "uuid2"] }
```
**Response:** `text/event-stream`  
**Errors `400`:** Empty question or no files loaded

---

### `GET /health`
**Response `200`:** `{ "status": "ok", "files_loaded": 2 }`

---

## 6. File Parsing Matrix

| Extension | Parser | Library |
|-----------|--------|---------|
| `.pdf` | `_parse_pdf()` | PyMuPDF (`fitz`) |
| `.docx`, `.doc` | `_parse_docx()` | `python-docx` |
| `.csv` | `_parse_csv()` | `pandas.read_csv()` |
| `.xlsx`, `.xls` | `_parse_xlsx()` | `pandas.read_excel()` |
| `.txt`, `.md` | `_parse_txt()` | Built-in `open()` with UTF-8 |

---

## 7. Error Handling

| Scenario | Backend Response | Frontend Display |
|----------|-----------------|-----------------|
| Unsupported file type | HTTP 400 | Error toast in upload panel |
| File too large (> 50 MB) | HTTP 413 | Error toast in upload panel |
| No text in file | HTTP 422 | Error toast in upload panel |
| Question sent with no files | HTTP 400 | Error toast in upload panel (guarded) |
| Groq API error | SSE `error` event | Error text in message bubble with ⚠️ icon |
| File not found on delete | HTTP 404 | Error toast |
| Network disconnection | `AbortError` caught silently | No error shown (user cancelled) |

---

## 8. Security Considerations

| Risk | Measure |
|------|---------|
| API key in source code | Stored in `.env` only, `.gitignore` enforced |
| API key in git history | Detected by GitHub Push Protection; use `--amend` + force push to remediate |
| Arbitrary file execution | Files are parsed only for text; no code execution |
| CORS | Currently `allow_origins=["*"]` — restrict to frontend origin in production |
| Temp files | Deleted immediately after parsing via `os.unlink()` in `finally` block |

---

## 9. Configuration Reference

| Variable | Location | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | `backend/.env` | Groq API key for LLM inference |
| `MODEL_NAME` | `backend/app.py` line 34 | LLM model (`llama-3.3-70b-versatile`) |
| `MAX_FILE_SIZE` | `backend/app.py` line 35 | Max upload size (default 50 MB) |
| `chunk_size` | `backend/rag_engine.py` line 58 | Words per chunk (default 500) |
| `overlap` | `backend/rag_engine.py` line 58 | Overlap words between chunks (default 80) |
| `top_k` | `backend/app.py` line 189 | Chunks retrieved per query (default 6) |
| `temperature` | `backend/app.py` line 204 | LLM temperature (default 0.1) |
| `max_tokens` | `backend/app.py` line 205 | Max tokens in response (default 1024) |
| `VITE_API_URL` | `frontend/.env` | Backend base URL (default: empty = proxy) |
| Vite proxy port | `frontend/vite.config.ts` | Dev proxy target: `http://localhost:8000` |
