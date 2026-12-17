"""
RAG_Chatbot/chatbot_routes.py — RAG chatbot endpoint, mounted into the
backend FastAPI app (see backend/main.py).

  POST /chatbot/ask    Retrieve relevant chunks from rag_chunks (ChromaDB)
                       and ask Groq to answer, grounded in those chunks.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag_store import query as rag_query

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter(prefix="/chatbot", tags=["chatbot"])

GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = (
    "Tu es un assistant qui répond à des questions à propos d'une collection de documents "
    "administratifs et pédagogiques français. Réponds UNIQUEMENT à partir du contexte fourni "
    "ci-dessous. Si la réponse ne se trouve pas dans le contexte, dis-le clairement. "
    "Précise toujours de quel(s) fichier(s) source provient ta réponse."
)


# ── Schemas ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question:  str
    n_results: int = 5


class ChatSource(BaseModel):
    filename: str
    doc_type: str
    score:    float


class ChatResponse(BaseModel):
    answer:  str
    sources: list[ChatSource]


# ── Helpers ──────────────────────────────────────────────────────────────────

def _build_context(hits: list[dict]) -> str:
    blocks = []
    for hit in hits:
        filename = hit["metadata"].get("filename", "inconnu")
        blocks.append(f"[Source: {filename}]\n{hit['text']}")
    return "\n\n---\n\n".join(blocks)


def _dedupe_sources(hits: list[dict], answer: str = "") -> list[ChatSource]:
    """
    Dedupe candidate chunks by filename. When an exact name/phrase match pulls in
    several candidate documents (see rag_store.query's hybrid search), most of
    them end up unused by the model — so if the answer text cites specific
    filenames, narrow the list down to just those instead of returning every
    candidate that was considered.
    """
    best: dict[str, ChatSource] = {}
    for hit in hits:
        filename = hit["metadata"].get("filename", "inconnu")
        doc_type = hit["metadata"].get("doc_type", "inconnu")
        score    = hit["score"]
        if filename not in best or score > best[filename].score:
            best[filename] = ChatSource(filename=filename, doc_type=doc_type, score=score)

    cited = [s for filename, s in best.items() if filename in answer]
    sources = cited or list(best.values())
    return sorted(sources, key=lambda s: s.score, reverse=True)


# ── Route ────────────────────────────────────────────────────────────────────

@router.post("/ask", response_model=ChatResponse)
def ask_chatbot(req: ChatRequest):
    hits = rag_query(req.question, n_results=req.n_results)

    if not hits:
        return ChatResponse(
            answer="Aucun document pertinent n'a été trouvé pour répondre à cette question.",
            sources=[],
        )

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(503, "GROQ_API_KEY manquante : ajoutez-la dans RAG_Chatbot/.env")

    from groq import Groq
    client = Groq(api_key=api_key)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Contexte:\n\n{_build_context(hits)}\n\nQuestion: {req.question}"},
    ]

    answer = None
    last_err: Exception | None = None
    for attempt in range(2):
        try:
            completion = client.chat.completions.create(model=GROQ_MODEL, messages=messages)
            answer = completion.choices[0].message.content
            break
        except Exception as e:
            last_err = e

    if answer is None:
        raise HTTPException(502, f"Erreur lors de l'appel à Groq, réessayez : {last_err}")

    return ChatResponse(answer=answer, sources=_dedupe_sources(hits, answer))
