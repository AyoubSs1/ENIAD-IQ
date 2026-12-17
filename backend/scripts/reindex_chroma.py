"""
reindex_chroma.py — Re-index all processed documents from pfa.db into ChromaDB.
For team members who have pfa.db but not backend/chroma/.
Run once from backend/:
    python reindex_chroma.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database import SessionLocal
from models import Document
from vector_store import add_document, get_collection_count, document_exists


def main():
    db = SessionLocal()
    try:
        docs = (
            db.query(Document)
            .filter(Document.status == "done")
            .all()
        )
        total = len(docs)
        print(f"[reindex_chroma] Found {total} processed documents in pfa.db")
        print(f"[reindex_chroma] ChromaDB currently has {get_collection_count()} documents")
        print()

        added   = 0
        skipped = 0

        for i, doc in enumerate(docs):
            if not doc.analysis or not doc.analysis.extracted_text:
                skipped += 1
                continue

            text = doc.analysis.extracted_text.strip()
            if len(text) < 30:
                skipped += 1
                continue

            doc_id = str(doc.id)

            if document_exists(doc_id):
                skipped += 1
                continue

            ok = add_document(
                doc_id   = doc_id,
                text     = text,
                metadata = {
                    "filename": doc.filename,
                    "doc_type": doc.analysis.doc_type or "autre",
                    "language": doc.analysis.language or "fr",
                },
            )

            if ok:
                added += 1
            else:
                skipped += 1

            if (i + 1) % 100 == 0:
                print(f"  [{i + 1}/{total}] added={added} skipped={skipped}")

    finally:
        db.close()

    print()
    print(f"[reindex_chroma] Done — added {added} documents, skipped {skipped}")
    print(f"[reindex_chroma] ChromaDB total: {get_collection_count()} documents")


if __name__ == "__main__":
    main()
