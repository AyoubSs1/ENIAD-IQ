/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from "react";
import { LogOut, Moon, Sun, Database, Info } from "lucide-react";
import { UserRole } from "../types.js";
import { getCurrentUser, logout, fetchStats } from "../services/api.js";
import { useNotifications } from "../context/NotificationContext.js";

interface SettingsProps {
  role: UserRole;
}

function Toggle({ on, onClick }: { on: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="relative h-5 w-9 shrink-0"
      style={{ background: on ? "#4f46e5" : "#c7c4d8", borderRadius: "9999px", transition: "0.2s ease" }}
    >
      <span
        className="absolute top-0.5 h-4 w-4 rounded-full"
        style={{ background: "#ffffff", left: on ? "18px" : "2px", transition: "0.2s ease" }}
      />
    </button>
  );
}

function SectionCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section style={{ background: "#ffffff", border: "1px solid #c7c4d8", borderRadius: "16px", padding: "24px" }}>
      <h2
        style={{
          fontFamily: "Inter",
          fontSize: 20,
          fontWeight: 600,
          color: "#131b2e",
          borderBottom: "1px solid #eaedff",
          paddingBottom: "12px",
          marginBottom: "16px",
        }}
      >
        {title}
      </h2>
      {children}
    </section>
  );
}

function Row({ children, last = false }: { children: React.ReactNode; last?: boolean }) {
  return (
    <div
      className="flex items-center justify-between"
      style={{ padding: "12px 0", borderBottom: last ? "none" : "1px solid #eaedff" }}
    >
      {children}
    </div>
  );
}

