/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

export interface DocumentEntities {
  persons: string[];
  organizations: string[];
  locations: string[];
  dates: string[];
}

export interface DocumentData {
  id: string;
  name: string;
  category: string;
  documentType: string;
  confidence: number; // between 0 and 1 (or 0 and 100 as percentage)
  date: string;
  size: string;
  status: 'Traité' | 'En cours' | 'Erreur' | 'En révision';
  extractedText: string;
  summary: string;
  entities: DocumentEntities;
  mimeType?: string;
}

export interface AnalyzeRequest {
  fileName: string;
  fileSize: string;
  mimeType: string; // e.g. "application/pdf", "image/png", "text/plain"
  base64Data?: string; // empty if textOnly
  textContext?: string; // fallback or manually inputted text
}
// Ajoute ça à la fin de src/types.ts
export interface MLClassification {
  doc_id:        number;
  filename:      string;
  keyword_type:  string;
  ml_type:       string;
  ml_confidence: "high" | "medium" | "low";
  ml_score:      number;
  model:         string;
  top3:          [string, number][];
  agreement:     boolean;
}

export interface SearchResult {
  doc_id:   number;
  filename: string;
  doc_type: string;
  score:    number;
  snippet:  string;
}

export interface DuplicateResult {
  doc_id:           number;
  filename:         string;
  doc_type:         string;
  similarity_score: number;
}

export interface SummaryResult {
  doc_id:            number;
  filename:          string;
  doc_type:          string;
  summary:           string;
  sentences_used:    number;
  total_sentences:   number;
  compression_rate:  string;
  method:            string;
  keywords:          string[];
  max_chars_applied: number | null;
}

export interface ChatSource {
  filename: string;
  doc_type: string;
  score:    number;
}

export interface ChatResponse {
  answer:  string;
  sources: ChatSource[];
}

export interface ChatMessage {
  role:     "user" | "assistant";
  content:  string;
  sources?: ChatSource[];
}

export interface FolderGroup {
  folder_name: string;
  categorie:   string;
  doc_type:    string;
  documents:   { id: number; filename: string }[];
  count:       number;
}

export interface OrganizationPlan {
  groups:             FolderGroup[];
  total_documents:    number;
  total_groups:       number;
  dominant_categorie: string;
  dominant_percent:   number;
}

export interface ApplyOrganizationResult {
  success:            boolean;
  folders_created:    number;
  documents_assigned: number;
}

export interface TaxonomyType {
  doc_type:  string;
  categorie: string;
}

export type UserRole = "admin" | "professor";

export interface AuthUser {
  email: string;
  role:  UserRole;
  token: string;
}

export interface Notification {
  id:        string;
  type:      "success" | "error" | "info";
  title:     string;
  message:   string;
  doc_id?:   number;
  filename?: string;
  doc_type?: string;
  timestamp: Date;
  read:      boolean;
}