"""
rag_store.py — ChromaDB store for the RAG chatbot corpus.

Storage    : backend/chroma/  (shared persistent dir with the main app, separate collection)
Collection : "rag_chunks_e5"
Embedding  : multilingual-e5-small via ONNX Runtime (see embeddings.py) — French-capable, no torch.

Embeddings are computed explicitly (passage prefix for documents, query prefix for
questions) and passed to Chroma directly, so the collection has NO attached embedding
function — this gives correct E5 asymmetric prefixes and avoids EF-persistence issues.

Retrieval is hybrid: an exact substring lookup for name-like phrases in the question
(so proper-noun / ID queries reliably surface the right document even when short,
tabular text embeds poorly) merged with dense vector search.
"""

import os
import re
import sys
import logging
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embeddings import get_embedder

log = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
BACKEND_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = str(BACKEND_DIR / "chroma")
COLLECTION_NAME = "rag_chunks_e5"

# ── Lazy globals (initialised once on first use) ───────────────────────────────
_client = None
_collection = None


def _init():
    """Initialise ChromaDB client + collection (idempotent). EF is intentionally None."""
    global _client, _collection
    if _collection is not None:
        return
    try:
        import chromadb

        os.makedirs(CHROMA_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=None,            # we always pass embeddings explicitly
            metadata={"hnsw:space": "cosine"},
        )
        log.info("[RAGStore] Ready — %d chunk(s) indexed.", _collection.count())
    except Exception as exc:
        log.error("[RAGStore] Init failed: %s", exc)
        _collection = None


# ── Indexing ──────────────────────────────────────────────────────────────────

def add_chunks_batch(ids: list[str], texts: list[str], metadatas: list[dict]) -> int:
    """Embed (passage prefix) and upsert a batch of chunks. Returns count indexed."""
    if not ids:
        return 0
    try:
        _init()
        if _collection is None:
            return 0
        embeddings = get_embedder().embed(texts, is_query=False).tolist()
        _collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=[{k: str(v) for k, v in m.items()} for m in metadatas],
        )
        return len(ids)
    except Exception as exc:
        log.error("[RAGStore] add_chunks_batch failed: %s", exc)
        return 0


def add_chunk(chunk_id: str, text: str, metadata: dict) -> bool:
    """Embed and upsert a single chunk. Returns True on success."""
    if not text or not text.strip():
        return False
    return add_chunks_batch([chunk_id], [text], [metadata]) == 1


# ── Retrieval ─────────────────────────────────────────────────────────────────

_PROPER_NOUN_RE = re.compile(
    r"\b[A-ZÀ-Ý][a-zà-ÿ'-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ'-]+)+\b"
)


def _extract_proper_nouns(text: str, max_phrases: int = 3) -> list[str]:
    """Pull out name-like phrases (2+ consecutive capitalized words, e.g. 'Loubna Naciri')."""
    seen, out = set(), []
    for m in _PROPER_NOUN_RE.findall(text):
        if m not in seen:
            seen.add(m)
            out.append(m)
        if len(out) >= max_phrases:
            break
    return out


EXACT_MATCH_TOP  = 8    # how many phrase-matching chunks to keep, after re-ranking
EXACT_MATCH_POOL = 20   # candidates fetched per phrase before re-ranking
OWNERSHIP_BOOST  = 0.20 # added when the named person is the document's subject

# Markers that mean the named person is the SUBJECT of the doc (the student whose
# transcript it is, the person an attestation is delivered to, …) rather than just
# someone mentioned in it (e.g. the official who signed it). This disambiguates the
# synthetic dataset, which reuses the same names as signatories across many docs.
_OWNERSHIP_MARKERS = (
    r"[ÉEée]tudiant(?:\(e\))?|[ÉEée]l[èe]ve|Nom(?:\s+et\s+pr[ée]nom)?"
    r"|d[ée]livr[ée]?\s+[àa]|atteste\s+que|certifie\s+que|concernant"
)


def _ownership_boost(text: str, phrase: str) -> float:
    """0.20 if `phrase` appears right after a subject marker, else 0.0."""
    pat = r"(?:" + _OWNERSHIP_MARKERS + r")\s*:?\s*" + re.escape(phrase)
    return OWNERSHIP_BOOST if re.search(pat, text, re.IGNORECASE) else 0.0


def _hits_from_query(res: dict) -> list[dict]:
    """Convert a Chroma query() result into hit dicts."""
    out = []
    if res["ids"] and res["ids"][0]:
        for cid, doc, meta, dist in zip(
            res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0],
        ):
            out.append({"chunk_id": cid, "score": round(1.0 - dist, 4), "text": doc, "metadata": meta})
    return out


