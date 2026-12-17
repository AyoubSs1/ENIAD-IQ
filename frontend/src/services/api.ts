/**
 * API service — wraps all calls to the FastAPI backend at http://localhost:8000.
 * Vite proxy rewrites /api/* → http://localhost:8000/* during development.
 */

import { DocumentData, DocumentEntities, MLClassification, SearchResult, DuplicateResult, SummaryResult, ChatResponse, OrganizationPlan, FolderGroup, ApplyOrganizationResult, TaxonomyType, AuthUser, UserRole } from "../types.js";

const BASE = "/api";

// ── Auth ──────────────────────────────────────────────────────────────────────

function getToken(): string {
  const raw = localStorage.getItem("auth_user") || sessionStorage.getItem("auth_user");
  if (!raw) return "";
  try {
    return (JSON.parse(raw) as AuthUser).token || "";
  } catch {
    return "";
  }
}

export function getCurrentUser(): AuthUser | null {
  const raw = localStorage.getItem("auth_user") || sessionStorage.getItem("auth_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function login(email: string, password: string, role: UserRole): Promise<AuthUser> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, role }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Login failed: ${res.status}`);
  }
  return res.json();
}

export function logout(): void {
  localStorage.removeItem("auth_user");
  sessionStorage.removeItem("auth_user");
  window.location.href = "/";
}

// ── confidence string → 0-1 number ───────────────────────────────────────────
const CONF_MAP: Record<string, number> = { high: 0.92, medium: 0.65, low: 0.35 };

function formatSize(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${(bytes / 1024).toFixed(0)} KB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

// ── Map a raw backend DocumentOut → frontend DocumentData ─────────────────────
export function adaptDocument(d: any): DocumentData {
  const a = d.analysis;
  const statusMap: Record<string, DocumentData["status"]> = {
    done: "Traité",
    pending: "En cours",
    error: "Erreur",
  };
  return {
    id: String(d.id),
    name: d.filename,
    category: a?.categorie || "Autre",
    documentType: a?.doc_type || "autre",
    confidence: CONF_MAP[a?.confidence] ?? 0.5,
    date: formatDate(d.uploaded_at),
    size: formatSize(d.file_size || 0),
    status: statusMap[d.status] || "En cours",
    extractedText: a?.extracted_text || "",
    summary: a
      ? `Type: ${a.doc_type || "inconnu"} — Langue: ${a.language || "fr"} — ${a.char_count || 0} caractères`
      : "En attente de traitement…",
    entities: { persons: [], organizations: [], locations: [], dates: [] },
    mimeType: `application/${d.file_format || "pdf"}`,
  };
}

// ── Map NER response → DocumentEntities ──────────────────────────────────────
export function adaptNER(nerData: any): DocumentEntities {
  const persons: string[] = [];
  const organizations: string[] = [];
  const locations: string[] = [];
  const dates: string[] = [];

  for (const e of nerData.entities ?? []) {
    if (e.label === "PERSON") persons.push(e.text);
    else if (e.label === "ORG") organizations.push(e.text);
    else if (e.label === "LOC") locations.push(e.text);
    else if (e.label === "DATE") dates.push(e.text);
  }
  return { persons, organizations, locations, dates };
}

// ── API calls ─────────────────────────────────────────────────────────────────

export async function fetchDocuments(): Promise<DocumentData[]> {
  const res = await fetch(`${BASE}/documents/`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`GET /documents/ → ${res.status}`);
  const data: any[] = await res.json();
  return data.map(adaptDocument);
}

export async function fetchDocument(id: string | number): Promise<DocumentData> {
  const res = await fetch(`${BASE}/documents/${id}`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`GET /documents/${id} → ${res.status}`);
  return adaptDocument(await res.json());
}

/** Re-run classify() (all 17 doc types) on the already-extracted text — no OCR re-run. */
export async function reclassifyDocument(id: string | number): Promise<DocumentData> {
  const res = await fetch(`${BASE}/documents/${id}/reclassify`, { method: "POST", headers: authHeaders() });
  if (!res.ok) throw new Error(`POST /documents/${id}/reclassify → ${res.status}`);
  return adaptDocument(await res.json());
}

export async function deleteDocument(id: string | number): Promise<void> {
  const res = await fetch(`${BASE}/documents/${id}`, { method: "DELETE", headers: authHeaders() });
  if (!res.ok && res.status !== 204) throw new Error(`DELETE /documents/${id} → ${res.status}`);
}

export async function fetchStats(): Promise<any> {
  const res = await fetch(`${BASE}/documents/stats`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`GET /documents/stats → ${res.status}`);
  return res.json();
}

/** Upload a File and return the new document_id (status will be "pending"). */
export async function uploadDocument(file: File): Promise<number> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/documents/upload`, {
    method: "POST",
    headers: authHeaders(),
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Upload failed: ${res.status}`);
  }
  const data = await res.json();
  return data.document_id as number;
}