export default function Settings({ role }: SettingsProps) {
  const user = getCurrentUser();
  const { notificationsEnabled, setNotificationsEnabled } = useNotifications();

  const [darkMode, setDarkMode] = useState(() => localStorage.getItem("theme") === "dark");
  const [showConfidence, setShowConfidence] = useState(
    () => localStorage.getItem("show_confidence_scores") !== "false"
  );
  const [language, setLanguage] = useState(() => localStorage.getItem("ui_language") || "fr");
  const [reindexMsg, setReindexMsg] = useState<string | null>(null);
  const [stats, setStats] = useState<{ total: number; done: number } | null>(null);

  const toggleDarkMode = () => {
    const next = !darkMode;
    setDarkMode(next);
    if (next) {
      document.documentElement.setAttribute("data-mode", "dark");
    } else {
      document.documentElement.removeAttribute("data-mode");
    }
    localStorage.setItem("theme", next ? "dark" : "light");
  };

  const toggleNotifs = () => {
    setNotificationsEnabled(!notificationsEnabled);
  };

  const toggleConfidence = () => {
    const next = !showConfidence;
    setShowConfidence(next);
    localStorage.setItem("show_confidence_scores", String(next));
  };

  const handleLanguageChange = (value: string) => {
    setLanguage(value);
    localStorage.setItem("ui_language", value);
  };

  const handleReindex = () => {
    setReindexMsg("Lancez : python scripts/reindex_chroma.py (depuis backend/)");
  };

  React.useEffect(() => {
    if (role === "admin") {
      fetchStats().then((s) => setStats({ total: s.total, done: s.done })).catch(() => {});
    }
  }, [role]);

  const labelStyle: React.CSSProperties = { fontFamily: "Inter", fontSize: 14, fontWeight: 500, color: "#131b2e" };
  const sublabelStyle: React.CSSProperties = { fontFamily: "Inter", fontSize: 12, fontWeight: 400, color: "#777587" };
  const valueStyle: React.CSSProperties = { fontFamily: "Inter", fontSize: 14, fontWeight: 400, color: "#464555" };
  const stackBadgeStyle: React.CSSProperties = {
    background: "#eaedff",
    color: "#4f46e5",
    borderRadius: "9999px",
    padding: "3px 10px",
    fontSize: 12,
    fontWeight: 600,
  };

  return (
    <div
      className="space-y-6 mx-auto"
      style={{ background: "#faf8ff", maxWidth: "800px", padding: "32px 16px" }}
      id="settings-container"
    >
      <header className="space-y-1">
        <h1 style={{ fontFamily: "Inter", fontSize: 30, fontWeight: 600, color: "#131b2e" }}>Paramètres</h1>
        <p style={{ fontFamily: "Inter", fontSize: 16, fontWeight: 400, color: "#464555" }}>
          Gérez les préférences de votre compte
        </p>
      </header>

      {/* Section 1 — Mon compte */}
      <SectionCard title="Mon compte">
        <Row>
          <span style={sublabelStyle}>Email</span>
          <span style={valueStyle}>{user?.email || "—"}</span>
        </Row>
        <Row>
          <span style={sublabelStyle}>Rôle</span>
          {role === "admin" ? (
            <span style={{ background: "#eaedff", color: "#4f46e5", borderRadius: "9999px", padding: "4px 12px", fontSize: 12, fontWeight: 600 }}>
              🔐 Administrateur
            </span>
          ) : (
            <span style={{ background: "#ffddb8", color: "#684000", borderRadius: "9999px", padding: "4px 12px", fontSize: 12, fontWeight: 600 }}>
              👨‍🏫 Professeur
            </span>
          )}
        </Row>
        <div style={{ paddingTop: "16px" }}>
          <button
            onClick={logout}
            className="flex items-center gap-2 transition-colors"
            style={{
              background: "#ffdad6",
              color: "#ba1a1a",
              border: "1px solid #ba1a1a",
              borderRadius: "8px",
              padding: "8px 20px",
              fontFamily: "Inter",
              fontSize: 14,
              fontWeight: 500,
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = "#ba1a1a";
              e.currentTarget.style.color = "#ffffff";
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = "#ffdad6";
              e.currentTarget.style.color = "#ba1a1a";
            }}
          >
            <LogOut size={15} />
            Se déconnecter
          </button>
        </div>
      </SectionCard>

      {/* Section 2 — Préférences d'affichage */}
      <SectionCard title="Préférences d'affichage">
        <Row>
          <div className="flex items-center gap-2.5">
            {darkMode ? <Moon size={16} style={{ color: "#4f46e5" }} /> : <Sun size={16} style={{ color: "#777587" }} />}
            <div>
              <p style={labelStyle}>Mode sombre</p>
              <p style={sublabelStyle}>Activer l'interface sombre</p>
            </div>
          </div>
          <Toggle on={darkMode} onClick={toggleDarkMode} />
        </Row>

        <Row>
          <div>
            <p style={labelStyle}>Notifications</p>
            <p style={sublabelStyle}>Recevoir une notification après chaque document traité</p>
          </div>
          <Toggle on={notificationsEnabled} onClick={toggleNotifs} />
        </Row>

        <Row>
          <p style={labelStyle}>Afficher les scores de confiance</p>
          <Toggle on={showConfidence} onClick={toggleConfidence} />
        </Row>

        <Row last>
          <p style={labelStyle}>Langue de l'interface</p>
          <select
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            className="cursor-pointer outline-none"
            style={{
              background: "#ffffff",
              border: "1px solid #c7c4d8",
              borderRadius: "8px",
              padding: "8px 12px",
              fontFamily: "Inter",
              fontSize: 14,
              fontWeight: 500,
              color: "#131b2e",
            }}
          >
            <option value="fr">Français</option>
            <option value="en">English</option>
          </select>
        </Row>
      </SectionCard>

      {/* Section 3 — À propos */}
      <SectionCard title="À propos">
        <div className="flex items-center gap-2 mb-3">
          <Info size={15} style={{ color: "#4f46e5" }} />
        </div>
        <div className="space-y-2.5">
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Nom :</span> ENIAD·IQ</p>
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Version :</span> 1.0.0</p>
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Backend :</span> FastAPI + SQLite + ChromaDB</p>
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Frontend :</span> React 19 + TypeScript + Tailwind CSS</p>
          <div className="flex flex-wrap items-center gap-2">
            <span style={{ fontWeight: 600, color: "#131b2e", fontSize: 14 }}>Modèles IA :</span>
            <span style={stackBadgeStyle}>SVM 99.9%</span>
            <span style={stackBadgeStyle}>mT5</span>
            <span style={stackBadgeStyle}>Llama 3.3 70B</span>
          </div>
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Encadrant :</span> Prof. Redouane LHIADI</p>
          <p style={valueStyle}><span style={{ fontWeight: 600, color: "#131b2e" }}>Équipe :</span> AMZIL · SOUSSI · Bassor · SEBBANI</p>
          <p style={{ ...sublabelStyle, paddingTop: "4px" }}>ENIAD Berkane 2025-2026</p>
        </div>
      </SectionCard>

      {/* Section 4 — Données (Admin only) */}
      {role === "admin" && (
        <SectionCard title="Données">
          <div className="flex items-center gap-2 mb-3">
            <Database size={15} style={{ color: "#4f46e5" }} />
          </div>
          {stats && (
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div style={{ background: "#faf8ff", border: "1px solid #eaedff", borderRadius: "8px", padding: "12px" }}>
                <p style={sublabelStyle}>Documents totaux</p>
                <p style={{ fontSize: 18, fontWeight: 600, color: "#131b2e" }}>{stats.total}</p>
              </div>
              <div style={{ background: "#faf8ff", border: "1px solid #eaedff", borderRadius: "8px", padding: "12px" }}>
                <p style={sublabelStyle}>Traités</p>
                <p style={{ fontSize: 18, fontWeight: 600, color: "#131b2e" }}>{stats.done}</p>
              </div>
            </div>
          )}
          <button
            onClick={handleReindex}
            className="transition-colors"
            style={{
              background: "#eaedff",
              color: "#4f46e5",
              borderRadius: "8px",
              padding: "8px 20px",
              fontFamily: "Inter",
              fontSize: 14,
              fontWeight: 500,
            }}
          >
            Réindexer ChromaDB
          </button>
          {reindexMsg && (
            <p
              className="font-mono mt-3"
              style={{ background: "#faf8ff", border: "1px solid #eaedff", borderRadius: "8px", padding: "12px", fontSize: 12, color: "#464555" }}
            >
              {reindexMsg}
            </p>
          )}
        </SectionCard>
      )}
    </div>
  );
}