# Documents added by users (uploads / the add_document.py script) carry one of these
# `source` values. They live alongside the bulk dataset but are searched separately —
# see _user_docs_search().
USER_SOURCES = ["upload", "manual"]


def _user_docs_search(q_emb: list[float], phrases: list[str]) -> list[dict]:
    """
    Brute-force similarity over USER-added docs only.

    Why: ChromaDB's HNSW index only becomes searchable after compaction, so a freshly
    uploaded document is invisible to the normal vector query() until then. User docs
    are few, and get() (a metadata scan) sees them immediately — so we score them by
    hand here. This guarantees "upload a document, then ask about it" works at once.
    """
    try:
        got = _collection.get(
            where={"source": {"$in": USER_SOURCES}},
            include=["embeddings", "documents", "metadatas"],
        )
    except Exception:
        return []
    ids = got.get("ids") or []
    embs = got.get("embeddings")
    if not ids or embs is None or len(embs) == 0:
        return []

    sims = np.asarray(embs, dtype=np.float32) @ np.asarray(q_emb, dtype=np.float32)
    hits = []
    for i, cid in enumerate(ids):
        text = got["documents"][i]
        score = float(sims[i])
        for phrase in phrases:
            score += _ownership_boost(text, phrase)
        hits.append({
            "chunk_id": cid,
            "score": round(min(1.0, score), 4),
            "text": text,
            "metadata": got["metadatas"][i],
        })
    return hits


def query(question: str, n_results: int = 5) -> list[dict]:
    """
    Hybrid search. Returns [{"chunk_id", "score", "text", "metadata"}, ...]:
      1. For each name-like phrase in the question, the top dataset chunks that CONTAIN
         that phrase, ranked by E5 similarity + an ownership boost (so the right
         person's document wins over docs that merely mention the name).
      2. A brute-force pass over user-added docs (uploads), so freshly added documents
         are answerable immediately despite ChromaDB's HNSW compaction lag.
      3. Plain dense vector search over the bulk dataset.
    All passes are merged, de-duplicated (keeping the highest score), and sorted.
    """
    if not question or not question.strip():
        return []
    try:
        _init()
        if _collection is None or _collection.count() == 0:
            return []

        q_emb = get_embedder().embed_one(question, is_query=True)
        count = _collection.count()
        phrases = _extract_proper_nouns(question)
        candidates: list[dict] = []

        # (1) phrase-filtered dataset matches, ranked by similarity + ownership boost
        for phrase in phrases:
            res = _collection.query(
                query_embeddings=[q_emb],
                n_results=min(EXACT_MATCH_POOL, count),
                where_document={"$contains": phrase},
                include=["documents", "metadatas", "distances"],
            )
            pool = _hits_from_query(res)
            for h in pool:
                h["score"] = round(min(1.0, h["score"] + _ownership_boost(h["text"], phrase)), 4)
            pool.sort(key=lambda h: h["score"], reverse=True)
            candidates.extend(pool[:EXACT_MATCH_TOP])

        # (2) user-added docs (immediately searchable, bypasses HNSW lag)
        candidates.extend(_user_docs_search(q_emb, phrases))

        # (3) plain dense vector search over the bulk dataset
        vector = _collection.query(
            query_embeddings=[q_emb],
            n_results=min(n_results, count),
            include=["documents", "metadatas", "distances"],
        )
        candidates.extend(_hits_from_query(vector))

        # merge: de-dupe by id keeping the highest score, then sort
        best: dict[str, dict] = {}
        for h in candidates:
            if h["chunk_id"] not in best or h["score"] > best[h["chunk_id"]]["score"]:
                best[h["chunk_id"]] = h
        merged = sorted(best.values(), key=lambda h: h["score"], reverse=True)
        return merged[: n_results + EXACT_MATCH_TOP]
    except Exception as exc:
        log.error("[RAGStore] query failed: %s", exc)
        return []


# ── Maintenance ───────────────────────────────────────────────────────────────

def delete_by_upload(upload_doc_id) -> int:
    """Remove all chunks belonging to an uploaded document (by upload_doc_id metadata)."""
    try:
        _init()
        if _collection is None:
            return 0
        before = _collection.count()
        _collection.delete(where={"upload_doc_id": str(upload_doc_id)})
        return before - _collection.count()
    except Exception as exc:
        log.error("[RAGStore] delete_by_upload(%s) failed: %s", upload_doc_id, exc)
        return 0


def chunk_exists(chunk_id: str) -> bool:
    try:
        _init()
        if _collection is None:
            return False
        return len(_collection.get(ids=[chunk_id])["ids"]) > 0
    except Exception:
        return False


def get_chunk_count() -> int:
    try:
        _init()
        if _collection is None:
            return 0
        return _collection.count()
    except Exception:
        return 0
