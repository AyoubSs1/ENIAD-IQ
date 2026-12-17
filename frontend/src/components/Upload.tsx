/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  UploadCloud,
  FileText,
  Check,
  X,
  Loader2,
  Play,
  Sparkles,
  AlertCircle,
} from "lucide-react";
import { DocumentData } from "../types.js";
import { uploadDocument, pollUntilDone, fetchNER } from "../services/api.js";
import { useNotifications } from "../context/NotificationContext.js";

interface UploadProps {
  onAnalysisComplete: (newDoc: DocumentData) => void;
}

type ProgressStep = "idle" | "upload" | "ocr" | "classification" | "done";

export default function Upload({ onAnalysisComplete }: UploadProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState<ProgressStep>("idle");
  const [apiError, setApiError] = useState<string | null>(null);
  const [analyzedResult, setAnalyzedResult] = useState<DocumentData | null>(null);
  const [dropFlash, setDropFlash] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { addNotification } = useNotifications();

  const triggerFileBrowser = () => fileInputRef.current?.click();

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };
  const handleDragLeave = () => setIsDragging(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      selectFile(file);
      setDropFlash(true);
      setTimeout(() => setDropFlash(false), 700);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) selectFile(file);
  };

  const selectFile = (file: File) => {
    setApiError(null);
    setAnalyzedResult(null);
    setSelectedFile(file);
  };

  const removeSelectedFile = () => {
    setSelectedFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const friendlySize = (bytes: number) =>
    bytes >= 1024 * 1024
      ? `${(bytes / 1024 / 1024).toFixed(1)} MB`
      : `${(bytes / 1024).toFixed(0)} KB`;

  const handleRunAnalysis = async () => {
    if (!selectedFile) {
      setApiError("Veuillez sélectionner un document à analyser.");
      return;
    }

    setApiError(null);
    setIsAnalyzing(true);
    setAnalyzedResult(null);

    try {
      // Step 1 — upload file to backend
      setAnalysisProgress("upload");
      const docId = await uploadDocument(selectedFile);

      // Step 2 — poll every 2 s; backend runs OCR then classification
      setAnalysisProgress("ocr");
      const doc = await pollUntilDone(docId, (status) => {
        if (status === "En cours") setAnalysisProgress("classification");
      });

      // Step 3 — fetch NER entities
      setAnalysisProgress("classification");
      try {
        const entities = await fetchNER(docId);
        doc.entities = entities;
      } catch {
        // NER is optional — proceed without it
      }

      setAnalysisProgress("done");
      setAnalyzedResult(doc);
      onAnalysisComplete(doc);
      addNotification({
        type: "success",
        title: "Document traité",
        message: `${doc.name} a été analysé avec succès.`,
        doc_id: parseInt(doc.id, 10),
        filename: doc.name,
        doc_type: doc.documentType,
      });
    } catch (err: any) {
      setApiError(err.message || "Impossible de joindre le serveur FastAPI.");
      addNotification({
        type: "error",
        title: "Erreur de traitement",
        message: `Impossible de traiter ${selectedFile.name}.`,
        filename: selectedFile.name,
      });
      setAnalysisProgress("idle");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const stepActive = (step: ProgressStep, ...after: ProgressStep[]) =>
    [step, ...after].includes(analysisProgress);

  return (
    <div className="p-4 md:p-8 space-y-8 max-w-7xl mx-auto" id="upload-container">
      {/* Header */}
      <header className="space-y-1">
        <h1 className="text-3xl font-bold tracking-tight text-[#131b2e] font-sans">
          Télécharger des Documents
        </h1>
        <p className="text-sm text-[#464555]">
          Analysez vos fichiers PDF/image avec notre extracteur OCR + NER.
          Formats acceptés : <strong>PDF, PNG, JPG, TIFF</strong>. Limite : 10 MB.
        </p>
      </header>

      {/* Drag & Drop Zone */}
      <section>
        <motion.div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          animate={
            dropFlash
              ? { borderColor: "#006c49", backgroundColor: "rgba(0,108,73,0.05)" }
              : isDragging
              ? { borderColor: "#3525cd", scale: 0.99 }
              : { borderColor: "#eaedff", scale: 1 }
          }
          transition={{ duration: 0.3 }}
          className={`drop-zone relative rounded-3xl bg-white border-2 border-dashed p-8 md:p-12 flex flex-col items-center justify-center text-center ${
            isDragging ? "bg-[#3525cd]/5" : "hover:border-[#3525cd]/30"
          } ${isDragging ? "drop-zone-pulse" : ""} shadow-sm`}
        >
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            accept=".pdf,.png,.jpg,.jpeg,.tiff"
            className="hidden"
          />
          <div className="mb-6 p-6 bg-[#3525cd]/5 rounded-full text-[#3525cd]">
            <UploadCloud size={48} className={isDragging ? "animate-bounce" : ""} />
          </div>
          <h2 className="text-xl font-bold text-[#1e293b] mb-2 font-sans">
            Glissez et déposez votre document ici
          </h2>
          <p className="text-[#464555] text-sm mb-6 max-w-md">
            Formats pris en charge : <strong>PDF, PNG, JPG, TIFF</strong>. Taille limite : 10 MB.
          </p>
          <button
            onClick={triggerFileBrowser}
            className="bg-[#3525cd] hover:bg-[#3323cc] text-white px-6 py-2.5 rounded-xl font-semibold shadow-sm transition-all hover:shadow-md"
          >
            Parcourir mes fichiers
          </button>
        </motion.div>
        <style>{`
          .drop-zone-pulse {
            animation: drop-zone-dash-pulse 1.2s ease-in-out infinite;
          }
          @keyframes drop-zone-dash-pulse {
            0%, 100% { box-shadow: 0 0 0 0 rgba(53, 37, 205, 0.15); }
            50% { box-shadow: 0 0 0 6px rgba(53, 37, 205, 0.08); }
          }
        `}</style>
      </section>

      {/* Error */}
      {apiError && (
        <div className="bg-red-50 border border-red-200 text-[#ba1a1a] p-4 rounded-xl flex items-start gap-3">
          <AlertCircle className="shrink-0 mt-0.5" size={18} />
          <div>
            <h4 className="font-bold text-sm">Échec du traitement</h4>
            <p className="text-xs mt-1 text-red-700/80">{apiError}</p>
          </div>
        </div>
      )}

      {/* Status Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Selected File */}
        <div className="bg-white border border-[#eaedff] rounded-2xl p-6 flex flex-col gap-6 shadow-sm">
          <h3 className="text-xs font-bold text-[#464555] uppercase tracking-widest">
            Fichier sélectionné
          </h3>

          {selectedFile ? (
            <motion.div
              key={selectedFile.name}
              initial={{ y: 30, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="flex items-center gap-4 p-4 bg-slate-50 border border-[#eaedff] rounded-xl relative group"
            >
              <div className="h-12 w-12 bg-[#ba1a1a]/10 rounded-lg flex items-center justify-center text-[#ba1a1a]">
                <FileText size={24} />
              </div>
              <div className="flex-1 overflow-hidden">
                <p className="text-sm font-semibold text-[#1e293b] truncate">{selectedFile.name}</p>
                <p className="text-xs text-[#464555]">{friendlySize(selectedFile.size)}</p>
              </div>
              <button
                onClick={removeSelectedFile}
                className="p-1 px-1.5 hover:bg-slate-200 rounded-md transition-colors text-slate-500"
              >
                <X size={16} />
              </button>
            </motion.div>
          ) : (
            <div className="flex items-center justify-center h-20 bg-slate-50 border border-dashed border-[#eaedff] rounded-xl text-slate-400 text-sm">
              Aucun fichier sélectionné
            </div>
          )}

          <button
            onClick={handleRunAnalysis}
            disabled={isAnalyzing || !selectedFile}
            className="w-full bg-[#1e293b] text-white py-3 rounded-xl font-bold flex items-center justify-center gap-2 hover:bg-[#131b2e] hover:shadow-lg disabled:opacity-50 transition-all"
          >
            {isAnalyzing ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                <span>Traitement en cours…</span>
              </>
            ) : (
              <>
                <Play size={16} />
                <span>Lancer l'Analyse (OCR + NER)</span>
              </>
            )}
          </button>
        </div>

        {/* Progress Timeline */}
        <div className="bg-white border border-[#eaedff] rounded-2xl p-6 flex flex-col gap-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-[#464555] uppercase tracking-widest">
              État du traitement
            </h3>
            <span
              className={`flex items-center gap-1 text-xs font-semibold ${
                isAnalyzing ? "text-[#006c49]" : "text-slate-400"
              }`}
            >
              <span
                className={`block h-2 w-2 rounded-full bg-[#006c49] ${
                  isAnalyzing ? "animate-ping" : "opacity-30"
                }`}
              />
              {isAnalyzing ? "Pipeline actif" : "En attente"}
            </span>
          </div>

          <div className="grid grid-cols-4 gap-2 relative py-4">
            <div className="absolute top-[32px] left-8 right-8 h-0.5 bg-slate-100" />
            <motion.div
              className="absolute top-[32px] left-8 h-0.5 bg-[#006c49]"
              initial={{ width: "0%" }}
              animate={{
                width:
                  analysisProgress === "upload"
                    ? "15%"
                    : analysisProgress === "ocr"
                    ? "45%"
                    : analysisProgress === "classification"
                    ? "75%"
                    : analysisProgress === "done"
                    ? "100%"
                    : "0%",
              }}
              transition={{ duration: 0.5, ease: "easeInOut" }}
            />

            {(
              [
                { key: "upload", label: "Upload" },
                { key: "ocr", label: "OCR" },
                { key: "classification", label: "Classification" },
                { key: "done", label: "Terminé" },
              ] as { key: ProgressStep; label: string }[]
            ).map(({ key, label }, i) => {
              const steps: ProgressStep[] = ["upload", "ocr", "classification", "done"];
              const reached = steps.indexOf(analysisProgress) >= steps.indexOf(key);
              const active = analysisProgress === key && isAnalyzing;
              return (
                <div key={key} className="flex flex-col items-center gap-2 relative z-10 text-center">
                  <motion.div
                    initial={false}
                    animate={reached ? { scale: [0.7, 1.15, 1] } : { scale: 1 }}
                    transition={{ duration: 0.4, ease: "easeOut" }}
                    className={`h-8 w-8 rounded-full flex items-center justify-center border ${
                      reached
                        ? "bg-[#006c49] text-white border-[#006c49]"
                        : "bg-slate-50 text-slate-400 border-[#eaedff]"
                    }`}
                  >
                    {active ? (
                      <Loader2 size={14} className="animate-spin" />
                    ) : (
                      <Check size={14} />
                    )}
                  </motion.div>
                  <span
                    className={`text-[11px] font-bold ${
                      reached ? "text-[#006c49]" : "text-slate-400"
                    }`}
                  >
                    {label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Result Panel */}
      <AnimatePresence>
        {analyzedResult && (
          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
          >
            <div className="bg-white border-l-4 border-[#006c49] border-y border-r border-[#eaedff] rounded-2xl p-6 flex flex-col md:flex-row gap-6 shadow-sm">
              <div className="flex-1 space-y-6">
                <div>
                  <h3 className="text-xs font-bold text-[#464555] uppercase tracking-widest mb-4">
                    Résultat de l'Analyse
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 p-4 border border-[#eaedff] rounded-xl">
                      <p className="text-xs text-[#464555] mb-1">Catégorie</p>
                      <span className="inline-block px-2.5 py-1 bg-[#4f46e5]/10 text-[#4f46e5] rounded font-bold text-xs">
                        {analyzedResult.category}
                      </span>
                    </div>
                    <div className="bg-slate-50 p-4 border border-[#eaedff] rounded-xl">
                      <p className="text-xs text-[#464555] mb-1">Type de Document</p>
                      <span className="inline-block px-2.5 py-1 bg-[#006c49]/10 text-[#006c49] rounded font-bold text-xs uppercase">
                        {analyzedResult.documentType}
                      </span>
                    </div>
                  </div>
                </div>

                <div>
                  <div className="flex justify-between items-center mb-1.5">
                    <p className="text-xs text-[#464555] font-semibold">Confiance</p>
                    <span className="text-xs font-bold text-[#006c49]">
                      {Math.round(analyzedResult.confidence * 100)}%
                    </span>
                  </div>
                  <div className="w-full bg-[#dae2fd] rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-[#006c49] h-full rounded-full transition-all duration-1000"
                      style={{ width: `${analyzedResult.confidence * 100}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="flex-1 md:border-l border-[#eaedff] md:pl-6 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-xs font-bold text-[#464555] uppercase tracking-widest">
                    Texte Extrait (OCR)
                  </h3>
                  <span className="text-xs font-semibold text-[#4f46e5] bg-[#4f46e5]/5 px-2.5 py-0.5 rounded-full inline-flex items-center gap-1">
                    <Sparkles size={12} />
                    Tesseract
                  </span>
                </div>
                <div className="bg-slate-50 p-4 border border-[#eaedff] rounded-xl h-40 overflow-y-auto relative">
                  <p className="text-[#464555] font-mono text-xs leading-relaxed whitespace-pre-wrap">
                    {analyzedResult.extractedText || "Aucun texte extrait."}
                  </p>
                  <div className="absolute bottom-0 left-0 right-0 h-8 bg-gradient-to-t from-slate-50 to-transparent pointer-events-none" />
                </div>
              </div>
            </div>
          </motion.section>
        )}
      </AnimatePresence>
    </div>
  );
}
