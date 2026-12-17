from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class UserRole:
    ADMIN     = "admin"
    PROFESSOR = "professor"


# Real doc_type values from ocr/stage4_classify.py — administrative types hidden from professors.
PROFESSOR_BLOCKED_TYPES = {
    "decision_administrative", "contrat_convention", "appel_offres",
    "formulaire_demande", "note_service_circulaire", "correspondance_officielle",
    "attestation_certificat", "facture",
}


class Role(Base):
    __tablename__ = "roles"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, unique=True, index=True)   # user | admin | supervisor
    description = Column(String, default="")

    users = relationship("User", back_populates="role_obj")


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String, unique=True, index=True)
    email      = Column(String, unique=True, index=True)
    role       = Column(String, default="user")   # legacy denormalized role (kept for compat)
    role_id    = Column(Integer, ForeignKey("roles.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    role_obj   = relationship("Role", back_populates="users")
    documents  = relationship("Document", back_populates="owner")
    folders    = relationship("Folder", back_populates="owner")
    audit_logs = relationship("AuditLog", back_populates="user")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id         = Column(Integer, primary_key=True, index=True)
    action     = Column(String, nullable=False)    # upload | delete | login | classify …
    details    = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=True)

    user = relationship("User", back_populates="audit_logs")


class Folder(Base):
    __tablename__ = "folders"

    id        = Column(Integer, primary_key=True, index=True)
    name      = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey("folders.id"), nullable=True)
    owner_id  = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    categorie    = Column(String, nullable=True)    # "administratif" — set for auto-organize folders
    doc_type     = Column(String, nullable=True)    # "note_service" — set for auto-organize folders
    auto_created = Column(Boolean, default=False)   # True if created by the auto-organize workflow

    owner    = relationship("User", back_populates="folders")
    parent   = relationship("Folder", remote_side=[id], back_populates="children")
    children = relationship("Folder", back_populates="parent")
    documents = relationship("Document", back_populates="folder")


class Tag(Base):
    __tablename__ = "tags"

    id   = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)


class DocumentTag(Base):
    __tablename__ = "document_tags"

    id          = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    tag_id      = Column(Integer, ForeignKey("tags.id"), nullable=False)


class Categorie(Base):
    __tablename__ = "categories"

    id   = Column(Integer, primary_key=True, index=True)
    nom  = Column(String, unique=True, index=True)   # administratif | pédagogique | …

    sous_types = relationship("SousType", back_populates="categorie")


class SousType(Base):
    __tablename__ = "sous_types"

    id           = Column(Integer, primary_key=True, index=True)
    nom          = Column(String, nullable=False)    # note_service | cours | examen …
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    categorie = relationship("Categorie", back_populates="sous_types")


class Document(Base):
    __tablename__ = "documents"

    id          = Column(Integer, primary_key=True, index=True)
    filename    = Column(String, nullable=False)
    filepath    = Column(String, nullable=False)
    file_size   = Column(Integer, default=0)        # bytes
    file_format = Column(String, default="")        # pdf | png | jpg …
    status      = Column(String, default="pending") # pending | done | error
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    folder_id   = Column(Integer, ForeignKey("folders.id"), nullable=True)

    owner    = relationship("User", back_populates="documents")
    folder   = relationship("Folder", back_populates="documents")
    analysis = relationship("AIAnalysis", back_populates="document", uselist=False)
    nlp_results = relationship("NLPResult", back_populates="document")
    reports     = relationship("Report", back_populates="document")
    search_index = relationship("SearchIndex", back_populates="document", uselist=False)


class AIAnalysis(Base):
    __tablename__ = "ai_analysis"

    id             = Column(Integer, primary_key=True, index=True)
    doc_type       = Column(String, default="autre")      # note_service | cours | …
    categorie      = Column(String, default="autre")      # administratif | pédagogique | …
    confidence     = Column(String, default="low")        # high | medium | low
    extracted_text = Column(Text,   default="")
    language       = Column(String, default="fr")         # fr | ar | en
    char_count     = Column(Integer, default=0)
    extraction_method = Column(String, default="")        # pdfplumber | tesseract
    error          = Column(String, nullable=True)
    processed_at   = Column(DateTime, default=datetime.utcnow)
    document_id    = Column(Integer, ForeignKey("documents.id"), nullable=False)

    document = relationship("Document", back_populates="analysis")


class NLPResult(Base):
    """Generic NLP-task result row (NER / classification-ML / résumé), one per run."""
    __tablename__ = "nlp_results"

    id          = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    task        = Column(String, nullable=False)    # ner | classify_ml | summarize
    model_name  = Column(String, default="")         # spaCy fr_core_news | SVM+RF | TextRank
    result_json = Column(Text, default="")           # serialized result payload
    score       = Column(Float, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="nlp_results")
    entities = relationship("Entity", back_populates="nlp_result")


class Entity(Base):
    """One extracted named entity, linked to the NER NLPResult it came from."""
    __tablename__ = "entities"

    id            = Column(Integer, primary_key=True, index=True)
    nlp_result_id = Column(Integer, ForeignKey("nlp_results.id"), nullable=False)
    text          = Column(String, nullable=False)
    label         = Column(String, nullable=False)   # PERSON | ORG | LOC | DATE | MISC
    start_char    = Column(Integer, nullable=True)
    end_char      = Column(Integer, nullable=True)

    nlp_result = relationship("NLPResult", back_populates="entities")


class SearchIndex(Base):
    """Mirrors the ChromaDB indexing state of a document for SQL-side bookkeeping."""
    __tablename__ = "search_index"

    id              = Column(Integer, primary_key=True, index=True)
    document_id     = Column(Integer, ForeignKey("documents.id"), nullable=False, unique=True)
    chroma_doc_id    = Column(String, nullable=True)    # id in "documents" collection
    chroma_rag_chunks = Column(Integer, default=0)      # number of chunks in "rag_chunks_e5"
    indexed          = Column(Boolean, default=False)
    indexed_at       = Column(DateTime, nullable=True)

    document = relationship("Document", back_populates="search_index")


class Report(Base):
    """A generated report (progress report, evaluation report, etc.) tied to a document or run."""
    __tablename__ = "reports"

    id          = Column(Integer, primary_key=True, index=True)
    title       = Column(String, nullable=False)
    report_type = Column(String, default="generic")  # etat_avancement | evaluation | demo
    file_path   = Column(String, nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="reports")