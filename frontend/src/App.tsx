/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  LayoutDashboard,
  UploadCloud,
  FileText,
  Settings,
  LogOut,
  Plus,
  HelpCircle,
  Menu,
  Bell,
  Search,
  CheckCircle,
  ShieldAlert,
  Folder,
  X
} from "lucide-react";
import { DocumentData, UserRole } from "./types.js";
import { fetchDocuments as apiFetchDocuments, deleteDocument as apiDeleteDocument, getCurrentUser } from "./services/api.js";
import Login from "./components/Login.js";
import Dashboard from "./components/Dashboard.js";
import Upload from "./components/Upload.js";
import DocumentsList from "./components/DocumentsList.js";
import DocumentDetail from "./components/DocumentDetail.js";
import FoldersView from "./components/FoldersView.js";
import SettingsPage from "./components/Settings.js";
import NotificationPanel from "./components/NotificationPanel.js";
import ChatWidget from "./components/ChatWidget.js";
import { NotificationProvider, useNotifications } from "./context/NotificationContext.js";

type NavPage = "dashboard" | "upload" | "documents" | "detail" | "admin" | "folders" | "settings";

export default function App() {
  // ── Auth ──────────────────────────────────────────────────────────────────
  const [userEmail, setUserEmail] = useState<string | null>(
    () => localStorage.getItem("doc_session") || sessionStorage.getItem("doc_session")
  );

  const handleLogin = (email: string) => setUserEmail(email);

  const handleLogout = () => {
    localStorage.removeItem("doc_session");
    sessionStorage.removeItem("doc_session");
    localStorage.removeItem("auth_user");
    sessionStorage.removeItem("auth_user");
    setUserEmail(null);
  };

  if (!userEmail) {
    return <Login onLogin={handleLogin} />;
  }

  // ── Main app ──────────────────────────────────────────────────────────────
  const role: UserRole = getCurrentUser()?.role || "professor";
  return (
    <NotificationProvider>
      <AppShell userEmail={userEmail} onLogout={handleLogout} role={role} />
    </NotificationProvider>
  );
}

