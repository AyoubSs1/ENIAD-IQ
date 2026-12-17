"""
index_dataset.py — Vectorize 7054 docs from classified.jsonl into ChromaDB.
Run once from backend/:
    python index_dataset.py
"""

import json
import sys
from pathlib import Path

JSONL_PATH = Path(__file__).parent / "ocr" / "ocr_output" / "classified.jsonl"

sys.path.insert(0, str(Path(__file__).parent))
from vector_store import add_document, get_collection_count, document_exists

def main():
    if not JSONL_PATH.exists():
        print(f"[ERROR] File not found: {JSONL_PATH}")
        sys.exit(1)

    lines = JSONL_PATH.read_text(encoding="utf-8").splitlines()
    total = len(lines)
    print(f"[index_dataset] Found {total} lines in classified.jsonl")
    print(f"[index_dataset] ChromaDB currently has {get_collection_count()} documents")
    print()

    added = 0
    skipped = 0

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

        doc_id = f"dataset_{i}"

        if document_exists(doc_id):
            skipped += 1
            continue

        label    = doc.get("predicted_type") or doc.get("doc_type") or "autre"
        language = doc.get("language_detected", "fr")
        filename = doc.get("filename") or doc.get("file") or f"doc_{i}"

        ok = add_document(
            doc_id   = doc_id,
            text     = text[:3000],
            metadata = {
                "doc_type": label,
                "source":   "classified.jsonl",
                "language": language,
                "filename": filename,
            },
        )

        if ok:
            added += 1
        else:
            skipped += 1

        if (i + 1) % 500 == 0:
            print(f"  [{i + 1}/{total}] added={added} skipped={skipped}")

    print()
    print(f"[index_dataset] Done — added {added} documents, skipped {skipped}")
    print(f"[index_dataset] ChromaDB total: {get_collection_count()} documents")


if __name__ == "__main__":
    main()
