/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Send, Bot, User, Loader2, AlertCircle, FileText, Sparkles } from "lucide-react";
import { ChatMessage } from "../types.js";
import { askChatbot } from "../services/api.js";

export default function Chatbot() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isLoading]);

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
    <div className="max-w-4xl mx-auto h-[calc(100vh-8rem)] flex flex-col">
      <div className="space-y-1 mb-4">
        <h1 className="text-3xl font-bold text-[#131b2e] font-sans">Assistant Documentaire</h1>
        <p className="text-sm text-[#464555]">
          Posez une question — l'assistant cherche dans vos documents indexés et répond avec Groq (Llama 3.3).
        </p>
      </div>

      <div className="flex-1 flex flex-col bg-white rounded-3xl border border-[#eaedff] card-shadow overflow-hidden">
        {/* Messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-5">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center gap-3 text-slate-400">
              <div className="h-14 w-14 rounded-2xl bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5]">
                <Sparkles size={26} />
              </div>
              <p className="text-sm font-semibold text-slate-500">Commencez la conversation</p>
              <p className="text-xs max-w-xs">
                Exemple : « Quels sont les documents liés à la coopération internationale ? »
              </p>
            </div>
          )}

          <AnimatePresence initial={false}>
            {messages.map((msg, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "assistant" && (
                  <div className="h-8 w-8 rounded-full bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5] shrink-0">
                    <Bot size={16} />
                  </div>
                )}

                <div className={`max-w-[75%] ${msg.role === "user" ? "order-1" : ""}`}>
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                      msg.role === "user"
                        ? "bg-[#4f46e5] text-white"
                        : "bg-[#faf8ff] text-[#1a1c1e] border border-[#eaedff]"
                    }`}
                  >
                    {msg.content}
                  </div>

                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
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
                  <div className="h-8 w-8 rounded-full bg-slate-100 flex items-center justify-center text-slate-500 shrink-0">
                    <User size={16} />
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>

          {isLoading && (
            <div className="flex gap-3">
              <div className="h-8 w-8 rounded-full bg-[#4f46e5]/10 flex items-center justify-center text-[#4f46e5] shrink-0">
                <Bot size={16} />
              </div>
              <div className="rounded-2xl px-4 py-3 bg-[#faf8ff] border border-[#eaedff] flex items-center gap-2 text-sm text-slate-400">
                <Loader2 size={14} className="animate-spin" />
                Recherche en cours…
              </div>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 text-sm text-[#ba1a1a] bg-[#ffdad6] rounded-xl px-4 py-3">
              <AlertCircle size={16} className="shrink-0" />
              {error}
            </div>
          )}
        </div>

        {/* Input bar */}
        <div className="border-t border-[#eaedff] p-4">
          <div className="flex items-end gap-2">
            <textarea
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Posez votre question…"
              rows={1}
              className="flex-1 resize-none bg-[#faf8ff] border border-[#eaedff] rounded-xl px-4 py-3 text-sm text-[#1a1c1e] outline-none focus:border-[#4f46e5] transition-colors max-h-32"
            />
            <button
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              className="h-11 w-11 shrink-0 flex items-center justify-center rounded-xl bg-[#4f46e5] text-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#3525cd] transition-colors"
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
