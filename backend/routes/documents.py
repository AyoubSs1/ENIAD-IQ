"""
backend/routes/documents.py — tous les endpoints

  POST   /documents/upload
  GET    /documents/
  GET    /documents/stats
  GET    /documents/search?q=&limit=5      ← NEW (semantic search via ChromaDB)
  GET    /documents/{id}
  GET    /documents/{id}/ner
  GET    /documents/{id}/classify-ml
  GET    /documents/{id}/summarize
  GET    /documents/{id}/duplicates        ← NEW
  GET    /documents/{id}/similar           ← NEW
  DELETE /documents/{id}
"""

import os
import sys
import logging
from pathlib import Path
from collections import Counter

log = logging.getLogger(__name__)

import base64
import json
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from database import get_db, SessionLocal
from models import Document, AIAnalysis, Folder, NLPResult, UserRole, PROFESSOR_BLOCKED_TYPES
from schemas import (
    DocumentOut, UploadResponse, StatsOut, NEROut, DuplicateResult, SummaryResult,
    OrganizationPlanOut, FolderGroupOut, FolderDocOut, ApplyOrganizationOut, TaxonomyTypeOut,
)

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from ocr.stage3_ocr import process_file
from ocr.stage4_classify import classify
from ocr.ner import extract_entities
from ocr.classify_ml import get_ml_prediction
from ocr.summarize import get_summary

# ── ChromaDB vector store ─────────────────────────────────────────────────────
from vector_store import (
    add_document   as vs_add,
    search_documents as vs_search,
    find_duplicates  as vs_duplicates,
    find_similar     as vs_similar,
    delete_document  as vs_delete,
)

# ── RAG chatbot store (separate "rag_chunks_e5" collection) ───────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "RAG_Chatbot"))
from chunking import split_into_chunks
from rag_store import add_chunks_batch, delete_by_upload as rag_delete_by_upload

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR         = "uploads"
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff"}
MAX_FILE_SIZE      = 10 * 1024 * 1024


def get_current_user_role(request: Request) -> str:
    """
    Lit le rôle depuis l'en-tête Authorization (Bearer <base64 json>) ou défaut.
    Token = base64({"email": ..., "role": ...}) — voir routes/auth.py.
    Défaut à "professor" (accès restreint) si aucun token n'est fourni.
    """
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return UserRole.PROFESSOR
    token = auth.split(" ", 1)[1].strip()
    try:
        payload = json.loads(base64.b64decode(token).decode("utf-8"))
        role = payload.get("role", UserRole.PROFESSOR)
        return role if role in (UserRole.ADMIN, UserRole.PROFESSOR) else UserRole.PROFESSOR
    except Exception:
        return UserRole.PROFESSOR


def can_access_document(doc: Document, role: str) -> bool:
    """
    Admin → toujours True.
    Professeur → True sauf si le doc_type est dans PROFESSOR_BLOCKED_TYPES.
    Document non encore analysé → visible par tous.
    """
    if role == UserRole.ADMIN:
        return True
    if not doc.analysis:
        return True
    return doc.analysis.doc_type not in PROFESSOR_BLOCKED_TYPES


def _assign_to_folder(db: Session, doc: Document, categorie: str, doc_type: str) -> None:
    """Find-or-create the (categorie, doc_type) Folder and assign the document to it.
    Called right after (re)classification so every document is always visible
    on the Dossiers page without needing a manual 'Appliquer l'organisation'."""
    folder = (
        db.query(Folder)
        .filter(Folder.categorie == categorie, Folder.doc_type == doc_type)
        .first()
    )
    if not folder:
        folder = Folder(
            name         = f"{categorie.capitalize()} / {doc_type.replace('_', ' ').capitalize()}",
            categorie    = categorie,
            doc_type     = doc_type,
            auto_created = True,
        )
        db.add(folder)
        db.flush()
    doc.folder_id = folder.id


# ─── Background pipeline ──────────────────────────────────────────────────────

