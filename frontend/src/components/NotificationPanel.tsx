/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from "react";
import { motion } from "motion/react";
import { Bell, CheckCircle2, XCircle, Info } from "lucide-react";
import { useNotifications } from "../context/NotificationContext.js";
import { timeAgo } from "../utils/time.js";

interface NotificationPanelProps {
  onViewDoc: (id: string) => void;
  onClose: () => void;
}

export default function NotificationPanel({ onViewDoc, onClose }: NotificationPanelProps) {
  const { notifications, unreadCount, markAsRead, markAllAsRead, clearAll } = useNotifications();

  const handleItemClick = (id: string, docId?: number) => {
    markAsRead(id);
    if (docId != null) {
      onViewDoc(String(docId));
      onClose();
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.18, ease: "easeOut" }}
      className="fixed top-16 right-8 z-[1200] w-[380px] max-h-[480px] flex flex-col overflow-hidden"
      style={{
        background: "#ffffff",
        border: "1px solid #c7c4d8",
        borderRadius: "16px",
        boxShadow: "0 8px 24px rgba(19,27,46,0.08), 0 2px 6px rgba(19,27,46,0.04)",
      }}
    >
      {/* Header */}
      <div
        className="flex items-center justify-between shrink-0"
        style={{ background: "#faf8ff", borderBottom: "1px solid #eaedff", padding: "16px 20px" }}
      >
        <div className="flex items-center gap-2">
          <span style={{ fontFamily: "Inter", fontSize: 16, fontWeight: 600, color: "#131b2e" }}>
            Notifications
          </span>
          {unreadCount > 0 && (
            <span
              style={{
                background: "#4f46e5",
                color: "#ffffff",
                borderRadius: "9999px",
                padding: "2px 8px",
                fontSize: 12,
                fontWeight: 600,
              }}
            >
              {unreadCount}
            </span>
          )}
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={markAllAsRead}
            className="hover:underline"
            style={{ color: "#4f46e5", fontSize: 13, background: "none" }}
          >
            Tout marquer
          </button>
          <button
            onClick={clearAll}
            className="hover:underline"
            style={{ color: "#ba1a1a", fontSize: 13, background: "none" }}
          >
            Effacer tout
          </button>
        </div>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto">
        {notifications.length === 0 ? (
          <div
            className="flex flex-col items-center justify-center gap-2 text-center"
            style={{ padding: "32px", color: "#777587" }}
          >
            <Bell size={28} style={{ color: "#777587" }} />
            <p style={{ fontSize: 14, color: "#777587" }}>Aucune notification</p>
          </div>
        ) : (
          notifications.map((n) => {
            const Icon = n.type === "success" ? CheckCircle2 : n.type === "error" ? XCircle : Info;
            const iconBg = n.type === "success" ? "#6cf8bb" : n.type === "error" ? "#ffdad6" : "#eaedff";
            const iconColor = n.type === "success" ? "#006c49" : n.type === "error" ? "#ba1a1a" : "#4f46e5";
            return (
              <button
                key={n.id}
                onClick={() => handleItemClick(n.id, n.doc_id)}
                className="w-full text-left transition-colors"
                style={{
                  background: n.read ? "#ffffff" : "#f2f3ff",
                  borderLeft: n.read ? "3px solid transparent" : "3px solid #4f46e5",
                  borderBottom: "1px solid #eaedff",
                  padding: "14px 16px",
                }}
              >
                <div className="flex items-start gap-2.5">
                  <span
                    className="shrink-0 flex items-center justify-center"
                    style={{ background: iconBg, color: iconColor, borderRadius: "9999px", width: 32, height: 32 }}
                  >
                    <Icon size={16} />
                  </span>
                  <div className="flex-1 min-w-0">
                    <p style={{ fontFamily: "Inter", fontSize: 14, fontWeight: 600, color: "#131b2e" }}>
                      {n.title}
                    </p>
                    <p style={{ fontFamily: "Inter", fontSize: 13, fontWeight: 400, color: "#464555" }}>
                      {n.message}
                    </p>
                    <div className="flex items-center gap-2 mt-1.5">
                      {n.doc_type && (
                        <span
                          style={{
                            background: "#eaedff",
                            color: "#4f46e5",
                            borderRadius: "9999px",
                            padding: "2px 10px",
                            fontSize: 11,
                            fontWeight: 600,
                          }}
                        >
                          {n.doc_type}
                        </span>
                      )}
                      <span style={{ fontFamily: "Inter", fontSize: 12, fontWeight: 400, color: "#777587" }}>
                        {timeAgo(n.timestamp)}
                      </span>
                    </div>
                  </div>
                </div>
              </button>
            );
          })
        )}
      </div>
    </motion.div>
  );
}
