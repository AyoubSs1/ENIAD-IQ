"""
vector_store.py — ChromaDB wrapper for semantic search & duplicate detection.

Storage  : backend/chroma/  (persistent, never replaces SQLite)
Embedding: chromadb.utils.embedding_functions.ONNXMiniLM_L6_V2 (no PyTorch needed)
Collection: "documents"
"""

import os
import logging
from pathlib import Path

log = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
CHROMA_DIR = str(Path(__file__).parent / "chroma")
COLLECTION_NAME = "documents"

# ── Lazy globals (initialised once on first use) ───────────────────────────────
_client = None
_collection = None
_ef = None          # embedding function


def _init():
    """Initialise ChromaDB client + collection + embedding function (idempotent)."""
    global _client, _collection, _ef
    if _collection is not None:
        return

    try:
        import chromadb
        from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

        os.makedirs(CHROMA_DIR, exist_ok=True)

        _ef = ONNXMiniLM_L6_V2()
        _client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=_ef,
            metadata={"hnsw:space": "cosine"},
        )
        log.info(
            "[ChromaDB] Ready — %d document(s) indexed.", _collection.count()
        )
    except Exception as exc:
        log.error("[ChromaDB] Init failed: %s", exc)
        _collection = None


# ── Public API ────────────────────────────────────────────────────────────────

def add_document(doc_id: str, text: str, metadata: dict) -> bool:
    """Index or update a document. Returns True on success, False on failure."""
    if not text or not text.strip():
        return False
    try:
        _init()
        if _collection is None:
            return False
        # Upsert — safe to call multiple times for the same doc_id
        _collection.upsert(
            ids=[doc_id],
            documents=[text[:10_000]],   # cap at 10k chars to save memory
            metadatas=[{k: str(v) for k, v in metadata.items()}],
        )
        log.info("[ChromaDB] Indexed doc %s.", doc_id)
        return True
    except Exception as exc:
        log.error("[ChromaDB] add_document(%s) failed: %s", doc_id, exc)
        return False


def search_documents(query: str, n_results: int = 5) -> list[dict]:
    """
    Semantic search. Returns:
      [{"doc_id", "score", "snippet", "metadata"}, ...]
    """
    if not query or not query.strip():
        return []
    try:
        _init()
        if _collection is None or _collection.count() == 0:
            return []
        n = min(n_results, _collection.count())
        results = _collection.query(
            query_texts=[query],
            n_results=n,
            include=["documents", "metadatas", "distances"],
        )
        out = []
        for doc_id, doc, meta, dist in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # ChromaDB cosine distance → similarity score
            score = round(1.0 - dist, 4)
            out.append(
                {
                    "doc_id": doc_id,
                    "score": score,
                    "snippet": doc[:200],
                    "metadata": meta,
                }
            )
        return out
    except Exception as exc:
        log.error("[ChromaDB] search_documents failed: %s", exc)
        return []


def find_duplicates(doc_id: str, threshold: float = 0.90) -> list[dict]:
    """
    Find documents with cosine similarity >= threshold to doc_id.
    Returns: [{"doc_id", "similarity_score"}, ...]
    """
    try:
        _init()
        if _collection is None or _collection.count() < 2:
            return []
        # Fetch the source document text
        src = _collection.get(ids=[doc_id], include=["documents"])
        if not src["documents"]:
            return []
        src_text = src["documents"][0]

        n = min(_collection.count(), 20)
        results = _collection.query(
            query_texts=[src_text],
            n_results=n,
            include=["distances"],
        )
        out = []
        for rid, dist in zip(results["ids"][0], results["distances"][0]):
            if rid == doc_id:
                continue
            score = round(1.0 - dist, 4)
            if score >= threshold:
                out.append({"doc_id": rid, "similarity_score": score})
        return sorted(out, key=lambda x: x["similarity_score"], reverse=True)
    except Exception as exc:
        log.error("[ChromaDB] find_duplicates(%s) failed: %s", doc_id, exc)
        return []


def find_similar(doc_id: str, n_results: int = 5) -> list[dict]:
    """
    Top-n most similar documents (regardless of threshold).
    Returns: [{"doc_id", "similarity_score"}, ...]
    """
    try:
        _init()
        if _collection is None or _collection.count() < 2:
            return []
        src = _collection.get(ids=[doc_id], include=["documents"])
        if not src["documents"]:
            return []
        src_text = src["documents"][0]

        n = min(n_results + 1, _collection.count())   # +1 because we'll drop self
        results = _collection.query(
            query_texts=[src_text],
            n_results=n,
            include=["distances"],
        )
        out = []
        for rid, dist in zip(results["ids"][0], results["distances"][0]):
            if rid == doc_id:
                continue
            out.append({"doc_id": rid, "similarity_score": round(1.0 - dist, 4)})
            if len(out) >= n_results:
                break
        return out
    except Exception as exc:
        log.error("[ChromaDB] find_similar(%s) failed: %s", doc_id, exc)
        return []


def delete_document(doc_id: str) -> bool:
    """Remove a document from the vector store."""
    try:
        _init()
        if _collection is None:
            return False
        _collection.delete(ids=[doc_id])
        log.info("[ChromaDB] Deleted doc %s.", doc_id)
        return True
    except Exception as exc:
        log.error("[ChromaDB] delete_document(%s) failed: %s", doc_id, exc)
        return False


def document_exists(doc_id: str) -> bool:
    """Return True if doc_id is already indexed."""
    try:
        _init()
        if _collection is None:
            return False
        result = _collection.get(ids=[doc_id])
        return len(result["ids"]) > 0
    except Exception:
        return False


def get_collection_count() -> int:
    """Total number of indexed documents."""
    try:
        _init()
        if _collection is None:
            return 0
        return _collection.count()
    except Exception:
        return 0
