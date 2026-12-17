/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import NumberFlow from "@number-flow/react";
import {
  FileText, 
  CheckCircle2, 
  Clock, 
  XCircle, 
  Calendar, 
  TrendingUp, 
  ArrowRight,
  MoreHorizontal
} from "lucide-react";
import { DocumentData, UserRole } from "../types.js";

interface DashboardProps {
  documents: DocumentData[];
  onViewDoc: (id: string) => void;
  onNavigateToUpload: () => void;
  onNavigateToDocuments: () => void;
  isLoading?: boolean;
  role?: UserRole;
}

export default function Dashboard({
  documents,
  onViewDoc,
  onNavigateToUpload,
  onNavigateToDocuments,
  isLoading = false,
  role = "professor",
}: DashboardProps) {
  const [hoveredSegment, setHoveredSegment] = useState<string | null>(null);

  // Derive stats dynamically from actual document list
  const totalDocs = documents.length;
  const processedDocs = documents.filter(d => d.status === "Traité").length;
  const pendingDocs = documents.filter(d => d.status === "En cours" || d.status === "En révision").length;
  const errorDocs = documents.filter(d => d.status === "Erreur").length;

  const processedPercentage = totalDocs > 0 ? Math.round((processedDocs / totalDocs) * 100) : 0;

  // Calculate category distribution
  const categoriesMap: { [key: string]: number } = {};
  documents.forEach(doc => {
    const cat = doc.category || "Autre";
    categoriesMap[cat] = (categoriesMap[cat] || 0) + 1;
  });

  const categoryData = Object.entries(categoriesMap).map(([name, count]) => ({
    name,
    count,
    percentage: totalDocs > 0 ? Math.round((count / totalDocs) * 100) : 0
  })).sort((a, b) => b.count - a.count);

  // Color palette — covers backend lowercase keys + French title-case aliases
  const COLOR_MAP: Record<string, string> = {
    // backend values (lowercase)
    administratif:   "#4f46e5",
    pedagogique:     "#10b981",
    certificat:      "#f59e0b",
    facture:         "#ef4444",
    contrat:         "#8b5cf6",
    rapport:         "#06b6d4",
    juridique:       "#ec4899",
    technique:       "#0ea5e9",
    rh:              "#a855f7",
    financier:       "#f97316",
    medical:         "#14b8a6",
    unknown:         "#94a3b8",
    autre:           "#64748b",
    // French title-case aliases
    "Administratif": "#4f46e5",
    "Éducation":     "#10b981",
    "Certificat":    "#f59e0b",
    "Facture":       "#ef4444",
    "Contrat":       "#8b5cf6",
    "Rapport":       "#06b6d4",
    "Autre":         "#94a3b8",
  };

  // Index-based fallback for any unlisted category
  const FALLBACK_COLORS = [
    "#4f46e5","#10b981","#f59e0b","#ef4444","#8b5cf6",
    "#06b6d4","#ec4899","#0ea5e9","#a855f7","#f97316",
  ];

  const getColor = (name: string, index: number): string =>
    COLOR_MAP[name] ?? COLOR_MAP[name.toLowerCase()] ?? FALLBACK_COLORS[index % FALLBACK_COLORS.length];

  // kept for legend dots (Tailwind can't use dynamic arbitrary values, so use inline style instead)
  const segmentColors = {}; // unused — replaced by getColor()
  const segmentSvgColors = {}; // unused — replaced by getColor()

  // SVG Donut calculation helper (single path or segmented circles)
  let accumulatedPercent = 0;
  const segments = categoryData.map((data) => {
    const strokeDash = data.percentage;
    const strokeOffset = 100 - accumulatedPercent;
    accumulatedPercent += data.percentage;
    return {
      ...data,
      strokeDash,
      strokeOffset
    };
  });

  return (
    <div className="p-4 md:p-8 space-y-8 max-w-7xl mx-auto" id="dashboard-container">
      {/* Welcome Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4" id="dashboard-header">
        <div>
          <h1 className="text-3xl font-bold Tracking-tight text-[#131b2e] font-sans">
            Tableau de bord
          </h1>
          <p className="text-sm text-[#464555] mt-1">
            Bienvenue, voici un aperçu intelligent de vos analyses de documents d'entreprise.
          </p>
          {role === "professor" && (
            <p className="text-xs text-[#92400e] mt-1">Statistiques filtrées selon votre rôle</p>
          )}
        </div>
        <div className="flex gap-3">
          <button 
            onClick={onNavigateToUpload}
            className="flex items-center gap-2 bg-[#3525cd] hover:bg-[#3323cc] text-white px-5 py-2.5 rounded-xl font-semibold shadow-sm transition-all hover:shadow-lg hover:scale-[1.02]"
            id="dashboard-new-analysis-btn"
          >
            <TrendingUp size={16} />
            <span>Nouvelle Analyse</span>
          </button>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6" id="dashboard-kpis">
        {/* KPI: Total */}
        <motion.div
          className="bg-white border border-[#eaedff] p-6 rounded-2xl flex flex-col gap-4 shadow-sm"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0 }}
          whileHover={{ scale: 1.02, boxShadow: "0 12px 24px rgba(79,70,229,0.12)", transition: { duration: 0.2, ease: "easeOut" } }}
          id="kpi-total"
        >
          <div className="flex justify-between items-start">
            <span className="p-3 bg-[#4f46e5]/10 rounded-xl text-[#3525cd]">
              <FileText size={24} />
            </span>
            <span className="text-[#006c49] text-xs font-bold px-2 py-1 bg-[#6cf8bb]/25 rounded-full">+12%</span>
          </div>
          <div>
            <p className="text-[#464555] text-xs font-medium uppercase tracking-wider">Total Documents</p>
            <h3 className="text-3xl font-extrabold text-[#1e293b] mt-1">
              {isLoading ? (
                <span className="inline-block h-8 w-14 rounded skeleton-shimmer" />
              ) : (
                <NumberFlow value={totalDocs} transformTiming={{ duration: 1200, easing: "ease-out" }} />
              )}
            </h3>
          </div>
        </motion.div>

        {/* KPI: Proc */}
        <motion.div
          className="bg-white border border-[#eaedff] p-6 rounded-2xl flex flex-col gap-4 shadow-sm"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.1 }}
          whileHover={{ scale: 1.02, boxShadow: "0 12px 24px rgba(79,70,229,0.12)", transition: { duration: 0.2, ease: "easeOut" } }}
          id="kpi-processed"
        >
          <div className="flex justify-between items-start">
            <span className="p-3 bg-[#006c49]/10 rounded-xl text-[#006c49]">
              <CheckCircle2 size={24} />
            </span>
            <span className="text-[#006c49] text-xs font-bold px-2 py-1 bg-[#6cf8bb]/25 rounded-full">{processedPercentage}%</span>
          </div>
          <div>
            <p className="text-[#464555] text-xs font-medium uppercase tracking-wider">Traités</p>
            <h3 className="text-3xl font-extrabold text-[#1e293b] mt-1">
              {isLoading ? (
                <span className="inline-block h-8 w-14 rounded skeleton-shimmer" />
              ) : (
                <NumberFlow value={processedDocs} transformTiming={{ duration: 1200, easing: "ease-out" }} />
              )}
            </h3>
          </div>
        </motion.div>

        {/* KPI: Pend */}
        <motion.div
          className="bg-white border border-[#eaedff] p-6 rounded-2xl flex flex-col gap-4 shadow-sm"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.2 }}
          whileHover={{ scale: 1.02, boxShadow: "0 12px 24px rgba(79,70,229,0.12)", transition: { duration: 0.2, ease: "easeOut" } }}
          id="kpi-pending"
        >
          <div className="flex justify-between items-start">
            <span className="p-3 bg-[#684000]/10 rounded-xl text-[#684000]">
              <Clock size={24} />
            </span>
            <span className="text-[#684000] text-xs font-bold px-2 py-1 bg-[#ffddb8]/40 rounded-full">En cours</span>
          </div>
          <div>
            <p className="text-[#464555] text-xs font-medium uppercase tracking-wider">En attente</p>
            <h3 className="text-3xl font-extrabold text-[#1e293b] mt-1">
              {isLoading ? (
                <span className="inline-block h-8 w-14 rounded skeleton-shimmer" />
              ) : (
                <NumberFlow value={pendingDocs} transformTiming={{ duration: 1200, easing: "ease-out" }} />
              )}
            </h3>
          </div>
        </motion.div>

        {/* KPI: Errs */}
        <motion.div
          className="bg-white border border-[#eaedff] p-6 rounded-2xl flex flex-col gap-4 shadow-sm"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.3 }}
          whileHover={{ scale: 1.02, boxShadow: "0 12px 24px rgba(79,70,229,0.12)", transition: { duration: 0.2, ease: "easeOut" } }}
          id="kpi-errors"
        >
          <div className="flex justify-between items-start">
            <span className="p-3 bg-[#ba1a1a]/10 rounded-xl text-[#ba1a1a]">
              <XCircle size={24} />
            </span>
            <span className="text-[#ba1a1a] text-xs font-bold px-2 py-1 bg-[#ffdad6] rounded-full">Erreur</span>
          </div>
          <div>
            <p className="text-[#464555] text-xs font-medium uppercase tracking-wider">Erreurs d'Analyse</p>
            <h3 className="text-3xl font-extrabold text-[#1e293b] mt-1">
              {isLoading ? (
                <span className="inline-block h-8 w-14 rounded skeleton-shimmer" />
              ) : (
                <NumberFlow value={errorDocs} transformTiming={{ duration: 1200, easing: "ease-out" }} />
              )}
            </h3>
          </div>
        </motion.div>
      </div>

      {/* Main Stats Block */}
      <div className="grid grid-cols-1 lg:grid-cols-10 gap-6" id="dashboard-main-sections">
        {/* Category breakdown (Donut SVG) */}
        <div className="lg:col-span-6 bg-white border border-[#eaedff] p-6 rounded-2xl flex flex-col shadow-sm" id="section-categories">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-lg font-bold text-[#1e293b]">Répartition par type</h2>
            <button 
              onClick={onNavigateToDocuments}
              className="text-[#3525cd] text-xs font-bold hover:underline flex items-center gap-1"
            >
              Voir détails <ArrowRight size={14} />
            </button>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-around gap-6 flex-1">
            {/* SVG Interactive Donut Chart */}
            <div className="relative w-48 h-48 flex items-center justify-center">
              <svg viewBox="0 0 42 42" className="w-full h-full transform -rotate-90">
                <circle cx="21" cy="21" r="15.915" fill="transparent" stroke="#f1f3f9" strokeWidth="4" />
                {totalDocs === 0 ? (
                  <circle cx="21" cy="21" r="15.915" fill="transparent" stroke="#e2e8f0" strokeWidth="4" />
                ) : (
                  segments.map((segment, index) => {
                    const color = getColor(segment.name, index);
                    const strokeDashValue = `${segment.strokeDash} ${100 - segment.strokeDash}`;
                    return (
                      <motion.circle
                        key={index}
                        cx="21"
                        cy="21"
                        r="15.915"
                        fill="transparent"
                        stroke={color}
                        strokeWidth={hoveredSegment === segment.name ? "5" : "4"}
                        strokeDasharray={strokeDashValue}
                        initial={{ strokeDashoffset: segment.strokeOffset + segment.strokeDash }}
                        animate={{ strokeDashoffset: segment.strokeOffset }}
                        transition={{ duration: 1.5, ease: "easeInOut" }}
                        className="cursor-pointer"
                        style={{ transition: "stroke-width 0.3s ease" }}
                        onMouseEnter={() => setHoveredSegment(segment.name)}
                        onMouseLeave={() => setHoveredSegment(null)}
                      />
                    );
                  })
                )}
              </svg>
              {/* Central Text */}
              <div className="absolute text-center flex flex-col items-center">
                <span className="text-3xl font-extrabold text-[#111827]">{totalDocs}</span>
                <span className="text-[10px] text-[#464555] font-semibold uppercase tracking-wider">Docs analysés</span>
              </div>
            </div>

            {/* Legends & interactive metrics */}
            <div className="flex flex-col gap-2 w-full sm:w-auto max-w-sm">
              {categoryData.length === 0 ? (
                <p className="text-sm text-[#464555] italic text-center">Aucun document importé.</p>
              ) : (
                categoryData.map((data, index) => {
                  const color = getColor(data.name, index);
                  const isHovered = hoveredSegment === data.name;
                  return (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.3, delay: 1.5 + index * 0.08 }}
                      onMouseEnter={() => setHoveredSegment(data.name)}
                      onMouseLeave={() => setHoveredSegment(null)}
                      className={`flex items-center gap-3 p-2 rounded-lg transition-all ${
                        isHovered ? "bg-[#faf8ff] scale-[1.03]" : ""
                      }`}
                    >
                      <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: color }} />
                      <div className="flex justify-between items-center w-48 sm:w-56">
                        <span className="text-sm font-semibold text-[#1e293b]">{data.name}</span>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-[#464555]">{data.count} file(s)</span>
                          <span className="text-sm font-bold text-[#1e293b]">{data.percentage}%</span>
                        </div>
                      </div>
                    </motion.div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Recent Activites (List) */}
        <div className="lg:col-span-4 bg-white border border-[#eaedff] p-6 rounded-2xl shadow-sm flex flex-col" id="section-activities">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-lg font-bold text-[#1e293b]">Activité récente</h2>
            <MoreHorizontal size={20} className="text-[#464555] cursor-pointer" />
          </div>

          <div className="flex flex-col gap-3 flex-1 overflow-y-auto max-h-[300px] pr-1">
            {isLoading ? (
              [0, 1, 2].map((i) => (
                <div key={i} className="flex items-center justify-between p-3 rounded-xl">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl skeleton-shimmer" />
                    <div className="space-y-1.5">
                      <div className="h-3.5 w-40 rounded skeleton-shimmer" />
                      <div className="h-2.5 w-24 rounded skeleton-shimmer" />
                    </div>
                  </div>
                  <div className="h-5 w-16 rounded-full skeleton-shimmer" />
                </div>
              ))
            ) : documents.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-10 text-center gap-2">
                <FileText size={40} className="text-gray-300" />
                <p className="text-sm text-[#464555] font-medium">Aucune activité enregistrée</p>
                <p className="text-xs text-slate-400">Glissez-déposez un document et notre IA l'analysera.</p>
              </div>
            ) : (
              documents.slice(0, 5).map((doc, index) => {
                let badgeColor = "bg-[#ffdad6] text-[#ba1a1a] border-[#ffdad6]/20";
                const isTraite = doc.status === "Traité";
                if (isTraite) badgeColor = "bg-[#6cf8bb]/20 text-[#006c49] border-[#6cf8bb]/30";
                if (doc.status === "En cours" || doc.status === "En révision") badgeColor = "bg-[#ffddb8]/40 text-[#684000] border-[#ffddb8]/50";

                return (
                  <motion.div
                    key={doc.id}
                    onClick={() => onViewDoc(doc.id)}
                    className="flex items-center justify-between group p-3 hover:bg-[#faf8ff] rounded-xl border border-transparent hover:border-[#eaedff] transition-all cursor-pointer"
                    initial={{ opacity: 0, x: 24 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3, delay: index * 0.05 }}
                    whileHover={{ scale: 1.01 }}
                  >
                    <div className="flex items-center gap-3 overflow-hidden">
                      <div className="w-10 h-10 rounded-xl bg-purple-50 flex items-center justify-center text-[#4f46e5] shrink-0">
                        <FileText size={18} />
                      </div>
                      <div className="overflow-hidden">
                        <h4 className="text-sm font-semibold text-[#1e293b] truncate w-40 md:w-56 group-hover:text-[#3525cd] transition-colors">{doc.name}</h4>
                        <div className="flex items-center gap-1.5 mt-0.5">
                          <Calendar size={12} className="text-slate-400" />
                          <p className="text-[11px] text-[#464555]">{doc.date}</p>
                        </div>
                      </div>
                    </div>
                    <motion.span
                      className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border capitalize shrink-0 ${badgeColor}`}
                      initial={isTraite ? { boxShadow: "0 0 0 0 rgba(16,185,129,0.6)" } : undefined}
                      animate={isTraite ? { boxShadow: ["0 0 0 0 rgba(16,185,129,0.6)", "0 0 0 6px rgba(16,185,129,0)"] } : undefined}
                      transition={isTraite ? { duration: 0.8, delay: index * 0.05 + 0.3 } : undefined}
                    >
                      {doc.status}
                    </motion.span>
                  </motion.div>
                );
              })
            )}
          </div>
          <button 
            onClick={onNavigateToDocuments}
            className="w-full mt-6 py-2.5 border border-[#eaedff] hover:bg-[#eaedff]/35 rounded-xl text-sm font-bold text-[#1e293b] transition-colors shadow-sm text-center"
          >
            Consulter tout l'historique
          </button>
        </div>
      </div>
    </div>
  );
}
