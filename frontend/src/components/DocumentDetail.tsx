/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useMemo, useEffect } from "react";
import { motion } from "motion/react";
import {
  ArrowLeft,
  CheckCircle,
  Clock,
  Download,
  Building2,
  User,
  MapPin,
  Calendar as CalendarIcon,
  Sparkles,
  RefreshCw,
  Search,
  Check,
  FileCode,
  FileText
} from "lucide-react";
import { DocumentData, DocumentEntities, DuplicateResult, SummaryResult, MLClassification } from "../types.js";
import { fetchNER, findDuplicates, findSimilar, fetchSummary, fetchMLClassification } from "../services/api.js";

interface DocumentDetailProps {
  doc: DocumentData;
  onBack: () => void;
  onReAnalyze: (id: string) => void;
}

type TabType = "text" | "ner" | "json" | "similar" | "summary" | "ml";

export default function DocumentDetail({ doc, onBack, onReAnalyze }: DocumentDetailProps) {
  const [activeTab, setActiveTab] = useState<TabType>("ner");
  const [isValidated, setIsValidated] = useState(false);
  const [isReAnalyzingLocal, setIsReAnalyzingLocal] = useState(false);
  const [nerEntities, setNerEntities] = useState<DocumentEntities>(doc.entities);
  const [nerLoading, setNerLoading] = useState(false);
  const [nerError, setNerError] = useState<string | null>(null);

  // Similar / duplicate docs state
  const [similarDocs, setSimilarDocs] = useState<DuplicateResult[]>([]);
  const [duplicateDocs, setDuplicateDocs] = useState<DuplicateResult[]>([]);
  const [similarLoading, setSimilarLoading] = useState(false);
  const [similarError, setSimilarError] = useState<string | null>(null);
  const [similarFetched, setSimilarFetched] = useState(false);

  // Summary state
  const [summaryData, setSummaryData] = useState<SummaryResult | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [maxChars, setMaxChars] = useState(500);

  // ML classification state
  const [mlData, setMlData] = useState<MLClassification | null>(null);
  const [mlLoading, setMlLoading] = useState(false);
  const [mlError, setMlError] = useState<string | null>(null);
  const [mlFetched, setMlFetched] = useState(false);

  // Fetch NER from API when the document is done and entities aren't loaded yet
  useEffect(() => {
    setNerEntities(doc.entities);
    if (doc.status !== "Traité") return;
    const total =
      (doc.entities.persons?.length || 0) +
      (doc.entities.organizations?.length || 0) +
      (doc.entities.locations?.length || 0) +
      (doc.entities.dates?.length || 0);
    if (total > 0) return;

    setNerLoading(true);
    setNerError(null);
    fetchNER(doc.id)
      .then(setNerEntities)
      .catch((e) => setNerError(e.message))
      .finally(() => setNerLoading(false));
  }, [doc.id, doc.status]);

  // Fetch similar + duplicate docs when the "similar" tab is opened (once per doc)
  useEffect(() => {
    if (activeTab !== "similar" || similarFetched || doc.status !== "Traité") return;
    setSimilarLoading(true);
    setSimilarError(null);
    const docId = parseInt(doc.id);
    Promise.all([
      findDuplicates(docId, 0.90),
      findSimilar(docId, 5),
    ])
      .then(([dupes, sims]) => {
        setDuplicateDocs(dupes);
        setSimilarDocs(sims);
        setSimilarFetched(true);
      })
      .catch((e) => setSimilarError(e.message))
      .finally(() => setSimilarLoading(false));
  }, [activeTab, doc.id, doc.status, similarFetched]);

  // Fetch summary when the "summary" tab is opened, or slider/max-chars change
  useEffect(() => {
    if (activeTab !== "summary" || doc.status !== "Traité") return;
    setSummaryLoading(true);
    setSummaryError(null);
    console.log("[DEBUG] calling fetchSummary with max_chars=", maxChars);
    fetchSummary(parseInt(doc.id), 3, maxChars)
      .then(setSummaryData)
      .catch((e) => setSummaryError(e.message))
      .finally(() => setSummaryLoading(false));
  }, [activeTab, doc.id, doc.status, maxChars]);

  // Fetch ML classification when the "ml" tab is opened (once per doc)
  useEffect(() => {
    if (activeTab !== "ml" || mlFetched || doc.status !== "Traité") return;
    setMlLoading(true);
    setMlError(null);
    fetchMLClassification(parseInt(doc.id))
      .then((data) => {
        setMlData(data);
        setMlFetched(true);
      })
      .catch((e) => setMlError(e.message))
      .finally(() => setMlLoading(false));
  }, [activeTab, doc.id, doc.status, mlFetched]);

  // Compute stats from live nerEntities
  const personCount = nerEntities.persons?.length || 0;
  const orgCount = nerEntities.organizations?.length || 0;
  const locCount = nerEntities.locations?.length || 0;
  const dateCount = nerEntities.dates?.length || 0;

  // Safe NER Highlight Renderer
  // Dynamically parses raw text, matches entities, and wraps them in stylized tags.
  const highlightedContent = useMemo(() => {
    const text = doc.extractedText;
    if (!text) return <p className="text-slate-400 italic">Aucun texte à afficher.</p>;

    // Collate all entities
    const list: { text: string; type: "person" | "org" | "loc" | "date" }[] = [];
    nerEntities.persons?.forEach(p => p && list.push({ text: p, type: "person" }));
    nerEntities.organizations?.forEach(o => o && list.push({ text: o, type: "org" }));
    nerEntities.locations?.forEach(l => l && list.push({ text: l, type: "loc" }));
    nerEntities.dates?.forEach(d => d && list.push({ text: d, type: "date" }));

    // Filter duplicates and empty strings, sort by text length descending (important to match longer sub-strings first)
    const sortedEntityPatterns = list
      .filter((item, idx, self) => self.findIndex(t => t.text === item.text) === idx)
      .filter(item => item.text && item.text.trim().length > 1)
      .sort((a, b) => b.text.length - a.text.length);

    if (sortedEntityPatterns.length === 0) {
      return <p className="leading-relaxed whitespace-pre-wrap">{text}</p>;
    }

    // Build regex patterns
    // Escape regex characters
    const escapedTerms = sortedEntityPatterns.map(item => 
      item.text.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')
    );
    const regexPattern = new RegExp(`(${escapedTerms.join("|")})`, "gi");

    const parts = text.split(regexPattern);

    return (
      <p className="leading-relaxed whitespace-pre-wrap text-[#1e293b]" id="detail-ner-paragraph" key={nerEntities.persons?.join()}>
        {parts.map((part, index) => {
          // Identify if part matches an entity pattern
          const matchedPattern = sortedEntityPatterns.find(
            pat => pat.text.toLowerCase() === part.toLowerCase()
          );

          if (matchedPattern) {
            let className = "";
            let icon: React.ReactNode = null;
            let typeLabel = "";

            switch (matchedPattern.type) {
              case "person":
                className = "bg-purple-100 text-purple-800 border-b-2 border-purple-600 px-1 py-0.5 rounded-t mx-0.5 font-bold";
                icon = <User size={12} className="inline mr-1" />;
                typeLabel = "PERSONNE";
                break;
              case "org":
                className = "bg-[#dae2fd] text-[#3323cc] border-b-2 border-[#1e293b] px-1 py-0.5 rounded-t mx-0.5 font-bold";
                icon = <Building2 size={12} className="inline mr-1" />;
                typeLabel = "ORGANISATION";
                break;
              case "loc":
                className = "bg-amber-100 text-[#653e00] border-b-2 border-amber-600 px-1 py-0.5 rounded-t mx-0.5 font-bold";
                icon = <MapPin size={12} className="inline mr-1" />;
                typeLabel = "LIEU";
                break;
              case "date":
                className = "bg-emerald-100 text-emerald-800 border-b-2 border-emerald-600 px-1 py-0.5 rounded-t mx-0.5 font-bold";
                icon = <CalendarIcon size={12} className="inline mr-1" />;
                typeLabel = "DATE";
                break;
            }

            return (
              <span 
                key={index} 
                className={`${className} inline-flex items-center relative group cursor-pointer`}
                title={`${typeLabel} : ${matchedPattern.text}`}
              >
                {icon}
                {part}
              </span>
            );
          }

          // Plain text
          return <React.Fragment key={index}>{part}</React.Fragment>;
        })}
      </p>
    );
  }, [doc]);

  // Clean JSON string version of the data for developer inspect tab
  const jsonCodeString = useMemo(() => {
    return JSON.stringify({
      document_id: doc.id,
      name: doc.name,
      category: doc.category,
      type: doc.documentType,
      confidence: doc.confidence,
      summary: doc.summary,
      entities: doc.entities
    }, null, 2);
  }, [doc]);

  const confidenceColor = (score: number) =>
    score >= 0.70 ? "#10b981" : score >= 0.45 ? "#f59e0b" : "#ba1a1a";

  const confidenceLabel = (score: number) =>
    score >= 0.70 ? "Haute" : score >= 0.45 ? "Moyenne" : "Faible";

  const handleValidateEntities = () => {
    setIsValidated(true);
    setTimeout(() => {
      setIsValidated(false);
    }, 2500);
  };

  const handleLocalReAnalyze = async () => {
    setIsReAnalyzingLocal(true);
    await onReAnalyze(doc.id);
    setIsReAnalyzingLocal(false);
  };

  return (
    <div className="p-4 md:p-8 space-y-6 max-w-7xl mx-auto custom-scrollbar" id="document-detail-container">
      {/* Back Breadcrumb navigation */}
      <div className="flex items-center gap-4" id="detail-nav-breadcrumb">
        <button 
          onClick={onBack}
          className="flex items-center justify-center p-2.5 rounded-xl bg-white border border-[#eaedff] hover:bg-slate-50 transition-colors text-[#131b2e] shadow-sm"
        >
          <ArrowLeft size={16} />
        </button>
        <span className="text-[#464555] text-xs font-semibold flex items-center gap-1.5 cursor-pointer" onClick={onBack}>
          Documents
          <span className="text-slate-300">/</span>
          <span className="text-[#131b2e] font-bold">{doc.name}</span>
        </span>
      </div>

      {/* Main detail columns */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6" id="detail-columns-grid">
        {/* Left Column: Metadata card & entity overview stats */}
        <div className="col-span-12 lg:col-span-5 flex flex-col gap-6" id="detail-left-column">
          
          {/* Metadata Card */}
          <div className="bg-white border border-[#eaedff] rounded-2xl p-6 relative overflow-hidden shadow-sm">
            <div className="absolute top-0 left-0 w-1.5 h-full bg-[#3525cd]" />
            <div className="flex flex-col gap-5">
              <div className="flex justify-between items-start">
                <h2 className="text-xl font-bold text-[#1e293b] font-sans truncate pr-2" title={doc.name}>
                  {doc.name}
                </h2>
                <CheckCircle className="text-[#006c49] shrink-0" size={20} />
              </div>

              {/* Badges row */}
              <div className="flex flex-wrap gap-2">
                <span className="bg-[#4f46e5]/10 text-[#4f46e5] px-2.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider">
                  {doc.mimeType?.split('/')[1] || "PDF"}
                </span>
                <span className="bg-[#006c49]/10 text-[#006c49] px-2.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider">
                  {doc.category || "Administratif"}
                </span>
                <span className="bg-[#f59e0b]/10 text-[#684000] px-2.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider">
                  {Math.round(doc.confidence * 100)}% Confiance
                </span>
              </div>

              {/* Summary Block */}
              <div className="bg-[#faf8ff] p-3.5 border border-[#eaedff] rounded-xl">
                <h4 className="text-xs font-bold text-[#464555] uppercase tracking-wider mb-1 flex items-center gap-1">
                  <Sparkles size={12} className="text-[#3525cd]" />
                  Résumé IA
                </h4>
                <p className="text-xs text-[#1e293b] leading-relaxed italic">{doc.summary || "Aucun résumé proposé par le classificateur."}</p>
              </div>

              {/* Descriptive fields */}
              <ul className="space-y-3 pt-2">
                <li className="flex justify-between items-center py-1.5 border-b border-slate-100">
                  <span className="text-sm text-[#464555]">Date d'analyse:</span>
                  <span className="text-sm font-semibold text-[#1e293b]">{doc.date}</span>
                </li>
                <li className="flex justify-between items-center py-1.5 border-b border-slate-100">
                  <span className="text-sm text-[#464555]">Statut du traitement:</span>
                  <span className="flex items-center gap-1.5 text-sm font-semibold text-[#006c49]">
                    <span className="w-2.5 h-2.5 rounded-full bg-[#006c49] animate-pulse" />
                    {doc.status}
                  </span>
                </li>
                <li className="flex justify-between items-center py-1.5">
                  <span className="text-sm text-[#464555]">Taille du fichier:</span>
                  <span className="text-sm font-semibold text-[#1e293b]">{doc.size}</span>
                </li>
              </ul>
            </div>
          </div>

          {/* Entity Counts breakdown overview */}
          <div className="bg-white border border-[#eaedff] rounded-2xl p-6 shadow-sm flex flex-col gap-4">
            <h3 className="text-xs font-bold text-[#464555] uppercase tracking-widest">
              Entités détectées par Type
            </h3>
            <div className="grid grid-cols-1 gap-2.5">
              {[
                { label: "Personnes", icon: <User size={16} />, count: personCount, colorClass: "bg-purple-50 text-purple-800 border-purple-100" },
                { label: "Organisations", icon: <Building2 size={16} />, count: orgCount, colorClass: "bg-blue-50 text-blue-800 border-blue-100" },
                { label: "Lieux", icon: <MapPin size={16} />, count: locCount, colorClass: "bg-amber-50 text-amber-800 border-amber-100" },
                { label: "Dates", icon: <CalendarIcon size={16} />, count: dateCount, colorClass: "bg-emerald-50 text-emerald-800 border-emerald-100" },
              ].map((entity) => (
                <div 
                  key={entity.label} 
                  className={`flex items-center justify-between p-3.5 rounded-xl border transition-all ${entity.colorClass}`}
                >
                  <div className="flex items-center gap-3">
                    <span className="p-1.5 bg-white rounded-lg shrink-0 border border-inherit">
                      {entity.icon}
                    </span>
                    <span className="text-sm font-bold">{entity.label}</span>
                  </div>
                  <span className="px-3 py-1 bg-white rounded-full font-extrabold text-[#111827] text-xs border border-inherit">
                    {entity.count}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Work Tab panels */}
        <div className="col-span-12 lg:col-span-7 bg-white border border-[#eaedff] rounded-2xl shadow-sm flex flex-col min-h-[600px]" id="detail-right-column">
          {/* Navigation Tab Header */}
          <div className="flex items-center border-b border-[#eaedff] px-6 overflow-x-auto gap-2" id="detail-tab-header">
            {([
              { id: "text", label: "Texte extrait (OCR)" },
              { id: "ner", label: "Visualiseur NER (Analyse)" },
              { id: "json", label: "Format JSON Brut (IA)" },
              { id: "similar", label: "Documents similaires" },
              { id: "summary", label: "Résumé" },
              { id: "ml", label: "ML" },
            ] as { id: TabType; label: string }[]).map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-4 text-xs font-bold transition-colors relative whitespace-nowrap ${
                  activeTab === tab.id ? "text-[#3525cd]" : "text-slate-400 hover:text-[#131b2e]"
                }`}
              >
                {tab.label}
                {activeTab === tab.id && (
                  <motion.span
                    layoutId="tab-underline"
                    className="absolute bottom-0 left-0 w-full h-0.5 bg-[#3525cd]"
                    transition={{ type: "spring", stiffness: 500, damping: 35 }}
                  />
                )}
              </button>
            ))}
          </div>

          {/* Active Tab content container */}
          <div className="p-6 flex-1 overflow-y-auto max-h-[500px] custom-scrollbar" id="detail-tab-viewport">
            
            {activeTab === "text" && (
              <div className="bg-slate-50 p-6 rounded-xl border border-[#eaedff] leading-relaxed text-sm font-mono whitespace-pre-wrap text-[#1e293b]" id="plain-text-viewport">
                {doc.extractedText || "Aucun texte n'a été extrait de ce document."}
              </div>
            )}

            {activeTab === "ner" && (
              <div className="space-y-6">
                {nerLoading && (
                  <div className="space-y-3 py-2">
                    <div className="h-20 rounded-xl skeleton-shimmer" />
                    <div className="flex flex-wrap gap-2">
                      {[80, 64, 96, 72, 56].map((w, i) => (
                        <div key={i} className="h-6 rounded-full skeleton-shimmer" style={{ width: w }} />
                      ))}
                    </div>
                  </div>
                )}
                {nerError && (
                  <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl p-3">
                    {nerError}
                  </div>
                )}
                {/* Visualizer Block */}
                <div className="bg-slate-50 p-6 rounded-xl border border-[#eaedff] shadow-inner text-sm leading-loose">
                  {highlightedContent}
                </div>

                {/* Legend list of parsed entities */}
                <div className="space-y-4">
                  {personCount > 0 && (
                    <div>
                      <h4 className="text-xs font-bold text-purple-700 tracking-wider uppercase mb-2 flex items-center gap-1">
                        <User size={14} />
                        Personnes Extrayées
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {nerEntities.persons.map((person, idx) => (
                          <motion.span
                            key={idx}
                            initial={{ scale: 0, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 0.25, delay: idx * 0.02 }}
                            className="px-3 py-1.5 bg-purple-50 hover:bg-purple-100 border border-purple-200 rounded-full text-xs font-bold text-purple-800 inline-flex items-center gap-1.5 transition-colors cursor-default"
                          >
                            {person}
                          </motion.span>
                        ))}
                      </div>
                    </div>
                  )}

                  {orgCount > 0 && (
                    <div>
                      <h4 className="text-xs font-bold text-blue-700 tracking-wider uppercase mb-2 flex items-center gap-1">
                        <Building2 size={14} />
                        Organisations Extrayées
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {nerEntities.organizations.map((org, idx) => (
                          <motion.span
                            key={idx}
                            initial={{ scale: 0, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 0.25, delay: idx * 0.02 }}
                            className="px-3 py-1.5 bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded-full text-xs font-bold text-blue-800 inline-flex items-center gap-1.5 transition-colors cursor-default"
                          >
                            {org}
                          </motion.span>
                        ))}
                      </div>
                    </div>
                  )}

                  {locCount > 0 && (
                    <div>
                      <h4 className="text-xs font-bold text-amber-700 tracking-wider uppercase mb-2 flex items-center gap-1">
                        <MapPin size={14} />
                        Lieux & Zones
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {nerEntities.locations.map((loc, idx) => (
                          <motion.span
                            key={idx}
                            initial={{ scale: 0, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 0.25, delay: idx * 0.02 }}
                            className="px-3 py-1.5 bg-amber-50 hover:bg-amber-100 border border-amber-200 rounded-full text-xs font-bold text-amber-800 inline-flex items-center gap-1.5 transition-colors cursor-default"
                          >
                            {loc}
                          </motion.span>
                        ))}
                      </div>
                    </div>
                  )}

                  {dateCount > 0 && (
                    <div>
                      <h4 className="text-xs font-bold text-emerald-700 tracking-wider uppercase mb-2 flex items-center gap-1">
                        <CalendarIcon size={14} />
                        Chronologies / Dates
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {nerEntities.dates.map((date, idx) => (
                          <motion.span
                            key={idx}
                            initial={{ scale: 0, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 0.25, delay: idx * 0.02 }}
                            className="px-3 py-1.5 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 rounded-full text-xs font-bold text-emerald-800 inline-flex items-center gap-1.5 transition-colors cursor-default"
                          >
                            {date}
                          </motion.span>
                        ))}
                      </div>
                    </div>
                  )}

                  {!nerLoading && !nerError && personCount + orgCount + locCount + dateCount === 0 && (
                    <p className="text-xs text-slate-400 italic">Aucune entité détectée.</p>
                  )}
                </div>
              </div>
            )}

            {activeTab === "json" && (
              <div className="relative">
                <pre className="bg-[#1e293b] text-teal-400 p-6 rounded-xl border border-slate-800 overflow-x-auto text-[13px] font-mono leading-relaxed max-w-full">
                  {jsonCodeString}
                </pre>
              </div>
            )}

            {activeTab === "similar" && (
              <div className="space-y-5">
                {/* Loading */}
                {similarLoading && (
                  <div className="flex items-center gap-2 text-sm text-slate-400 py-4">
                    <span className="h-4 w-4 border-2 border-[#3525cd] border-t-transparent rounded-full animate-spin" />
                    Recherche de documents similaires…
                  </div>
                )}

                {/* Error */}
                {similarError && (
                  <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl p-3">
                    {similarError}
                  </div>
                )}

                {/* Duplicates section */}
                {!similarLoading && (
                  <>
                    <div>
                      <h4 className="text-xs font-bold text-[#464555] uppercase tracking-widest mb-3">
                        Doublons détectés (similarité ≥ 90%)
                      </h4>
                      {duplicateDocs.length === 0 ? (
                        <p className="text-sm text-slate-400 italic bg-slate-50 rounded-xl p-4">
                          Aucun doublon détecté.
                        </p>
                      ) : (
                        <div className="space-y-2">
                          {duplicateDocs.map((d) => {
                            const pct = Math.round(d.similarity_score * 100);
                            const badge = pct >= 95
                              ? "bg-emerald-100 text-emerald-700"
                              : pct >= 85
                              ? "bg-amber-100 text-amber-700"
                              : "bg-red-100 text-red-700";
                            return (
                              <div key={d.doc_id} className="flex items-center justify-between p-3 bg-slate-50 border border-[#eaedff] rounded-xl">
                                <div className="flex items-center gap-2.5 overflow-hidden">
                                  <FileText size={15} className="text-[#3525cd] shrink-0" />
                                  <div className="overflow-hidden">
                                    <p className="text-sm font-semibold text-[#1e293b] truncate">{d.filename}</p>
                                    <span className="text-[10px] text-slate-400 uppercase">{d.doc_type}</span>
                                  </div>
                                </div>
                                <span className={`px-2.5 py-1 rounded-full text-xs font-bold shrink-0 ml-3 ${badge}`}>
                                  {pct}%
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>

                    <div>
                      <h4 className="text-xs font-bold text-[#464555] uppercase tracking-widest mb-3">
                        Documents similaires (top 5)
                      </h4>
                      {similarDocs.length === 0 ? (
                        <p className="text-sm text-slate-400 italic bg-slate-50 rounded-xl p-4">
                          Aucun document similaire détecté.
                        </p>
                      ) : (
                        <div className="space-y-2">
                          {similarDocs.map((d) => {
                            const pct = Math.round(d.similarity_score * 100);
                            const badge = pct >= 95
                              ? "bg-emerald-100 text-emerald-700"
                              : pct >= 85
                              ? "bg-amber-100 text-amber-700"
                              : "bg-red-100 text-red-700";
                            return (
                              <div key={d.doc_id} className="flex items-center justify-between p-3 bg-slate-50 border border-[#eaedff] rounded-xl">
                                <div className="flex items-center gap-2.5 overflow-hidden">
                                  <FileText size={15} className="text-[#3525cd] shrink-0" />
                                  <div className="overflow-hidden">
                                    <p className="text-sm font-semibold text-[#1e293b] truncate">{d.filename}</p>
                                    <span className="text-[10px] text-slate-400 uppercase">{d.doc_type}</span>
                                  </div>
                                </div>
                                <span className={`px-2.5 py-1 rounded-full text-xs font-bold shrink-0 ml-3 ${badge}`}>
                                  {pct}%
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </>
                )}
              </div>
            )}
            {activeTab === "summary" && (
              <div className="space-y-5">
                {/* Max chars slider */}
                <div className="flex items-center gap-4">
                  <span style={{ fontFamily: "Inter", fontSize: "14px", fontWeight: 500, color: "#1a1c1e" }} className="whitespace-nowrap">
                    Limiter la longueur
                  </span>
                  <div className="relative flex-1">
                    <input
                      type="range"
                      min={100}
                      max={2000}
                      step={50}
                      value={maxChars}
                      onChange={(e) => setMaxChars(Number(e.target.value))}
                      className="w-full h-1.5 rounded-full appearance-none cursor-pointer"
                      style={{
                        background: `linear-gradient(to right, #4f46e5 ${(maxChars - 100) / 1900 * 100}%, #eaedff ${(maxChars - 100) / 1900 * 100}%)`,
                        accentColor: "#4f46e5",
                      }}
                    />
                  </div>
                  <span
                    className="whitespace-nowrap"
                    style={{ background: "#eaedff", color: "#4f46e5", borderRadius: "9999px", padding: "4px 12px", fontSize: "13px" }}
                  >
                    {maxChars} caractères max
                  </span>
                </div>

                {/* Loading */}
                {summaryLoading && (
                  <div className="flex flex-col items-center justify-center gap-3 py-10">
                    <span
                      className="h-8 w-8 rounded-full border-2 border-[#eaedff] border-t-[#4f46e5] animate-spin"
                    />
                    <span className="text-sm text-[#464555]">Génération du résumé…</span>
                  </div>
                )}

                {/* Error */}
                {!summaryLoading && summaryError && (
                  <div className="bg-[#ffdad6] border border-[#ba1a1a] rounded-lg px-4 py-3">
                    <p className="text-sm text-[#ba1a1a]">{summaryError}</p>
                  </div>
                )}

                {/* Summary card */}
                {!summaryLoading && !summaryError && summaryData && (
                  <>
                    <div
                      className="rounded-lg px-5 py-4"
                      style={{
                        background: "#faf8ff",
                        border: "1px solid #eaedff",
                        borderLeft: "3px solid #4f46e5",
                      }}
                    >
                      {summaryData.summary ? (
                        <p style={{ fontSize: "15px", color: "#1a1c1e", lineHeight: "1.85", textAlign: "justify", fontFamily: "inherit", margin: 0 }}>
                          {summaryData.summary}
                        </p>
                      ) : (
                        <p className="text-sm italic text-[#464555]">
                          Texte trop court pour générer un résumé.
                        </p>
                      )}
                    </div>

                    {/* Stats pills */}
                    <div className="flex flex-wrap gap-2">
                      <span className="text-xs font-semibold px-3 py-1 rounded-full bg-[#eaedff] text-[#4f46e5]">
                        {summaryData.sentences_used} / {summaryData.total_sentences} phrases
                      </span>
                      <span className="text-xs font-semibold px-3 py-1 rounded-full bg-[#eaedff] text-[#4f46e5]">
                        {summaryData.doc_type}
                      </span>
                      <span
                        className="text-xs font-semibold px-3 py-1 rounded-full text-[#006c49]"
                        style={{ background: "rgba(108,248,187,0.2)" }}
                      >
                        {summaryData.compression_rate}
                      </span>
                      <span className="text-xs font-semibold px-3 py-1 rounded-full bg-[#f3f4f6] text-[#464555]">
                        {summaryData.method}
                      </span>
                      {summaryData.max_chars_applied != null && (
                        <span
                          className="text-xs font-semibold px-3 py-1 rounded-full"
                          style={{ background: "#fef3c7", color: "#684000" }}
                        >
                          ✂ {summaryData.max_chars_applied} car.
                        </span>
                      )}
                    </div>

                    {/* Keywords */}
                    <div>
                      <p className="text-[13px] font-medium text-[#464555] mb-2">Mots-clés</p>
                      {summaryData.keywords.length > 0 ? (
                        <div className="flex flex-wrap gap-1.5">
                          {summaryData.keywords.map((kw) => (
                            <span
                              key={kw}
                              className="inline-flex items-center text-[13px] px-3 py-1 rounded-full text-[#4f46e5]"
                              style={{
                                background: "#eaedff",
                                border: "1px solid #c7d2fe",
                              }}
                            >
                              {kw}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-sm text-[#464555]">—</span>
                      )}
                    </div>
                  </>
                )}
              </div>
            )}

            {activeTab === "ml" && (
              <div className="space-y-6">
                {/* Loading */}
                {mlLoading && (
                  <div className="flex flex-col items-center justify-center gap-3 py-10">
                    <span className="h-8 w-8 rounded-full border-2 border-[#eaedff] border-t-[#4f46e5] animate-spin" />
                    <span className="text-sm text-[#464555]">Analyse ML en cours...</span>
                  </div>
                )}

                {/* Error */}
                {!mlLoading && mlError && (
                  <div className="rounded-lg px-4 py-3" style={{ background: "#ffdad6", border: "1px solid #ba1a1a" }}>
                    <p className="text-sm whitespace-pre-line" style={{ color: "#ba1a1a" }}>
                      {mlError === "Modèles ML non entraînés"
                        ? "Modèles ML non disponibles.\nLancez : python ocr/classify_ml.py --train"
                        : mlError}
                    </p>
                  </div>
                )}

                {!mlLoading && !mlError && mlData && (
                  <>
                    {/* Comparison card */}
                    <div className="bg-white border border-[#eaedff] rounded-2xl p-5">
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <p className="text-[12px] mb-2" style={{ color: "#464555" }}>
                            Méthode rapide — &lt; 1ms
                          </p>
                          <h4 className="text-xs font-bold mb-2" style={{ color: "#1a1c1e" }}>
                            Classification Règles
                          </h4>
                          <span
                            className="inline-block px-3 py-1 rounded-full text-xs font-bold"
                            style={{ background: "#eaedff", color: "#4f46e5" }}
                          >
                            {mlData.keyword_type}
                          </span>
                        </div>
                        <div>
                          <p className="text-[12px] mb-2" style={{ color: "#464555" }}>
                            Modèle entraîné — 99.9%
                          </p>
                          <h4 className="text-xs font-bold mb-2" style={{ color: "#1a1c1e" }}>
                            Classification ML (SVM+RF)
                          </h4>
                          <span
                            className="inline-block px-3 py-1 rounded-full text-xs font-bold"
                            style={{ background: "#eaedff", color: "#4f46e5" }}
                          >
                            {mlData.ml_type}
                          </span>
                        </div>
                      </div>

                      <div
                        className="mt-4 rounded-lg px-4 py-2.5 text-sm font-semibold"
                        style={
                          mlData.agreement
                            ? { background: "rgba(108,248,187,0.2)", color: "#006c49" }
                            : { background: "rgba(255,221,184,0.4)", color: "#684000" }
                        }
                      >
                        {mlData.agreement ? "✓ Les deux modèles sont d'accord" : "⚠ Résultats différents"}
                      </div>
                    </div>

                    {/* Confidence section */}
                    <div className="bg-white border border-[#eaedff] rounded-2xl p-5">
                      <div className="flex items-center justify-between mb-2">
                        <p className="text-xs font-bold" style={{ color: "#1a1c1e" }}>Confiance ML</p>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold" style={{ color: confidenceColor(mlData.ml_score) }}>
                            {(mlData.ml_score * 100).toFixed(1)}%
                          </span>
                          <span
                            className="text-[11px] font-bold px-2.5 py-0.5 rounded-full"
                            style={{
                              background: "#eaedff",
                              color: confidenceColor(mlData.ml_score),
                            }}
                          >
                            {confidenceLabel(mlData.ml_score)}
                          </span>
                        </div>
                      </div>
                      <div className="w-full rounded-full" style={{ background: "#eaedff", height: "8px" }}>
                        <motion.div
                          className="rounded-full"
                          initial={{ width: 0 }}
                          animate={{ width: `${mlData.ml_score * 100}%` }}
                          transition={{ duration: 1, ease: "easeOut" }}
                          style={{
                            height: "8px",
                            background: confidenceColor(mlData.ml_score),
                          }}
                        />
                      </div>
                    </div>

                    {/* Top 3 predictions */}
                    <div className="bg-white border border-[#eaedff] rounded-2xl p-5">
                      <h4 className="text-sm font-bold mb-4" style={{ color: "#1a1c1e" }}>
                        Top 3 prédictions
                      </h4>
                      <div className="space-y-3">
                        {mlData.top3.map(([label, score], idx) => (
                          <div key={label} className="flex items-center gap-3">
                            <span className="text-sm font-bold w-4" style={{ color: "#4f46e5" }}>
                              {idx + 1}
                            </span>
                            <span className="text-sm flex-1 truncate" style={{ color: "#1a1c1e" }}>
                              {label}
                            </span>
                            <div className="w-24 rounded-full" style={{ background: "#eaedff", height: "6px" }}>
                              <motion.div
                                className="rounded-full"
                                initial={{ width: 0 }}
                                animate={{ width: `${score * 100}%` }}
                                transition={{ duration: 1, ease: "easeOut", delay: idx * 0.1 }}
                                style={{
                                  height: "6px",
                                  background: confidenceColor(score),
                                }}
                              />
                            </div>
                            <span className="text-xs w-12 text-right" style={{ color: "#44474f" }}>
                              {(score * 100).toFixed(1)}%
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Model info */}
                    <div className="flex">
                      <span
                        className="text-[11px] font-semibold px-3 py-1 rounded-full"
                        style={{ background: "#f3f4f6", color: "#464555", border: "1px solid #eaedff" }}
                      >
                        {mlData.model}
                      </span>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>

          {/* Action Footer bar */}
          <div className="p-6 bg-[#faf8ff] border-t border-[#eaedff] flex flex-wrap justify-between items-center rounded-b-2xl gap-4" id="detail-validate-footer">
            <span className="text-[11px] text-[#464555] italic">
              Dernière extraction exécutée pour {doc.name}
            </span>
            <div className="flex gap-2.5">
              <button 
                onClick={handleLocalReAnalyze}
                disabled={isReAnalyzingLocal}
                className="bg-white hover:bg-slate-50 border border-[#eaedff] px-5 py-2 rounded-xl text-xs font-bold text-[#131b2e] flex items-center gap-1.5 disabled:opacity-40 transition-all"
              >
                <RefreshCw size={14} className={isReAnalyzingLocal ? "animate-spin" : ""} />
                Re-analyser
              </button>
              <button 
                onClick={handleValidateEntities}
                className="bg-[#006c49] hover:bg-[#005236] text-white px-5 py-2 rounded-xl text-xs font-bold shadow-sm flex items-center gap-1.5 transition-all"
              >
                {isValidated ? (
                  <>
                    <Check size={14} />
                    <span>Rapport validé !</span>
                  </>
                ) : (
                  <>
                    <CheckCircle size={14} />
                    <span>Valider les entités</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
