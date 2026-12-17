"""
chunking.py — shared text-chunking used by BOTH the bulk dataset indexer
(index_rag_corpus.py) and the live upload pipeline (backend uploads), so a
document is chunked identically no matter how it enters the RAG store.
"""

import re

CHUNK_SIZE    = 1200   # target chars per chunk
CHUNK_OVERLAP = 150    # chars of overlap between consecutive chunks


def split_into_chunks(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks, breaking on sentence/paragraph boundaries where possible."""
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []

    # Prefer splitting on paragraph or sentence boundaries near the target size.
    boundaries = [m.end() for m in re.finditer(r"[.!?]\s+|\n\s*\n", text)]

    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        if end >= len(text):
            chunks.append(text[start:].strip())
            break

        # snap to the nearest boundary before `end`, if one exists within range
        candidates = [b for b in boundaries if start + 200 < b <= end]
        cut = candidates[-1] if candidates else end

        chunks.append(text[start:cut].strip())
        start = max(cut - overlap, start + 1)

    return [c for c in chunks if c]
