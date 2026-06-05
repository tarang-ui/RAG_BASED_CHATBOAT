"""
File-Based AI Assistant — FastAPI Backend
Endpoints:
  POST   /upload          Upload one or more files
  GET    /files           List uploaded files
  DELETE /files/{id}      Remove a file
  POST   /chat/stream     SSE streaming chat (file-grounded)
  GET    /health          Health check
"""

import os
import json
import tempfile
import asyncio
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

from rag_engine import engine

# ── Setup ─────────────────────────────────────────────────────────────────────
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is not set. Check your .env file.")

groq_client = Groq(api_key=GROQ_API_KEY)
MODEL_NAME   = "llama-3.3-70b-versatile"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

app = FastAPI(title="File-Based AI Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Helpers ───────────────────────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".doc", ".csv", ".xlsx", ".xls", ".md"}

def validate_extension(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    return ext


def build_system_prompt(context_blocks: list[tuple[str, str]]) -> str:
    """Build a strict file-grounded system prompt with retrieved context."""
    if not context_blocks:
        return (
            "You are a File-Based AI Assistant. "
            "No relevant content was found in the uploaded files for this query. "
            "Respond exactly with: "
            "\"Answer: I cannot find this information in the uploaded file.\"\n"
            "Source: N/A"
        )

    # Deduplicate filenames for source listing
    seen_files: set[str] = set()
    context_str = ""
    for i, (chunk, fname) in enumerate(context_blocks, 1):
        context_str += f"\n--- Excerpt {i} (from: {fname}) ---\n{chunk}\n"
        seen_files.add(fname)

    sources = ", ".join(sorted(seen_files))

    return f"""You are a File-Based AI Assistant. Your ONLY job is to answer questions using the file content provided below.

STRICT RULES:
1. Answer ONLY from the provided context excerpts.
2. Do NOT use any external knowledge or training data.
3. Do NOT make assumptions or invent information.
4. If the answer is not found in the context, respond EXACTLY:
   "Answer: I cannot find this information in the uploaded file.\\nSource: N/A"
5. If the user asks something unrelated to the file content, respond EXACTLY:
   "Answer: I can only answer questions based on the uploaded file.\\nSource: N/A"

RESPONSE FORMAT (always use this format):
Answer: <your concise, accurate response>

Source: <filename(s) where the answer was found>

CONTEXT FROM UPLOADED FILES:
{context_str}
Relevant source files: {sources}
"""


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "files_loaded": len(engine.list_files())}


@app.post("/upload")
async def upload_files(files: list[UploadFile] = File(...)):
    """Upload and index one or more files."""
    results = []

    for upload in files:
        validate_extension(upload.filename or "")

        content = await upload.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"'{upload.filename}' exceeds 50MB limit.")

        # Write to temp file for parsing
        suffix = os.path.splitext(upload.filename or "file")[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            stored = engine.add_file(tmp_path, upload.filename or "unknown", len(content))
            results.append({
                "id":          stored.id,
                "filename":    stored.filename,
                "chunk_count": stored.chunk_count,
                "size_bytes":  stored.size_bytes,
            })
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
        finally:
            os.unlink(tmp_path)

    return {"uploaded": results}


@app.get("/files")
async def list_files():
    """List all currently indexed files."""
    files = engine.list_files()
    return {
        "files": [
            {
                "id":          f.id,
                "filename":    f.filename,
                "chunk_count": f.chunk_count,
                "size_bytes":  f.size_bytes,
            }
            for f in files
        ]
    }


@app.delete("/files/{file_id}")
async def delete_file(file_id: str):
    """Remove a file from the index."""
    removed = engine.remove_file(file_id)
    if not removed:
        raise HTTPException(status_code=404, detail="File not found.")
    return {"status": "deleted", "file_id": file_id}


# ── Chat request model ────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    question: str
    file_ids: Optional[list[str]] = None  # None = search all files


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """
    SSE streaming endpoint.
    Retrieves relevant chunks, builds a strict system prompt, streams Groq response.
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    if not engine.list_files():
        raise HTTPException(status_code=400, detail="No files uploaded yet. Please upload a file first.")

    # Retrieve relevant context
    file_ids = req.file_ids if req.file_ids else None
    context_blocks = engine.retrieve(req.question, file_ids=file_ids, top_k=6)

    system_prompt = build_system_prompt(context_blocks)

    messages = [
        {"role": "system",  "content": system_prompt},
        {"role": "user",    "content": req.question},
    ]

    async def event_generator():
        try:
            stream = groq_client.chat.completions.create(
                messages=messages,
                model=MODEL_NAME,
                stream=True,
                temperature=0.1,   # Low temp for factual, grounded answers
                max_tokens=1024,
            )

            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    payload = json.dumps({"type": "token", "content": delta})
                    yield f"data: {payload}\n\n"
                    await asyncio.sleep(0)  # yield control

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            error_payload = json.dumps({"type": "error", "content": str(e)})
            yield f"data: {error_payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":               "no-cache",
            "X-Accel-Buffering":           "no",
            "Access-Control-Allow-Origin": "*",
        },
    )