function AppShell({ userEmail, onLogout, role }: { userEmail: string; onLogout: () => void; role: UserRole }) {
  const [activePage, setActivePage] = useState<NavPage>("dashboard");
  const [documents, setDocuments] = useState<DocumentData[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isLoadingDocs, setIsLoadingDocs] = useState(true);
  const [notifOpen, setNotifOpen] = useState(false);
  const { unreadCount } = useNotifications();

  const fetchDocuments = async () => {
    try {
      setIsLoadingDocs(true);
      const data = await apiFetchDocuments();
      setDocuments(data);
    } catch (err) {
      console.warn("Backend non disponible :", err);
      setDocuments([]);
    } finally {
      setIsLoadingDocs(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  // Handle detailed view of a document
  const handleViewDoc = (id: string) => {
    setSelectedDocId(id);
    setActivePage("detail");
    setSidebarOpen(false);
  };

  const handleDeleteDoc = async (id: string) => {
    if (!confirm("Voulez-vous vraiment supprimer ce document ? Cette action est irréversible.")) {
      return;
    }
    try {
      await apiDeleteDocument(id);
    } catch (err) {
      console.error("Erreur de suppression :", err);
    } finally {
      setDocuments(prev => prev.filter(doc => doc.id !== id));
      if (selectedDocId === id) {
        setSelectedDocId(null);
        setActivePage("documents");
      }
    }
  };

  // Add parsed document and navigate to details
  const handleAnalysisComplete = (newDoc: DocumentData) => {
    setDocuments(prev => [newDoc, ...prev]);
    setSelectedDocId(newDoc.id);
    setActivePage("detail");
  };

  const handleReAnalyze = async (id: string) => {
    // Re-run classification (all 17 doc types) on the already-extracted text, then refresh
    try {
      const { reclassifyDocument } = await import("./services/api.js");
      const refreshed = await reclassifyDocument(id);
      setDocuments(prev => prev.map(d => d.id === id ? { ...refreshed, id } : d));
    } catch (err) {
      console.error("Re-analyse échouée :", err);
    }
  };

  // Find currently selected document
  const selectedDoc = documents.find(d => d.id === selectedDocId);

  // Render Page Content conditionally
  const renderPage = () => {
    switch (activePage) {
      case "dashboard":
        return (
          <Dashboard
            documents={documents}
            onViewDoc={handleViewDoc}
            onNavigateToUpload={() => setActivePage("upload")}
            onNavigateToDocuments={() => setActivePage("documents")}
            isLoading={isLoadingDocs}
            role={role}
          />
        );
      case "upload":
        return (
          <Upload
            onAnalysisComplete={handleAnalysisComplete}
          />
        );
      case "documents":
        return (
          <DocumentsList
            documents={documents}
            onViewDoc={handleViewDoc}
            onDeleteDoc={handleDeleteDoc}
            isLoading={isLoadingDocs}
            role={role}
          />
        );
      case "folders":
        return (
          <FoldersView
            documents={documents}
            onViewDoc={handleViewDoc}
          />
        );
      case "settings":
        return <SettingsPage role={role} />;
      case "detail":
        return selectedDoc ? (
          <DocumentDetail 
            doc={selectedDoc}
            onBack={() => {
              setSelectedDocId(null);
              setActivePage("documents");
            }}
            onReAnalyze={handleReAnalyze}
          />
        ) : (
          <div className="p-8 text-center bg-white rounded-3xl border border-[#eaedff] max-w-md mx-auto mt-12 card-shadow">
            <h2 className="text-lg font-bold text-slate-800">Aucun document sélectionné</h2>
            <p className="text-sm text-slate-500 mt-2">Veuillez d'abord sélectionner un fichier à analyser.</p>
            <button 
              onClick={() => setActivePage("documents")}
              className="mt-4 px-4 py-2 bg-[#3525cd] text-white text-xs font-bold rounded-lg hover:bg-purple-800 transition-colors"
            >
              Voir la Liste
            </button>
          </div>
        );
      case "admin":
        return (
          <div className="p-6 md:p-8 max-w-7xl mx-auto space-y-6" id="admin-page">
            <div className="space-y-1">
              <h1 className="text-3xl font-bold text-[#131b2e] font-sans">Panneau d'Administration</h1>
              <p className="text-sm text-[#464555]">Supervisez la liaison avec les services AWS Textract & Google Cloud / Gemini AI.</p>
            </div>
            <div className="bg-white rounded-2xl border border-[#eaedff] p-6 shadow-sm space-y-6">
              <div className="flex items-center gap-4 p-4 bg-emerald-50 border border-emerald-100 rounded-xl">
                <CheckCircle className="text-emerald-600 shrink-0" size={24} />
                <div>
                  <h3 className="font-bold text-[#1e293b] text-sm">Services d'Ingestion Opérationnels</h3>
                  <p className="text-xs text-slate-500 mt-0.5">Le routeur d'API locale et le connecteur Gemini 3.5 sont actifs et configurés sur le port 3000.</p>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-slate-50 border border-[#eaedff] rounded-xl flex flex-col gap-1">
                  <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">Version du connecteur</span>
                  <p className="text-lg font-extrabold text-[#131b2e] font-sans">Gemini SDK @google/genai ^2.4.0</p>
                </div>
                <div className="p-4 bg-slate-50 border border-[#eaedff] rounded-xl flex flex-col gap-1">
                  <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">Base de stockage locale</span>
                  <p className="text-lg font-extrabold text-[#131b2e] font-sans">In-Memory Server State</p>
                </div>
              </div>
            </div>
          </div>
        );
      default:
        return null;
    }
  };

  const navItems = [
    { id: "dashboard", label: "Dashboard", icon: <LayoutDashboard size={18} /> },
    { id: "upload", label: "Import & OCR", icon: <UploadCloud size={18} /> },
    { id: "documents", label: "Documents", icon: <FileText size={18} /> },
    { id: "folders", label: "Dossiers", icon: <Folder size={18} /> },
    { id: "admin", label: "Admin Config", icon: <ShieldAlert size={18} /> },
  ];

  return (
    <div className="flex min-h-screen bg-[#faf8ff] text-[#1e293b] antialiased" id="docintelligence-app">
      
      {/* 1. Mobile Top Navigation header */}
      <top className="fixed top-0 left-0 w-full z-50 h-16 bg-white border-b border-slate-150 flex items-center justify-between px-4 lg:hidden">
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <img
            src="/logo.png"
            alt="ENIAD·IQ"
            style={{ width: "36px", height: "36px", objectFit: "contain" }}
          />
          <span style={{ fontWeight: 700, fontSize: "18px", color: "#131b2e" }}>
            ENIAD<span style={{ color: "#4f46e5" }}>·IQ</span>
          </span>
        </div>
        <div className="flex items-center gap-3">
          <button 
            onClick={() => {
              setSelectedDocId(null);
              setActivePage("upload");
            }}
            className="p-2 text-[#3525cd] hover:bg-[#3525cd]/5 rounded-xl transition-all"
          >
            <Plus size={18} />
          </button>
          <button 
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 hover:bg-slate-100 rounded-xl text-slate-700 transition-all"
          >
            {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </top>

      {/* 2. Side navigation menu (Tablet & Desktop) */}
      <aside 
        className={`fixed left-0 top-0 h-full w-[280px] bg-white border-r border-[#eaedff] flex flex-col pt-16 lg:pt-0 z-40 transition-transform lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
        id="side-navigation-bar"
      >
        <div className="p-6 pb-2 hidden lg:block" id="sidebar-header-desktop">
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <img
              src="/logo.png"
              alt="ENIAD·IQ"
              style={{ width: "68px", height: "68px", objectFit: "contain" }}
            />
            <div>
              <span style={{ fontWeight: 700, fontSize: "18px", color: "#131b2e" }}>
                ENIAD<span style={{ color: "#4f46e5" }}>·IQ</span>
              </span>
              <div className="text-xs font-semibold text-slate-400">Enterprise AI</div>
            </div>
          </div>
        </div>

        {/* Action Call to create new analyses */}
        <div className="p-4" id="sidebar-action-creator">
          <button 
            onClick={() => {
              setSelectedDocId(null);
              setActivePage("upload");
              setSidebarOpen(false);
            }}
            className="w-full flex items-center justify-center gap-2 bg-[#3525cd] hover:bg-[#3323cc] text-white py-3 rounded-xl font-semibold shadow-sm hover:shadow-md transition-all hover:scale-[1.02] text-sm"
          >
            <Plus size={18} />
            <span>New Analysis</span>
          </button>
        </div>

        {/* Dynamic Nav link Items */}
        <nav className="flex-1 px-3 space-y-1 py-3" id="sidebar-nav-list">
          {navItems.map((item) => {
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setActivePage(item.id as NavPage);
                  setSelectedDocId(null);
                  setSidebarOpen(false);
                }}
                className={`relative w-full flex items-center gap-3.5 px-4 py-3 rounded-xl text-sm font-semibold transition-all duration-200 ${
                  isActive
                    ? "bg-[#3525cd]/15 text-[#3525cd] font-bold"
                    : "text-[#464555] hover:bg-slate-50 hover:text-[#111827]"
                }`}
              >
                {isActive && (
                  <motion.span
                    layoutId="nav-indicator"
                    className="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-full bg-[#3525cd]"
                    transition={{ type: "spring", stiffness: 500, damping: 35 }}
                  />
                )}
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Sidebar Footer block */}
        <div className="p-4 border-t border-[#eaedff] flex flex-col gap-1.5" id="sidebar-meta-footer">
          <a href="#" className="flex items-center gap-3 px-4 py-2 text-sm text-[#464555] hover:text-[#111827] rounded-lg hover:bg-slate-50 transition-colors">
            <HelpCircle size={16} />
            <span>Support</span>
          </a>
          <button
            onClick={onLogout}
            className="flex items-center gap-3 px-4 py-2 text-sm text-[#464555] hover:text-red-600 rounded-lg hover:bg-red-50 transition-colors w-full text-left"
          >
            <LogOut size={16} />
            <span>Se déconnecter</span>
          </button>
          <div className="flex items-center gap-3 px-4 py-3 border-t border-slate-100 mt-2">
            <div className="h-8 w-8 rounded-full bg-[#4f46e5]/10 border border-[#3525cd] flex items-center justify-center text-[#3525cd] font-bold text-xs uppercase shrink-0">
              {userEmail.charAt(0)}
            </div>
            <div className="overflow-hidden">
              <p className="text-xs font-bold text-slate-800 leading-tight truncate">{userEmail.split("@")[0]}</p>
              <p className="text-[10px] text-slate-400 truncate">{userEmail}</p>
            </div>
          </div>
        </div>
      </aside>

      {/* 3. Main Workspace layout viewports */}
      <div className="flex-1 flex flex-col min-w-0 lg:ml-[280px]" id="main-frame-workspace">
        {/* Top bar (for Desktop style header widgets) */}
        <header className="hidden lg:flex fixed top-0 right-0 z-30 h-16 bg-white border-b border-[#eaedff] items-center justify-between px-8" style={{ left: "280px" }}>
          <div className="w-80">
            <div className="relative flex items-center bg-slate-50 border border-slate-100 rounded-xl px-3 py-1.5">
              <Search size={16} className="text-slate-400 mr-2 shrink-0" />
              <input 
                type="text" 
                placeholder="Rechercher des documents..." 
                disabled
                className="bg-transparent text-xs text-[#464555] outline-none border-none w-full cursor-not-allowed"
              />
            </div>
          </div>

          <div className="flex items-center gap-4">
            {role === "professor" ? (
              <span className="text-xs font-bold text-[#92400e] bg-[#fef3c7] border border-[#f59e0b] px-3 py-1.5 rounded-full">
                👨‍🏫 Professeur
              </span>
            ) : (
              <span className="text-xs font-bold text-[#4f46e5] bg-[#eaedff] border border-[#4f46e5] px-3 py-1.5 rounded-full">
                🔐 Administrateur
              </span>
            )}
            <div style={{ position: "relative" }}>
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-50 rounded-lg transition-colors"
              >
                <Bell size={18} />
                {unreadCount > 0 && (
                  <span
                    style={{
                      position: "absolute", top: -4, right: -4,
                      background: "#ba1a1a", color: "white",
                      borderRadius: "50%", width: 18, height: 18,
                      fontSize: 11, fontWeight: 700,
                      display: "flex", alignItems: "center", justifyContent: "center",
                    }}
                  >
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>
              <AnimatePresence>
                {notifOpen && (
                  <>
                    <div className="fixed inset-0 z-[1190]" onClick={() => setNotifOpen(false)} />
                    <NotificationPanel
                      onViewDoc={(id) => { handleViewDoc(id); }}
                      onClose={() => setNotifOpen(false)}
                    />
                  </>
                )}
              </AnimatePresence>
            </div>
            <button
              onClick={() => { setSelectedDocId(null); setActivePage("settings"); }}
              className="p-2 rounded-lg hover:bg-slate-50 transition-colors"
              style={{ color: activePage === "settings" ? "#4f46e5" : "#94a3b8" }}
            >
              <Settings size={18} />
            </button>
            <div className="h-0.5 bg-[#eaedff] w-4 rotate-90" />
            <div className="flex items-center gap-2">
              <p className="text-xs font-bold text-[#1e293b]">ENIAD·IQ Workspace</p>
              <span className="text-[9px] font-extrabold uppercase bg-emerald-100 text-[#006c49] px-2 py-0.5 rounded-full">
                Live
              </span>
            </div>
          </div>
        </header>

        {/* Sub page main container section */}
        <main className="flex-1 p-4 lg:p-8 mt-16 lg:mt-16 overflow-y-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={activePage}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              {renderPage()}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>

      {/* Floating chat widget — fixed overlay, visible on every page */}
      <ChatWidget />

    </div>
  );
}
