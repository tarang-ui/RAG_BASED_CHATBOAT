# 🤖 FileAI Assistant — RAG-Based Document Chatbot

> **Ask questions. Get answers. Only from your documents.**

FileAI Assistant is a full-stack AI chatbot powered by **Retrieval-Augmented Generation (RAG)**. Upload any document and ask questions about it — the AI answers strictly from your file content, never from external knowledge. Every answer includes a source citation so you always know where the information came from.

---

## ✨ Features

- 📂 **Multi-format upload** — PDF, DOCX, DOC, TXT, MD, CSV, XLSX, XLS
- ⚡ **Real-time streaming** — Token-by-token responses via SSE (Server-Sent Events)
- 🔍 **RAG pipeline** — Local embedding + FAISS vector search + Groq LLM inference
- 📌 **Source citations** — Every answer tells you which file it came from
- 🚫 **Zero hallucination** — Explicitly says "not found" when the answer isn't in your file
- 🗂️ **Multi-file selection** — Upload multiple files and selectively query specific ones
- ⏹️ **Stop streaming** — Cancel an in-progress response at any time
- 🖱️ **Drag & drop** — Drop files directly onto the upload zone
- 🗑️ **File removal** — Delete files from the index with a single click

---

## 🏗️ Architecture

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

### Tech Stack

| Layer | Technology |
|-------|-----------|
| **LLM Inference** | Groq API — `llama-3.3-70b-versatile` |
| **Embedding Model** | `sentence-transformers/all-MiniLM-L6-v2` (local, no API cost) |
| **Vector Store** | FAISS `IndexFlatIP` (in-memory cosine similarity) |
| **File Parsing** | PyMuPDF · python-docx · pandas |
| **Backend** | FastAPI + Uvicorn |
| **Frontend** | React 19 + Vite + TypeScript |
| **Styling** | Vanilla CSS (custom design system, glassmorphism) |

---

## 📁 Project Structure

```
RAG_CHATBOAT/
├── backend/
│   ├── app.py              # FastAPI routes, CORS, SSE streaming
│   ├── rag_engine.py       # File parsing, chunking, FAISS indexing, retrieval
│   ├── requirements.txt    # Python dependencies
│   ├── .env                # 🔒 Your API key (never committed)
│   └── .env.template       # Safe placeholder for onboarding
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts           # HTTP fetch wrappers, SSE stream parsing
│   │   ├── components/
│   │   │   ├── ChatPanel.tsx        # Message list, input bar, sample hints
│   │   │   ├── FileUploadPanel.tsx  # Drag-drop zone, file list
│   │   │   ├── MessageBubble.tsx    # Answer/Source rendering, typing cursor
│   │   │   └── FileChip.tsx         # File display, icon, delete button
│   │   ├── hooks/
│   │   │   ├── useChat.ts           # Message history, streaming, cancel
│   │   │   └── useFileUpload.ts     # Upload state, progress, delete
│   │   ├── App.tsx                  # Root layout orchestration
│   │   ├── main.tsx                 # React DOM entry point
│   │   └── index.css                # Design system, CSS custom properties
│   ├── package.json
│   └── vite.config.ts
│
├── FRD.md          # Functional Requirements Document
├── PRD.md          # Product Requirements Document
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- A free **[Groq API key](https://console.groq.com/keys)**

---

### 1. Clone the Repository

```bash
git clone https://github.com/tarang-ui/RAG_BASED_CHATBOAT.git
cd RAG_BASED_CHATBOAT
```

---

### 2. Backend Setup

```bash
cd backend
```

**Install dependencies:**

```bash
pip install -r requirements.txt
```

> ⚠️ First run downloads the `all-MiniLM-L6-v2` embedding model (~80 MB). This happens once automatically.

**Configure your API key:**

```bash
# Copy the template
cp .env.template .env
```

Edit `.env` and add your Groq API key:

```env
GROQ_API_KEY=gsk_your_actual_key_here
```

**Start the backend server:**

```bash
uvicorn app:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

---

### 3. Frontend Setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The app will be available at `http://localhost:5173`.

---

## 🔑 Environment Variables