def process_document(doc_id: int, filepath: str):
    """OCR → Classification → SQLite commit → ChromaDB index."""
    db: Session = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return

        ocr_result = process_file(Path(filepath))
        extracted  = ocr_result.get("text", "")
        clf        = classify(extracted)

        analysis = AIAnalysis(
            document_id       = doc_id,
            doc_type          = clf.get("predicted_type",      "autre"),
            categorie         = clf.get("predicted_categorie", "autre"),
            confidence        = clf.get("confidence",          "low"),
            extracted_text    = extracted[:5000],
            language          = ocr_result.get("language_detected", "fr"),
            char_count        = ocr_result.get("char_count", len(extracted)),
            extraction_method = ocr_result.get("extraction_method", ""),
            error             = None,
        )
        doc.status = "done"
        db.add(analysis)
        _assign_to_folder(db, doc, analysis.categorie, analysis.doc_type)
        db.commit()

        # ── Index in ChromaDB (non-blocking, never crashes the pipeline) ──────
        if extracted.strip():
            vs_add(
                doc_id   = str(doc_id),
                text     = extracted,
                metadata = {
                    "filename": doc.filename,
                    "doc_type": clf.get("predicted_type", "autre"),
                    "language": ocr_result.get("language_detected", "fr"),
                },
            )

            # ── Also index in the RAG chatbot's "rag_chunks_e5" collection ────
            try:
                chunks = split_into_chunks(extracted)
                if chunks:
                    n = len(chunks)
                    ids = [f"doc_{doc_id}_chunk_{j}" for j in range(n)]
                    metas = [{
                        "filename":      doc.filename,
                        "doc_type":      clf.get("predicted_type", "autre"),
                        "language":      ocr_result.get("language_detected", "fr"),
                        "source":        "upload",
                        "upload_doc_id": str(doc_id),
                        "chunk_index":   j,
                        "total_chunks":  n,
                    } for j in range(n)]
                    add_chunks_batch(ids, chunks, metas)
            except Exception as rag_exc:
                log.error("[RAG] failed to index doc %s into rag_chunks_e5: %s", doc_id, rag_exc)

    except Exception as e:
        try:
            analysis = AIAnalysis(
                document_id=doc_id, doc_type="unknown", categorie="unknown",
                confidence="low", extracted_text="", error=str(e),
            )
            doc = db.query(Document).filter(Document.id == doc_id).first()
            if doc:
                doc.status = "error"
            db.add(analysis)
            db.commit()
        except Exception:
            pass
    finally:
        db.close()


# ─── POST /documents/upload ───────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Format non supporté: {ext}. Acceptés : {', '.join(ALLOWED_EXTENSIONS)}")

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(400, "Fichier trop volumineux (max 10 MB)")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filepath = os.path.join(UPLOAD_DIR, file.filename)
    with open(filepath, "wb") as f:
        f.write(contents)

    doc = Document(
        filename=file.filename, filepath=filepath,
        file_size=len(contents), file_format=ext.lstrip("."), status="pending",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document, doc.id, filepath)

    return UploadResponse(
        message="Document reçu. Traitement OCR en cours…",
        document_id=doc.id,
        status="pending",
    )


# ─── GET /documents/stats ─────────────────────────────────────────────────────

@router.get("/stats", response_model=StatsOut, tags=["stats"])
def get_stats(request: Request, db: Session = Depends(get_db)):
    role  = get_current_user_role(request)
    docs  = [d for d in db.query(Document).all() if can_access_document(d, role)]
    types = [
        d.analysis.doc_type for d in docs
        if d.analysis and d.analysis.doc_type not in ("unknown", None)
    ]
    return StatsOut(
        total   = len(docs),
        done    = sum(1 for d in docs if d.status == "done"),
        pending = sum(1 for d in docs if d.status == "pending"),
        error   = sum(1 for d in docs if d.status == "error"),
        by_type = dict(Counter(types)),
    )


# ─── GET /documents/search ────────────────────────────────────────────────────