/**
 * Poll GET /documents/{id} every 2 s until status is "done" or "error".
 * Resolves with the fully adapted DocumentData.
 */
export function pollUntilDone(
  id: number,
  onTick?: (status: string) => void
): Promise<DocumentData> {
  return new Promise((resolve, reject) => {
    const interval = setInterval(async () => {
      try {
        const doc = await fetchDocument(id);
        onTick?.(doc.status);
        if (doc.status === "Traité" || doc.status === "Erreur") {
          clearInterval(interval);
          if (doc.status === "Erreur") reject(new Error("Le traitement OCR a échoué."));
          else resolve(doc);
        }
      } catch (e) {
        clearInterval(interval);
        reject(e);
      }
    }, 2000);
  });
}

/** Fetch NER entities for a processed document. */
export async function fetchNER(id: string | number): Promise<DocumentEntities> {
  const res = await fetch(`${BASE}/documents/${id}/ner`, { headers: authHeaders() });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `NER failed: ${res.status}`);
  }
  return adaptNER(await res.json());
}
export async function fetchMLClassification(id: number): Promise<MLClassification> {
  const res = await fetch(`/api/documents/${id}/classify-ml`, { headers: authHeaders() });
  if (res.status === 202) throw new Error("Document en cours de traitement");
  if (res.status === 503) throw new Error("Modèles ML non entraînés");
  if (!res.ok) throw new Error(`Erreur ${res.status}`);
  return res.json();
}

// ── ChromaDB vector search ────────────────────────────────────────────────────

export async function searchDocuments(
  query: string,
  limit = 5,
): Promise<SearchResult[]> {
  const res = await fetch(`${BASE}/documents/search?q=${encodeURIComponent(query)}&limit=${limit}`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`Search failed: ${res.status}`);
  return res.json();
}

export async function findDuplicates(
  docId: number,
  threshold = 0.90,
): Promise<DuplicateResult[]> {
  const res = await fetch(`${BASE}/documents/${docId}/duplicates?threshold=${threshold}`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`Duplicates failed: ${res.status}`);
  return res.json();
}

export async function findSimilar(
  docId: number,
  limit = 5,
): Promise<DuplicateResult[]> {
  const res = await fetch(`${BASE}/documents/${docId}/similar?limit=${limit}`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`Similar failed: ${res.status}`);
  return res.json();
}

export async function fetchSummary(
  docId: number,
  sentences = 3,
  maxChars?: number,
): Promise<SummaryResult> {
  let url = `${BASE}/documents/${docId}/summarize?sentences=${sentences}`;
  if (maxChars) url += `&max_chars=${maxChars}`;
  const res = await fetch(url, { headers: authHeaders() });
  if (res.status === 202) throw new Error("Document en cours de traitement");
  if (res.status === 404) throw new Error("Texte non disponible");
  if (!res.ok) throw new Error(`Résumé échoué: ${res.status}`);
  return res.json();
}

// ── Auto-organize (folders) ───────────────────────────────────────────────────

export async function getOrganizationPlan(): Promise<OrganizationPlan> {
  const res = await fetch(`${BASE}/documents/auto-organize`, { method: "POST", headers: authHeaders() });
  if (!res.ok) throw new Error(`POST /documents/auto-organize → ${res.status}`);
  return res.json();
}

export async function applyOrganization(): Promise<ApplyOrganizationResult> {
  const res = await fetch(`${BASE}/documents/auto-organize/apply`, { method: "POST", headers: authHeaders() });
  if (!res.ok) throw new Error(`POST /documents/auto-organize/apply → ${res.status}`);
  return res.json();
}

export async function getFolders(): Promise<FolderGroup[]> {
  const res = await fetch(`${BASE}/documents/folders`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`GET /documents/folders → ${res.status}`);
  return res.json();
}

/** The 17 document types recognized by the classifier, with their categorie. */
export async function getTaxonomy(): Promise<TaxonomyType[]> {
  const res = await fetch(`${BASE}/documents/taxonomy`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`GET /documents/taxonomy → ${res.status}`);
  return res.json();
}

// ── RAG Chatbot ────────────────────────────────────────────────────────────

export async function askChatbot(
  question: string,
  nResults = 5,
): Promise<ChatResponse> {
  const res = await fetch(`${BASE}/chatbot/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ question, n_results: nResults }),
  });
  if (res.status === 503) throw new Error("Clé GROQ_API_KEY manquante côté serveur.");
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Chatbot a échoué: ${res.status}`);
  }
  return res.json();
}