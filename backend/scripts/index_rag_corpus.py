"""
index_rag_corpus.py — Chunk and vectorize the FULL text of every doc in
classified.jsonl into the "rag_chunks_e5" ChromaDB collection (for the RAG chatbot).

Keeps the entire extracted text (no truncation) and splits long documents into
overlapping chunks (see chunking.py) so nothing is lost. Embeds with the
multilingual-e5 ONNX model (embeddings.py), batched for speed.

Run once from RAG_Chatbot/:
    python index_rag_corpus.py
"""

import sys
import json
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
JSONL_PATH  = BACKEND_DIR / "ocr" / "ocr_output" / "classified.jsonl"

BATCH_SIZE = 64

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chunking import split_into_chunks
from rag_store import add_chunks_batch, get_chunk_count


def main():
    if not JSONL_PATH.exists():
        print(f"[ERROR] File not found: {JSONL_PATH}")
        sys.exit(1)

    lines = JSONL_PATH.read_text(encoding="utf-8").splitlines()
    total = len(lines)
    print(f"[index_rag_corpus] Found {total} lines in classified.jsonl")
    print(f"[index_rag_corpus] rag_chunks_e5 currently has {get_chunk_count()} chunks")
    print()

    ids: list[str] = []
    texts: list[str] = []
    metas: list[dict] = []

    docs_indexed = 0
    chunks_indexed = 0
    skipped = 0

    def flush():
        nonlocal chunks_indexed, ids, texts, metas
        if ids:
            chunks_indexed += add_chunks_batch(ids, texts, metas)
            ids, texts, metas = [], [], []

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            skipped += 1
            continue
        try:
            doc = json.loads(line)
        except json.JSONDecodeError:
            skipped += 1
            continue

        text = doc.get("text") or doc.get("extracted_text") or ""
        if len(text) < 30:
            skipped += 1
            continue

        base_id  = f"dataset_{i}"
        label    = doc.get("predicted_type") or doc.get("doc_type") or "autre"
        language = doc.get("language_detected", "fr")
        filename = doc.get("filename") or doc.get("file") or f"doc_{i}"

        chunks = split_into_chunks(text)
        for j, chunk_text in enumerate(chunks):
            ids.append(f"{base_id}_chunk_{j}")
            texts.append(chunk_text)
            metas.append({
                "doc_type":     label,
                "source":       "classified.jsonl",
                "language":     language,
                "filename":     filename,
                "chunk_index":  j,
                "total_chunks": len(chunks),
            })
            if len(ids) >= BATCH_SIZE:
                flush()
        docs_indexed += 1

        if (i + 1) % 500 == 0:
            flush()
            print(f"  [{i + 1}/{total}] docs={docs_indexed} chunks={chunks_indexed} skipped={skipped}")

    flush()
    print()
    print(f"[index_rag_corpus] Done - {docs_indexed} documents -> {chunks_indexed} chunks indexed, {skipped} docs skipped")
    print(f"[index_rag_corpus] rag_chunks_e5 total: {get_chunk_count()} chunks")


if __name__ == "__main__":
    main()
