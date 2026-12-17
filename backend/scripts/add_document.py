"""
add_document.py — add a NEW document to the RAG system, then ask about it.

This is the self-serve version of what the app's upload endpoint does
automatically: extract text -> chunk -> index into the rag_chunks_e5 collection.
After adding, the chatbot can answer from it (try_chatbot.py) and cite it.

Supports .pdf (text-based), .txt and .md. Scanned/image PDFs need OCR
(Tesseract), which the app's upload pipeline handles but this script does not.

Run from RAG_Chatbot/:
    python add_document.py "C:\\path\\to\\file.pdf"     # add a document
    python add_document.py --remove "file.pdf"          # remove it again (by filename)
"""

import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from chunking import split_into_chunks
from rag_store import add_chunks_batch, delete_by_upload, get_chunk_count


def read_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".pdf":
        import pdfplumber
        parts = []
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
        return "\n".join(parts)
    raise SystemExit(f"Unsupported file type: {ext} (use .pdf, .txt or .md)")


def add(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"File not found: {path}")
    text = read_text(path)
    if len(text.strip()) < 20:
        raise SystemExit(
            "No extractable text found. If this is a scanned/image PDF it needs OCR "
            "(Tesseract) — use the app's upload endpoint instead of this script."
        )

    filename = path.name
    chunks = split_into_chunks(text)
    ids = [f"manual_{filename}_{j}" for j in range(len(chunks))]
    metas = [{
        "filename":     filename,
        "doc_type":     "manuel",
        "language":     "fr",
        "source":       "manual",
        "upload_doc_id": filename,     # lets --remove delete by filename
        "chunk_index":  j,
        "total_chunks": len(chunks),
    } for j in range(len(chunks))]

    n = add_chunks_batch(ids, chunks, metas)
    print(f"Indexed {n} chunk(s) from '{filename}'.")
    print(f"Collection now has {get_chunk_count()} chunks.")
    print(f"\nNow ask about it:\n    python try_chatbot.py \"...question about {filename}...\"")


def remove(name: str) -> None:
    removed = delete_by_upload(name)
    print(f"Removed {removed} chunk(s) for '{name}'. Collection now has {get_chunk_count()} chunks.")


def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "--remove":
        remove(" ".join(args[1:]))
    else:
        add(Path(" ".join(args)))


if __name__ == "__main__":
    main()