@router.get("/search")
def semantic_search(
    request: Request,
    q:     str = Query(..., min_length=1, description="Requête de recherche sémantique"),
    limit: int = Query(5, ge=1, le=20),
    db:    Session = Depends(get_db),
):
    """
    Recherche sémantique via ChromaDB.

    ChromaDB contient deux familles de doc_id :
      - documents uploadés par l'app  → id numérique (ex: "3"), présent dans SQLite
      - corpus d'entraînement en vrac → id du genre "dataset_4582", absent de SQLite
    Les deux sont retournés ; seuls les premiers sont vérifiés contre le rôle via
    can_access_document() (les seconds n'ont pas de ligne Document/AIAnalysis —
    on applique le même filtre PROFESSOR_BLOCKED_TYPES directement sur leur
    doc_type de métadonnées).
    """
    if not q or not q.strip():
        return []

    role          = get_current_user_role(request)
    chroma_results = vs_search(q.strip(), n_results=limit)
    if not chroma_results:
        return []

    response = []
    for hit in chroma_results:
        doc_id_str = hit["doc_id"]
        metadata   = hit.get("metadata", {})
        snippet    = hit.get("snippet", "")
        score      = hit.get("score", 0.0)

        sqlite_doc = None
        if doc_id_str.isdigit():
            sqlite_doc = db.query(Document).filter(Document.id == int(doc_id_str)).first()

        if sqlite_doc and sqlite_doc.analysis:
            if not can_access_document(sqlite_doc, role):
                continue
            response.append({
                "doc_id":   sqlite_doc.id,
                "filename": sqlite_doc.filename,
                "doc_type": sqlite_doc.analysis.doc_type or "",
                "score":    round(score, 4),
                "snippet":  snippet,
                "source":   "uploaded",
            })
        else:
            doc_type = metadata.get("doc_type", "")
            if role != UserRole.ADMIN and doc_type in PROFESSOR_BLOCKED_TYPES:
                continue
            response.append({
                "doc_id":   doc_id_str,
                "filename": metadata.get("filename", doc_id_str),
                "doc_type": doc_type,
                "score":    round(score, 4),
                "snippet":  snippet,
                "source":   "dataset",
            })

    return response


# ─── GET /documents/ ──────────────────────────────────────────────────────────

@router.get("/", response_model=list[DocumentOut])
def list_documents(
    request: Request,
    skip:   int = 0,
    limit:  int = 50,
    status: str = None,
    db:     Session = Depends(get_db),
):
    role = get_current_user_role(request)
    q = db.query(Document)
    if status:
        q = q.filter(Document.status == status)
    docs = q.order_by(Document.uploaded_at.desc()).offset(skip).limit(limit).all()
    return [d for d in docs if can_access_document(d, role)]


# ─── Auto-organize helpers ────────────────────────────────────────────────────

def _build_organization_plan(db: Session) -> OrganizationPlanOut:
    docs = (
        db.query(Document)
        .join(AIAnalysis)
        .filter(Document.status == "done")
        .all()
    )

    groups: dict[tuple[str, str], list[Document]] = {}
    for doc in docs:
        categorie = doc.analysis.categorie or "autre"
        doc_type  = doc.analysis.doc_type or "autre"
        groups.setdefault((categorie, doc_type), []).append(doc)

    group_outs = []
    for (categorie, doc_type), group_docs in groups.items():
        group_outs.append(FolderGroupOut(
            folder_name = f"{categorie.capitalize()} / {doc_type.replace('_', ' ').capitalize()}",
            categorie   = categorie,
            doc_type    = doc_type,
            documents   = [FolderDocOut(id=d.id, filename=d.filename) for d in group_docs],
            count       = len(group_docs),
        ))
    group_outs.sort(key=lambda g: g.count, reverse=True)

    total_documents = len(docs)
    categorie_counts = Counter(doc.analysis.categorie or "autre" for doc in docs)
    if categorie_counts:
        dominant_categorie, dominant_count = categorie_counts.most_common(1)[0]
        dominant_percent = round((dominant_count / total_documents) * 100, 1) if total_documents else 0.0
    else:
        dominant_categorie, dominant_percent = "autre", 0.0

    return OrganizationPlanOut(
        groups             = group_outs,
        total_documents    = total_documents,
        total_groups       = len(group_outs),
        dominant_categorie = dominant_categorie,
        dominant_percent   = dominant_percent,
    )


