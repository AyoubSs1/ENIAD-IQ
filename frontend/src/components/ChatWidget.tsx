/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Send, Bot, User, AlertCircle, FileText, Sparkles, X, Minus } from "lucide-react";
import { ChatMessage } from "../types.js";
import { askChatbot } from "../services/api.js";

function AgentIcon({ size = 26 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {/* Head */}
      <rect x="4" y="6" width="16" height="12" rx="3" />
      {/* Eyes */}
      <circle cx="9" cy="11" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="15" cy="11" r="1.2" fill="currentColor" stroke="none" />
      {/* Mouth */}
      <path d="M9 14.5 Q12 16.5 15 14.5" />
      {/* Antenna */}
      <line x1="12" y1="6" x2="12" y2="3" />
      <circle cx="12" cy="2.5" r="0.8" fill="currentColor" stroke="none" />
      {/* Ears */}
      <line x1="4" y1="11" x2="2" y2="11" />
      <line x1="20" y1="11" x2="22" y2="11" />
    </svg>
  );
}

export default function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasInteracted, setHasInteracted] = useState(false);
  const [isShaking, setIsShaking] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isLoading, isOpen]);

  useEffect(() => {
    if (hasInteracted) return;

    function triggerShake() {
      setIsShaking(true);
      setTimeout(() => setIsShaking(false), 600);
    }

    const timers = [
      setTimeout(() => { if (!hasInteracted) triggerShake(); }, 5000),
      setTimeout(() => { if (!hasInteracted) triggerShake(); }, 10000),
      setTimeout(() => { if (!hasInteracted) triggerShake(); }, 15000),
    ];
    return () => timers.forEach(clearTimeout);
  }, [hasInteracted]);

  const handleButtonClick = () => {
    setHasInteracted(true);
    setIsShaking(false);
    setIsOpen(prev => !prev);
  };

  const handleSend = async () => {
    const question = input.trim();
    if (!question || isLoading) return;

    setMessages(prev => [...prev, { role: "user", content: question }]);
    setInput("");
    setIsLoading(true);
    setError(null);

    try {
      const res = await askChatbot(question);
      setMessages(prev => [...prev, { role: "assistant", content: res.answer, sources: res.sources }]);
    } catch (err: any) {
      setError(err.message || "Une erreur est survenue.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      {/* Floating panel */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            transition={{ type: "spring", stiffness: 400, damping: 30 }}
            className="fixed z-[999] flex flex-col bg-white border border-[#eaedff] shadow-[0_8px_32px_rgba(0,0,0,0.12)]
                       bottom-[92px] right-6 w-[380px] h-[520px] rounded-2xl
                       sm:bottom-[92px] sm:right-6 sm:w-[380px] sm:h-[520px] sm:rounded-2xl
                       max-sm:inset-0 max-sm:bottom-0 max-sm:right-0 max-sm:w-screen max-sm:h-screen max-sm:rounded-none"
          >
            {/* Header */}
            <div className="h-14 shrink-0 bg-[#4f46e5] rounded-t-2xl max-sm:rounded-t-none flex items-center justify-between px-4">
              <div className="flex items-center gap-2 text-white">
                <Bot size={20} />
                <span className="font-bold text-sm">Assistant IA</span>
              </div>
              <div className="flex items-center gap-1">
                <button
                  onClick={() => setIsOpen(false)}
                  title="Réduire"
                  className="p-1.5 text-white/80 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
                >
                  <Minus size={16} />
                </button>
                <button
                  onClick={() => setIsOpen(false)}
                  title="Fermer"
                  className="p-1.5 text-white/80 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
                >
                  <X size={16} />
                </button>
              </div>
            </div>

            {/* Messages */}
            <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.length === 0 && (
                <div className="h-full flex flex-col items-center justify-center text-center gap-3 text-slate-400">
                  <div className="h-12 w-12 rounded-2xl bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5]">
                    <Sparkles size={22} />
                  </div>
                  <p className="text-sm font-semibold text-slate-500">Commencez la conversation</p>
                  <p className="text-xs max-w-[240px]">
                    Exemple : « Quels sont les documents liés à la coopération internationale ? »
                  </p>
                </div>
              )}

              <AnimatePresence initial={false}>
                {messages.map((msg, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, x: msg.role === "user" ? 24 : -24 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                    className={`flex gap-2 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                  >
                    {msg.role === "assistant" && (
                      <div className="h-7 w-7 rounded-full bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5] shrink-0">
                        <Bot size={14} />
                      </div>
                    )}

                    <div className={`max-w-[80%] ${msg.role === "user" ? "order-1" : ""}`}>
                      <div
                        className={`rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
                          msg.role === "user"
                            ? "bg-[#4f46e5] text-white"
                            : "bg-[#f3f4f6] text-[#1a1c1e]"
                        }`}
                      >
                        {msg.content}
                      </div>

                      {msg.sources && msg.sources.length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {msg.sources.map((s, j) => (
                            <span
                              key={j}
                              title={`Score: ${(s.score * 100).toFixed(0)}%`}
                              className="inline-flex items-center gap-1 text-[10px] font-semibold text-[#44474f] bg-[#eaedff] px-2 py-1 rounded-full"
                            >
                              <FileText size={10} />
                              {s.filename}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {msg.role === "user" && (
                      <div className="h-7 w-7 rounded-full bg-slate-100 flex items-center justify-center text-slate-500 shrink-0">
                        <User size={14} />
                      </div>
                    )}
                  </motion.div>
                ))}
              </AnimatePresence>

              {isLoading && (
                <motion.div
                  initial={{ opacity: 0, x: -24 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.25, ease: "easeOut" }}
                  className="flex gap-2"
                >
                  <div className="h-7 w-7 rounded-full bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5] shrink-0">
                    <Bot size={14} />
                  </div>
                  <div className="rounded-2xl px-3.5 py-2.5 bg-[#f3f4f6] flex items-center gap-1.5">
                    {[0, 1, 2].map((dot) => (
                      <motion.span
                        key={dot}
                        className="h-1.5 w-1.5 rounded-full bg-[#4f46e5]"
                        animate={{ opacity: [0.3, 1, 0.3], scale: [0.8, 1, 0.8] }}
                        transition={{ duration: 1, repeat: Infinity, delay: dot * 0.2, ease: "easeInOut" }}
                      />
                    ))}
                  </div>
                </motion.div>
              )}

              {error && (
                <div className="flex items-center gap-2 text-xs text-[#ba1a1a] bg-[#ffdad6] rounded-xl px-3 py-2.5">
                  <AlertCircle size={14} className="shrink-0" />
                  {error}
                </div>
              )}
            </div>

            {/* Input bar */}
            <div className="border-t border-[#eaedff] p-3 rounded-b-2xl max-sm:rounded-b-none shrink-0">
              <div className="flex items-end gap-2">
                <textarea
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Posez votre question…"
                  rows={1}
                  className="flex-1 resize-none bg-[#faf8ff] border border-[#eaedff] rounded-xl px-3 py-2.5 text-sm text-[#1a1c1e] outline-none focus:border-[#4f46e5] transition-colors max-h-28"
                />
                <button
                  onClick={handleSend}
                  disabled={!input.trim() || isLoading}
                  className="h-10 w-10 shrink-0 flex items-center justify-center rounded-xl bg-[#4f46e5] text-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#3525cd] transition-colors"
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating button */}
      <button
        onClick={handleButtonClick}
        title="Assistant IA"
        className={`chat-float-btn ${isShaking ? "shaking" : ""} ${hasInteracted ? "interacted" : ""}
                    fixed z-[1000] bottom-6 right-6 h-[68px] w-[68px] rounded-full bg-[#4f46e5] hover:bg-[#3525cd]
                    text-white flex items-center justify-center shadow-[0_6px_16px_rgba(79,70,229,0.45)]
                    transition-colors duration-200`}
      >
        <AnimatePresence mode="wait" initial={false}>
          {isOpen ? (
            <motion.span
              key="close"
              initial={{ rotate: -90, opacity: 0 }}
              animate={{ rotate: 0, opacity: 1 }}
              exit={{ rotate: 90, opacity: 0 }}
              transition={{ duration: 0.15 }}
              className="flex items-center justify-center"
            >
              <X size={32} />
            </motion.span>
          ) : (
            <motion.span
              key="open"
              initial={{ rotate: 90, opacity: 0 }}
              animate={{ rotate: 0, opacity: 1 }}
              exit={{ rotate: -90, opacity: 0 }}
              transition={{ duration: 0.15 }}
              className="flex items-center justify-center"
            >
              <AgentIcon size={26} />
            </motion.span>
          )}
        </AnimatePresence>
      </button>

      <style>{`
        .chat-float-btn {
          position: fixed;
        }
        .chat-float-btn::before {
          content: '';
          position: absolute;
          inset: 0;
          border-radius: 50%;
          background: #4f46e5;
          animation: pulse-ring 2s ease-out infinite;
          z-index: -1;
        }
        .chat-float-btn.interacted::before {
          animation: none;
        }
        .chat-float-btn.shaking {
          animation: shake 0.6s ease-in-out;
        }
        @keyframes shake {
          0%   { transform: rotate(0deg); }
          15%  { transform: rotate(-15deg); }
          30%  { transform: rotate(15deg); }
          45%  { transform: rotate(-10deg); }
          60%  { transform: rotate(10deg); }
          75%  { transform: rotate(-5deg); }
          90%  { transform: rotate(5deg); }
          100% { transform: rotate(0deg); }
        }
        @keyframes pulse-ring {
          0%   { transform: scale(1);   opacity: 0.6; }
          100% { transform: scale(1.5); opacity: 0; }
        }
      `}</style>
    </>
  );
}
