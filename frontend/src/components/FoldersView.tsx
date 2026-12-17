/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useMemo, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Folder, FolderOpen, FileText, ChevronRight, Eye } from "lucide-react";
import { DocumentData, FolderGroup, TaxonomyType } from "../types.js";
import { getFolders, getTaxonomy } from "../services/api.js";

interface FoldersViewProps {
  documents: DocumentData[];
  onViewDoc: (id: string) => void;
}

function formatDocType(docType: string): string {
  return docType.replace(/_/g, " ");
}

export default function FoldersView({ documents, onViewDoc }: FoldersViewProps) {
  const [taxonomy, setTaxonomy] = useState<TaxonomyType[] | null>(null);
  const [folders, setFolders] = useState<FolderGroup[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getTaxonomy(), getFolders()])
      .then(([taxonomyData, foldersData]) => {
        setTaxonomy(taxonomyData);
        setFolders(foldersData);
      })
      .catch((e) => setError(e.message || "Impossible de charger les dossiers."));
  }, []);

  // Merge the full 17-type taxonomy with the actual folders/documents from the backend.
  // Types with no folder yet still appear, with a count of 0.
  const allGroups = useMemo<FolderGroup[]>(() => {
    if (!taxonomy) return [];
    const byKey = new Map<string, FolderGroup>();

    for (const t of taxonomy) {
      const key = `${t.categorie}::${t.doc_type}`;
      byKey.set(key, {
        folder_name: `${t.categorie.charAt(0).toUpperCase() + t.categorie.slice(1)} / ${
          formatDocType(t.doc_type).charAt(0).toUpperCase() + formatDocType(t.doc_type).slice(1)
        }`,
        categorie: t.categorie,
        doc_type: t.doc_type,
        documents: [],
        count: 0,
      });
    }
    // Overlay real folder data (covers the 17 types once organized, plus any
    // out-of-taxonomy bucket like "unknown / autre" for unclassified documents).
    for (const f of folders || []) {
      const key = `${f.categorie}::${f.doc_type}`;
      byKey.set(key, f);
    }
    return Array.from(byKey.values());
  }, [taxonomy, folders]);

  useEffect(() => {
    if (allGroups.length > 0 && !selectedKey) {
      const firstWithDocs = allGroups.find((g) => g.count > 0);
      const target = firstWithDocs || allGroups[0];
      setSelectedKey(`${target.categorie}::${target.doc_type}`);
    }
  }, [allGroups, selectedKey]);

  // Group by categorie for the tree on the left
  const categorieGroups = useMemo(() => {
    const map = new Map<string, FolderGroup[]>();
    for (const g of allGroups) {
      const arr = map.get(g.categorie) || [];
      arr.push(g);
      map.set(g.categorie, arr);
    }
    return Array.from(map.entries()).map(([categorie, groups]) => ({
      categorie,
      groups,
      total: groups.reduce((sum, g) => sum + g.count, 0),
    }));
  }, [allGroups]);

  const selectedFolder = useMemo(
    () => allGroups.find((g) => `${g.categorie}::${g.doc_type}` === selectedKey) || null,
    [allGroups, selectedKey]
  );

  // Map selected folder's document refs to full DocumentData for the right panel
  const selectedDocs = useMemo(() => {
    if (!selectedFolder) return [];
    const ids = new Set(selectedFolder.documents.map((d) => String(d.id)));
    return documents.filter((d) => ids.has(d.id));
  }, [selectedFolder, documents]);

  if (error) {
    return (
      <div className="p-4 md:p-8 max-w-7xl mx-auto">
        <div className="bg-red-50 border border-red-200 text-[#ba1a1a] p-4 rounded-xl text-sm">{error}</div>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-8 space-y-6 max-w-7xl mx-auto" id="folders-view-container">
      <header className="space-y-1">
        <h1 className="text-3xl font-bold tracking-tight text-[#131b2e] font-sans">Dossiers</h1>
        <p className="text-sm text-[#464555]">
          Les 17 types de documents reconnus par l'IA, organisés automatiquement par catégorie.
        </p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-6">
        {/* Left panel — full taxonomy tree */}
        <div className="bg-white border border-[#eaedff] rounded-2xl p-3 shadow-sm h-fit">
          {categorieGroups.map(({ categorie, groups, total }) => (
            <div key={categorie} className="mb-2">
              <div className="flex items-center gap-2 px-3 py-2 text-xs font-bold text-[#1e293b] uppercase tracking-wider">
                <FolderOpen size={15} className="text-[#4f46e5]" />
                <span className="flex-1 truncate capitalize">{categorie}</span>
                <span className="text-[10px] font-bold text-slate-400">{total}</span>
              </div>
              <div className="space-y-0.5">
                {groups.map((g) => {
                  const key = `${g.categorie}::${g.doc_type}`;
                  const isActive = key === selectedKey;
                  return (
                    <button
                      key={key}
                      onClick={() => setSelectedKey(key)}
                      className={`w-full flex items-center gap-2 pl-8 pr-3 py-2 rounded-xl text-xs font-semibold transition-colors text-left ${
                        isActive
                          ? "bg-[#4f46e5]/10 text-[#3525cd]"
                          : g.count === 0
                          ? "text-slate-400 hover:bg-slate-50"
                          : "text-[#464555] hover:bg-slate-50 hover:text-[#111827]"
                      }`}
                    >
                      <FileText size={13} className="shrink-0" />
                      <span className="flex-1 truncate capitalize">{formatDocType(g.doc_type)}</span>
                      <span className="text-[10px] font-bold text-slate-400">({g.count})</span>
                      {isActive && <ChevronRight size={12} className="shrink-0 text-[#3525cd]" />}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        {/* Right panel — documents in selected folder */}
        <div className="bg-white border border-[#eaedff] rounded-2xl shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-[#eaedff] bg-[#faf8ff] flex items-center justify-between">
            <h3 className="text-sm font-bold text-[#1e293b]">
              {selectedFolder ? selectedFolder.folder_name : "Sélectionnez un dossier"}
            </h3>
            {selectedFolder && (
              <span className="text-xs font-bold text-[#4f46e5] bg-[#4f46e5]/10 px-2.5 py-1 rounded-full">
                {selectedFolder.count} document(s)
              </span>
            )}
          </div>

          <div className="divide-y divide-[#eaedff]">
            <AnimatePresence mode="wait">
              {selectedDocs.length === 0 ? (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="px-6 py-10 text-center"
                >
                  <Folder size={32} className="mx-auto text-slate-300 mb-2" />
                  <p className="text-sm text-slate-400">Aucun document dans ce dossier pour le moment.</p>
                </motion.div>
              ) : (
                selectedDocs.map((doc, idx) => (
                  <motion.div
                    key={doc.id}
                    initial={{ opacity: 0, x: 16 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.25, delay: idx * 0.03 }}
                    onClick={() => onViewDoc(doc.id)}
                    className="flex items-center justify-between gap-4 px-6 py-4 hover:bg-[#faf8ff] transition-colors cursor-pointer group"
                  >
                    <div className="flex items-center gap-3 overflow-hidden">
                      <span className="p-2 bg-purple-50 text-[#3525cd] rounded-lg shrink-0">
                        <FileText size={16} />
                      </span>
                      <div className="overflow-hidden">
                        <p className="text-sm font-semibold text-[#1e293b] truncate group-hover:text-[#3525cd] transition-colors">
                          {doc.name}
                        </p>
                        <p className="text-xs text-[#464555]">{doc.date}</p>
                      </div>
                    </div>
                    <button className="p-2 text-slate-500 hover:bg-slate-100 hover:text-[#3525cd] rounded-lg transition-colors shrink-0">
                      <Eye size={15} />
                    </button>
                  </motion.div>
                ))
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
}