# ─── POST /documents/auto-organize ────────────────────────────────────────────

@router.post("/auto-organize", response_model=OrganizationPlanOut)
def auto_organize_plan(db: Session = Depends(get_db)):
    """Calcule le plan d'organisation (sans rien créer en base)."""
    return _build_organization_plan(db)


# ─── GET /documents/organization ──────────────────────────────────────────────

@router.get("/organization", response_model=OrganizationPlanOut)
def get_organization(db: Session = Depends(get_db)):
    """Même format que /auto-organize — état d'organisation courant calculé à la volée."""
    return _build_organization_plan(db)


# ─── POST /documents/auto-organize/apply ──────────────────────────────────────

@router.post("/auto-organize/apply", response_model=ApplyOrganizationOut)
def apply_organization(db: Session = Depends(get_db)):
    """Crée les dossiers (Folder) du plan et y assigne les documents."""
    plan = _build_organization_plan(db)

    folders_created = 0
    documents_assigned = 0

    for group in plan.groups:
        folder = (
            db.query(Folder)
            .filter(Folder.categorie == group.categorie, Folder.doc_type == group.doc_type)
            .first()
        )
        if not folder:
            folder = Folder(
                name         = group.folder_name,
                categorie    = group.categorie,
                doc_type     = group.doc_type,
                auto_created = True,
            )
            db.add(folder)
            db.flush()  # get folder.id without committing yet
            folders_created += 1

        for doc_ref in group.documents:
            doc = db.query(Document).filter(Document.id == doc_ref.id).first()
            if doc and doc.folder_id != folder.id:
                doc.folder_id = folder.id
                documents_assigned += 1

    db.commit()

    return ApplyOrganizationOut(
        success            = True,
        folders_created    = folders_created,
        documents_assigned = documents_assigned,
    )


# ─── GET /documents/folders ───────────────────────────────────────────────────

@router.get("/folders", response_model=list[FolderGroupOut])
def list_folders(db: Session = Depends(get_db)):
    """Retourne tous les dossiers auto-créés avec leurs documents assignés."""
    folders = db.query(Folder).filter(Folder.auto_created == True).all()  # noqa: E712
    result = []
    for folder in folders:
        result.append(FolderGroupOut(
            folder_name = folder.name,
            categorie   = folder.categorie or "autre",
            doc_type    = folder.doc_type or "autre",
            documents   = [FolderDocOut(id=d.id, filename=d.filename) for d in folder.documents],
            count       = len(folder.documents),
        ))
    return result


# ─── GET /documents/taxonomy ──────────────────────────────────────────────────

@router.get("/taxonomy", response_model=list[TaxonomyTypeOut])
def get_taxonomy():
    """Les 17 types de documents reconnus par le classifieur, avec leur catégorie."""
    from ocr.stage4_classify import CATEGORIE_MAP
    return [TaxonomyTypeOut(doc_type=dt, categorie=cat) for dt, cat in CATEGORIE_MAP.items()]


# ─── GET /documents/{id} ──────────────────────────────────────────────────────

@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, request: Request, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, f"Document {doc_id} introuvable")
    role = get_current_user_role(request)
    if not can_access_document(doc, role):
        raise HTTPException(403, "Accès refusé — document administratif réservé aux administrateurs")
    return doc


# ─── POST /documents/{id}/reclassify ──────────────────────────────────────────

