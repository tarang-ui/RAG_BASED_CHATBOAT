# File-Based AI Assistant — RAG Engine
# Handles: file parsing, chunking, embedding, vector storage, retrieval

import os
import uuid
import re
from typing import Optional
from dataclasses import dataclass, field

import numpy as np

# ── File parsers ──────────────────────────────────────────────────────────────
def _parse_pdf(path: str) -> str:
    import fitz  # PyMuPDF
    doc = fitz.open(path)
    return "\n".join(page.get_text() for page in doc)


def _parse_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)


def _parse_csv(path: str) -> str:
    import pandas as pd
    df = pd.read_csv(path)
    return df.to_string(index=False)


def _parse_xlsx(path: str) -> str:
    import pandas as pd
    df = pd.read_excel(path)
    return df.to_string(index=False)


def _parse_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def parse_file(path: str, original_filename: str) -> str:
    """Parse any supported file type and return raw text."""
    ext = os.path.splitext(original_filename)[1].lower()
    parsers = {
        ".pdf":  _parse_pdf,
        ".docx": _parse_docx,
        ".doc":  _parse_docx,
        ".csv":  _parse_csv,
        ".xlsx": _parse_xlsx,
        ".xls":  _parse_xlsx,
    }
    parser = parsers.get(ext, _parse_txt)
    return parser(path)


# ── Text Chunker ──────────────────────────────────────────────────────────────
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    """
    Split text into overlapping chunks by word count.
    """
    # Clean up excess whitespace
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    words = text.split()

    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap

    return [c for c in chunks if c.strip()]


# ── Data Models ───────────────────────────────────────────────────────────────
@dataclass
class StoredFile:
    id: str
    filename: str
    chunk_count: int
    size_bytes: int
    # FAISS index range for this file's chunks
    index_start: int = 0
    index_end: int = 0


@dataclass
class RAGEngine:
    """
    In-memory RAG engine.
    - Embeds chunks using sentence-transformers
    - Stores vectors in a FAISS flat index
    - Retrieves top-k chunks on query
    """
    model_name: str = "all-MiniLM-L6-v2"
    _model: object = field(default=None, init=False, repr=False)
    _index: object = field(default=None, init=False, repr=False)
    _chunks: list[str] = field(default_factory=list, init=False)
    _chunk_file_ids: list[str] = field(default_factory=list, init=False)
    _files: dict[str, StoredFile] = field(default_factory=dict, init=False)

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def _get_index(self, dim: int):
        if self._index is None:
            import faiss
            self._index = faiss.IndexFlatIP(dim)  # Inner-product (cosine after normalize)
        return self._index

    def add_file(self, path: str, filename: str, size_bytes: int) -> StoredFile:
        """Parse file, chunk it, embed, add to FAISS index."""
        import faiss

        text = parse_file(path, filename)
        chunks = chunk_text(text)
        if not chunks:
            raise ValueError(f"No text could be extracted from '{filename}'.")

        model = self._get_model()
        embeddings = model.encode(chunks, normalize_embeddings=True, show_progress_bar=False)
        embeddings = np.array(embeddings, dtype="float32")

        dim = embeddings.shape[1]
        index = self._get_index(dim)

        file_id = str(uuid.uuid4())
        index_start = len(self._chunks)
        index.add(embeddings)
        index_end = len(self._chunks) + len(chunks)

        self._chunks.extend(chunks)
        self._chunk_file_ids.extend([file_id] * len(chunks))

        stored = StoredFile(
            id=file_id,
            filename=filename,
            chunk_count=len(chunks),
            size_bytes=size_bytes,
            index_start=index_start,
            index_end=index_end,
        )
        self._files[file_id] = stored
        return stored

    def list_files(self) -> list[StoredFile]:
        return list(self._files.values())

    def get_file(self, file_id: str) -> Optional[StoredFile]:
        return self._files.get(file_id)

    def remove_file(self, file_id: str) -> bool:
        """
        Remove a file's chunks.  We rebuild the index without those chunks
        (FAISS flat index does not support selective deletion).
        """
        import faiss

        if file_id not in self._files:
            return False

        stored = self._files.pop(file_id)

        # Remove chunks belonging to this file
        keep_mask = [fid != file_id for fid in self._chunk_file_ids]
        new_chunks = [c for c, keep in zip(self._chunks, keep_mask) if keep]
        new_fids   = [fid for fid, keep in zip(self._chunk_file_ids, keep_mask) if keep]

        self._chunks = new_chunks
        self._chunk_file_ids = new_fids

        # Rebuild FAISS index
        if new_chunks:
            model = self._get_model()
            embeddings = model.encode(new_chunks, normalize_embeddings=True, show_progress_bar=False)
            embeddings = np.array(embeddings, dtype="float32")
            dim = embeddings.shape[1]
            self._index = faiss.IndexFlatIP(dim)
            self._index.add(embeddings)
        else:
            self._index = None

        # Update index_start / index_end for remaining files (rebuild offsets)
        offset = 0
        for sf in self._files.values():
            count = sf.chunk_count
            sf.index_start = offset
            sf.index_end   = offset + count
            offset += count

        return True

    def retrieve(
        self,
        query: str,
        file_ids: Optional[list[str]] = None,
        top_k: int = 6,
    ) -> list[tuple[str, str]]:
        """
        Embed query, search FAISS, return list of (chunk_text, filename).
        Optionally filter to specific file_ids.
        """
        if not self._chunks or self._index is None:
            return []

        model = self._get_model()
        q_emb = model.encode([query], normalize_embeddings=True, show_progress_bar=False)
        q_emb = np.array(q_emb, dtype="float32")

        # Search more candidates if filtering
        search_k = top_k * 4 if file_ids else top_k
        scores, indices = self._index.search(q_emb, min(search_k, len(self._chunks)))

        results: list[tuple[str, str]] = []
        for idx in indices[0]:
            if idx < 0 or idx >= len(self._chunks):
                continue
            chunk_file_id = self._chunk_file_ids[idx]

            # Filter by file_ids if specified
            if file_ids and chunk_file_id not in file_ids:
                continue

            filename = self._files[chunk_file_id].filename if chunk_file_id in self._files else "unknown"
            results.append((self._chunks[idx], filename))

            if len(results) >= top_k:
                break

        return results


# Singleton engine instance shared across the app
engine = RAGEngine()