| Variable | Location | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | `backend/.env` | **Required.** Your Groq API key for LLM inference |
| `VITE_API_URL` | `frontend/.env` | Backend base URL (defaults to Vite proxy → `localhost:8000`) |

> **Security:** The `.env` file is listed in `.gitignore` and will never be committed. Use `.env.template` as a reference when onboarding teammates.

---

## 🔌 API Reference

### `POST /upload`
Upload one or more files for indexing.

**Request:** `multipart/form-data` with `files[]`

**Response `200`:**
```json
{
  "uploaded": [
    { "id": "uuid", "filename": "report.pdf", "chunk_count": 42, "size_bytes": 204800 }
  ]
}
```

| Status | Meaning |
|--------|---------|
| `400` | Unsupported file type |
| `413` | File exceeds 50 MB |
| `422` | No extractable text found in file |

---

### `GET /files`
List all currently indexed files.

**Response `200`:**
```json
{
  "files": [
    { "id": "uuid", "filename": "report.pdf", "chunk_count": 42, "size_bytes": 204800 }
  ]
}
```

---

### `DELETE /files/{file_id}`
Remove a file and its chunks from the index.

| Status | Meaning |
|--------|---------|
| `200` | `{ "status": "deleted", "file_id": "uuid" }` |
| `404` | File not found |

---

### `POST /chat/stream`
Send a question and stream the answer as Server-Sent Events.

**Request:**
```json
{
  "question": "What is the main conclusion?",
  "file_ids": ["uuid-1", "uuid-2"]
}
```
> Omit `file_ids` to query all uploaded files.

**SSE Response (`text/event-stream`):**
```
data: {"type": "token", "content": "The "}
data: {"type": "token", "content": "conclusion "}
...
data: {"type": "done"}
```

---

### `GET /health`
Check server status.

**Response `200`:** `{ "status": "ok", "files_loaded": 3 }`

---

## ⚙️ Configuration

| Parameter | Location | Default | Description |
|-----------|----------|---------|-------------|
| `MODEL_NAME` | `app.py:34` | `llama-3.3-70b-versatile` | Groq LLM model |
| `MAX_FILE_SIZE` | `app.py:35` | `50 MB` | Max upload size |
| `chunk_size` | `rag_engine.py:58` | `500` words | Words per text chunk |
| `overlap` | `rag_engine.py:58` | `80` words | Overlap between chunks |
| `top_k` | `app.py:189` | `6` | Chunks retrieved per query |
| `temperature` | `app.py:204` | `0.1` | LLM temperature |
| `max_tokens` | `app.py:205` | `1024` | Max tokens in response |

---

## 📄 Supported File Types

| Extension | Parser | Library |
|-----------|--------|---------|
| `.pdf` | `_parse_pdf()` | PyMuPDF (`fitz`) |
| `.docx`, `.doc` | `_parse_docx()` | `python-docx` |
| `.csv` | `_parse_csv()` | `pandas.read_csv()` |
| `.xlsx`, `.xls` | `_parse_xlsx()` | `pandas.read_excel()` |
| `.txt`, `.md` | `_parse_txt()` | Built-in `open()` / UTF-8 |

---

## 🛡️ Security Notes

- **API key** is stored in `backend/.env` only — enforced by `.gitignore`
- **GitHub Push Protection** will block accidental key commits
- **CORS** is currently open (`*`) — restrict to your frontend origin in production
- **Temp files** are deleted immediately after parsing via `os.unlink()` in a `finally` block
- Files are parsed for text only — **no code execution** occurs

---

## 🗺️ Roadmap

| Version | Description | Status |
|---------|-------------|--------|
| **v1.0** | Core RAG pipeline, streaming chat, source citations | ✅ Released |
| **v1.1** | Persistent file storage, improved PDF extraction (tables & images) | 🔲 Planned |
| **v1.2** | Chat history export, improved multi-file selection UX | 🔲 Planned |
| **v2.0** | User authentication, role-based document access, admin dashboard | 🔲 Planned |

---

## 📚 Documentation

- [📋 PRD — Product Requirements Document](./PRD.md)
- [📐 FRD — Functional Requirements Document](./FRD.md)

---

## 📝 License

This project is for personal and educational use. See repository settings for license details.