@router.post("/{doc_id}/reclassify", response_model=DocumentOut)
def reclassify_document(doc_id: int, db: Session = Depends(get_db)):
    """
    Ré-exécute classify() (les 17 types) sur le texte déjà extrait — sans refaire l'OCR.
    Utile quand de nouvelles règles de classification sont ajoutées après l'analyse initiale.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, f"Document {doc_id} introuvable")
    if not doc.analysis or not doc.analysis.extracted_text.strip():
        raise HTTPException(404, "Aucun texte extrait à reclassifier")

    result = classify(doc.analysis.extracted_text)
    doc.analysis.doc_type   = result["predicted_type"]
    doc.analysis.categorie  = result["predicted_categorie"]
    doc.analysis.confidence = result["confidence"]
    _assign_to_folder(db, doc, doc.analysis.categorie, doc.analysis.doc_type)
    db.commit()
    db.refresh(doc)
    return doc


# ─── GET /documents/{id}/ner ──────────────────────────────────────────────────

@router.get("/{doc_id}/ner", response_model=NEROut)
def get_document_ner(doc_id: int, db: Session = Depends(get_db)):
    # 1. Check cache
    cached = db.query(NLPResult).filter(
        NLPResult.document_id == doc_id,
        NLPResult.task == "ner",
    ).first()
    if cached:
        return json.loads(cached.result_json)

    # 2. Not cached → compute
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:               raise HTTPException(404, "Document introuvable")
    if doc.status == "pending": raise HTTPException(202, "Traitement en cours")
    if doc.status == "error":   raise HTTPException(422, "OCR échoué")

    analysis = doc.analysis
    if not analysis or not analysis.extracted_text.strip():
        raise HTTPException(404, "Aucun texte extrait")

    try:
        ner = extract_entities(analysis.extracted_text)
    except RuntimeError as e:
        raise HTTPException(503, f"Modèle NER indisponible : {e}")
    except Exception as e:
        raise HTTPException(500, f"Erreur NER : {e}")

    result = {"doc_id": doc_id, "filename": doc.filename,
              "doc_type": analysis.doc_type or "", **ner}

    # 3. Save to cache
    db.add(NLPResult(
        document_id = doc_id,
        task        = "ner",
        model_name  = "spacy_fr_core_news_md",
        result_json = json.dumps(result, ensure_ascii=False),
        score       = None,
        created_at  = datetime.utcnow(),
    ))
    db.commit()

    return result


# ─── GET /documents/{id}/classify-ml ─────────────────────────────────────────

@router.get("/{doc_id}/classify-ml")
def get_ml_classification(doc_id: int, db: Session = Depends(get_db)):
    # 1. Check cache
    cached = db.query(NLPResult).filter(
        NLPResult.document_id == doc_id,
        NLPResult.task == "ml",
    ).first()
    if cached:
        return json.loads(cached.result_json)

    # 2. Not cached → compute
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:               raise HTTPException(404, "Document introuvable")
    if doc.status == "pending": raise HTTPException(202, "Traitement en cours")
    if doc.status == "error":   raise HTTPException(422, "OCR échoué")

    analysis = doc.analysis
    if not analysis or not analysis.extracted_text.strip():
        raise HTTPException(404, "Aucun texte extrait")

    ml = get_ml_prediction(analysis.extracted_text)
    result = {
        "doc_id":        doc_id,
        "filename":      doc.filename,
        "keyword_type":  analysis.doc_type,
        "ml_type":       ml["predicted_type"],
        "ml_confidence": ml["confidence"],
        "ml_score":      ml["confidence_score"],
        "model":         ml["model"],
        "top3":          ml["top3"],
        "agreement":     analysis.doc_type == ml["predicted_type"],
    }

    # 3. Save to cache
    db.add(NLPResult(
        document_id = doc_id,
        task        = "ml",
        model_name  = "svm_rf_ensemble",
        result_json = json.dumps(result, ensure_ascii=False),
        score       = None,
        created_at  = datetime.utcnow(),
    ))
    db.commit()

    return result


# ─── GET /documents/{id}/summarize ───────────────────────────────────────────

@router.get("/{doc_id}/summarize", response_model=SummaryResult)
def get_document_summary(
    doc_id:        int,
    sentences:     int = 3,
    max_chars:     int = None,
    force_refresh: bool = False,
    db:            Session = Depends(get_db),
):
    # 1. Check cache (unless the caller asked for a fresh regeneration).
    # The cached result is only reusable if it was generated with the SAME
    # max_chars/sentences — otherwise every slider change would silently
    # keep returning the first-ever summary.
    if not force_refresh:
        cached = db.query(NLPResult).filter(
            NLPResult.document_id == doc_id,
            NLPResult.task == "summary",
        ).first()
        if cached:
            cached_result = json.loads(cached.result_json)
            if cached_result.get("max_chars_applied") == max_chars and cached_result.get("sentences_used_param", sentences) == sentences:
                return cached_result

    # 2. Not cached (or force_refresh) → compute
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:               raise HTTPException(404, "Document introuvable")
    if doc.status == "pending": raise HTTPException(202, "Document en cours de traitement")
    if doc.status == "error":   raise HTTPException(422, "OCR échoué")

    analysis = doc.analysis
    if not analysis or not analysis.extracted_text.strip():
        raise HTTPException(404, "Aucun texte extrait disponible")

    n        = max(1, min(10, sentences))
    doc_type = analysis.doc_type or "autre"
    result   = get_summary(analysis.extracted_text, n_sentences=n, doc_type=doc_type, max_chars=max_chars)

    raw       = result["summary"]
    paragraph = " ".join(raw.split())
    if paragraph and not paragraph.endswith("."):
        paragraph += "."
    result["summary"] = paragraph

    result = {"doc_id": doc_id, "filename": doc.filename, "doc_type": analysis.doc_type, **result}
    result["sentences_used_param"] = sentences

    # 3. Save to cache — overwrite any existing row for this doc (force_refresh case included)
    existing = db.query(NLPResult).filter(
        NLPResult.document_id == doc_id,
        NLPResult.task == "summary",
    ).first()
    if existing:
        existing.model_name  = "mT5_multilingual_XLSum"
        existing.result_json = json.dumps(result, ensure_ascii=False)
        existing.score       = None
        existing.created_at  = datetime.utcnow()
    else:
        db.add(NLPResult(
            document_id = doc_id,
            task        = "summary",
            model_name  = "mT5_multilingual_XLSum",
            result_json = json.dumps(result, ensure_ascii=False),
            score       = None,
            created_at  = datetime.utcnow(),
        ))
    db.commit()

    return result


# ─── GET /documents/{id}/duplicates ──────────────────────────────────────────

@router.get("/{doc_id}/duplicates", response_model=list[DuplicateResult])
def get_duplicates(
    doc_id:    int,
    threshold: float = Query(0.90, ge=0.0, le=1.0),
    db:        Session = Depends(get_db),
):
    """
    Retourne les documents avec une similarité cosinus >= threshold.
    Utile pour détecter les doublons ou quasi-doublons.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, f"Document {doc_id} introuvable")

    hits = vs_duplicates(str(doc_id), threshold=threshold)
    results = []
    for hit in hits:
        try:
            did = int(hit["doc_id"])
        except (ValueError, TypeError):
            continue
        d = db.query(Document).filter(Document.id == did).first()
        if not d:
            continue
        results.append(DuplicateResult(
            doc_id           = did,
            filename         = d.filename,
            doc_type         = d.analysis.doc_type if d.analysis else "inconnu",
            similarity_score = hit["similarity_score"],
        ))
    return results


