# Product Requirements Document (PRD)
## FileAI Assistant — File-Based AI Chatbot

**Version:** 1.0.0  
**Date:** June 2026  
**Status:** Released  
**Repository:** [tarang-ui/RAG_BASED_CHATBOAT](https://github.com/tarang-ui/RAG_BASED_CHATBOAT)

---

## 1. Executive Summary

**FileAI Assistant** is a web-based AI chatbot that answers questions exclusively from documents uploaded by the user. Unlike general-purpose AI assistants, it is strictly grounded in provided file content — it will never hallucinate, use external knowledge, or make assumptions. The system is built for individuals and teams who need a trustworthy, document-aware Q&A tool for private or proprietary content.

---

## 2. Problem Statement

General-purpose LLMs (Large Language Models) frequently:
- Hallucinate answers that sound correct but are factually wrong
- Pull from training data instead of the user's specific document
- Cannot be trusted for document-specific, compliance-sensitive, or proprietary content queries

**There is no lightweight, self-contained tool that lets users interrogate their own documents with zero hallucination risk and instant streaming responses.**

---

## 3. Goals & Objectives

| Goal | Metric |
|------|--------|
| Zero hallucination — answers only from uploaded files | 100% of responses must be file-grounded or explicitly state "not found" |
| Fast response time | First token streamed in < 1 second (Groq LPU) |
| Multi-format support | Support PDF, DOCX, TXT, CSV, XLSX, MD file types |
| Ease of use | User can go from upload to first answer in < 30 seconds |
| Source transparency | Every answer includes the source filename |

---

## 4. Target Users

| Persona | Use Case |
|---------|----------|
| **Students & Researchers** | Query research papers, textbooks, lecture notes |
| **Business Analysts** | Interrogate reports, contracts, financial data (CSV/XLSX) |
| **Legal Professionals** | Ask questions about legal documents, terms, clauses |
| **Developers** | Query technical documentation and README files |
| **Content Teams** | Extract key points, summaries from large content files |

---

## 5. Scope

### In Scope (v1.0)
- File upload (drag & drop + click) for PDF, DOCX, DOC, TXT, MD, CSV, XLSX, XLS
- In-memory RAG pipeline (embedding → vector search → retrieval)
- Real-time token streaming via Groq + SSE
- Multi-file upload and selective file querying
- File removal from the index
- Source citation in every answer
- Strict "not found" fallback when answer is absent from file

### Out of Scope (Future Versions)
- User authentication & accounts
- Persistent file storage between sessions
- Cloud deployment / Docker packaging
- Chat history persistence
- Image/table extraction from PDFs
- API rate limiting per user
- Multi-language support

---

## 6. User Stories

### File Management
- **US-01:** As a user, I want to drag and drop a document onto the upload zone so I can quickly index it without clicking through file dialogs.
- **US-02:** As a user, I want to upload multiple files at once so I can query across several documents simultaneously.
- **US-03:** As a user, I want to see each uploaded file as a chip with its name, size, and chunk count so I know it was processed.
- **US-04:** As a user, I want to remove a file from the index by clicking a delete button on its chip so I can control which documents are active.
- **US-05:** As a user, I want to select/deselect specific files by clicking their chips so I can narrow my query to relevant documents.

### Chat & Q&A
- **US-06:** As a user, I want to type a question and receive a streamed, token-by-token answer so the experience feels responsive.
- **US-07:** As a user, I want the answer to always cite the source filename so I can verify where the information came from.
- **US-08:** As a user, I want the AI to explicitly say "I cannot find this information in the uploaded file" when the answer isn't in my document so I am not misled.
- **US-09:** As a user, I want to press Enter to send a message and Shift+Enter for a new line so the input behaves naturally.
- **US-10:** As a user, I want to stop an in-progress streaming response by clicking a stop button so I can ask a different question.
- **US-11:** As a user, I want sample question hints shown in the empty state so I know what kinds of questions I can ask.
- **US-12:** As a user, I want to clear the chat history so I can start a fresh conversation.

---

## 7. Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Embedding of a 50-page PDF must complete in < 10 seconds |
| **Streaming latency** | First token must appear in < 1.5 seconds after send |
| **File size limit** | Max 50 MB per file |
| **Scalability** | In-memory design, supports up to ~10 files per session |
| **Security** | API key stored in `.env`, never committed to version control |
| **Accessibility** | ARIA roles, keyboard navigation, screen-reader labels |
| **Browser support** | Chrome, Edge, Firefox (latest 2 versions) |
| **Responsiveness** | Two-panel layout adjusts for viewport width |

---

## 8. Tech Stack Summary

| Layer | Technology | Reason |
|-------|-----------|--------|
| LLM Inference | Groq API (`llama-3.3-70b-versatile`) | Ultra-fast LPU inference, free tier available |
| Embedding Model | `sentence-transformers/all-MiniLM-L6-v2` | Local, no API cost, 80MB |
| Vector Store | FAISS (`IndexFlatIP`) | In-memory, cosine similarity, zero setup |
| File Parsing | PyMuPDF, python-docx, pandas | Wide format coverage |
| Backend | FastAPI + Uvicorn | Async SSE streaming, lightweight |
| Frontend | React 18 + Vite + TypeScript | Fast HMR dev, type-safe |
| Styling | Vanilla CSS (custom design system) | No framework overhead |

---

## 9. Release Plan

| Phase | Description | Status |
|-------|-------------|--------|
| **v1.0 — MVP** | Core RAG pipeline, file upload, streaming chat, source citation | ✅ Complete |
| **v1.1** | Persistent file storage between sessions, improved PDF extraction (tables & images) | 🔲 Planned |
| **v1.2** | Chat history export, improved multi-file selection UX, file re-ordering | 🔲 Planned |
| **v2.0** | User authentication, role-based document access, admin dashboard | 🔲 Planned |

---

## 10. Success Metrics

| Metric | Target |
|--------|--------|
| Answer accuracy (file-grounded) | > 95% of answers correctly cite a real chunk from the file |
| Response initiation time | < 1.5 seconds |
| Upload-to-chat time | < 15 seconds for typical documents (< 10 pages) |
| "Not found" accuracy | > 99% — AI never invents an answer when content is absent |

---

## 11. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Groq API key exposure | Medium | High | `.gitignore` for `.env`, use `.env.template` |
| In-memory data loss on server restart | High | Medium | Warn users; plan persistent storage for v1.1 |
| Poor PDF extraction (scanned docs) | Medium | Medium | Document limitation; add OCR in v1.1 |
| Large files cause slow embedding | Medium | Medium | 50 MB cap, show progress indicator |
| FAISS not supporting selective delete | Low | Low | Full index rebuild on delete (acceptable for current scale) |