# ─── GET /documents/{id}/similar ─────────────────────────────────────────────

@router.get("/{doc_id}/similar", response_model=list[DuplicateResult])
def get_similar(
    doc_id: int,
    limit:  int = Query(5, ge=1, le=20),
    db:     Session = Depends(get_db),
):
    """Top-N documents les plus proches sémantiquement."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, f"Document {doc_id} introuvable")

    hits = vs_similar(str(doc_id), n_results=limit)
    results = []
    for hit in hits:
        try:
            did = int(hit["doc_id"])
        except (ValueError, TypeError):
            continue
        d = db.query(Document).filter(Document.id == did).first()
        if not d:
            continue
        results.append(DuplicateResult(
            doc_id           = did,
            filename         = d.filename,
            doc_type         = d.analysis.doc_type if d.analysis else "inconnu",
            similarity_score = hit["similarity_score"],
        ))
    return results




# ─── DELETE /documents/{id} ───────────────────────────────────────────────────

@router.delete("/{doc_id}", status_code=204)
def delete_document_endpoint(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document introuvable")

    if doc.analysis:
        db.delete(doc.analysis)
    db.delete(doc)
    db.commit()

    # Remove from ChromaDB (safe even if not indexed)
    vs_delete(str(doc_id))
    rag_delete_by_upload(doc_id)
