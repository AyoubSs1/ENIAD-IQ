/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from "react";
import {
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  Loader2,
} from "lucide-react";
import { UserRole } from "../types.js";
import { login } from "../services/api.js";

interface LoginProps {
  onLogin: (email: string) => void;
}

export default function Login({ onLogin }: LoginProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("professor");
  const [showPassword, setShowPassword] = useState(false);
  const [remember, setRemember] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password.trim()) {
      setError("Veuillez remplir tous les champs.");
      return;
    }

    setIsLoading(true);
    try {
      const user = await login(email, password, role);

      if (remember) {
        localStorage.setItem("doc_session", email);
        localStorage.setItem("auth_user", JSON.stringify(user));
      } else {
        sessionStorage.setItem("doc_session", email);
        sessionStorage.setItem("auth_user", JSON.stringify(user));
      }
      onLogin(email);
    } catch (err: any) {
      setError(err.message || "Identifiants incorrects. Réessayez.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 overflow-x-hidden bg-[#faf8ff] relative">
      {/* Background orbs */}
      <div
        className="fixed top-0 right-0 w-[600px] h-[600px] -z-10 translate-x-1/4 -translate-y-1/4 pointer-events-none"
        style={{
          background: "radial-gradient(circle, rgba(79,70,229,0.08) 0%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />
      <div
        className="fixed bottom-0 left-0 w-[500px] h-[500px] -z-10 -translate-x-1/4 translate-y-1/4 pointer-events-none"
        style={{
          background: "radial-gradient(circle, rgba(16,185,129,0.05) 0%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Branding header */}
      <header style={{ textAlign: "center", marginBottom: "24px" }}>
        <img
          src="/logo.png"
          alt="ENIAD·IQ"
          style={{ width: "80px", height: "80px", objectFit: "contain", margin: "0 auto" }}
        />
        <h1 style={{ fontSize: "24px", fontWeight: 700, color: "#131b2e", marginTop: "12px" }}>
          ENIAD<span style={{ color: "#4f46e5" }}>·IQ</span>
        </h1>
        <p style={{ color: "#777587", fontSize: "14px" }}>
          Intelligence Documentaire
        </p>
      </header>

      {/* Login card */}
      <main className="w-full max-w-[420px] bg-white border border-[#e2e8f0] rounded-2xl p-10 shadow-xl">
        <div className="mb-6">
          <h2 className="text-[#1a1c1e] text-[22px] font-bold">Connexion</h2>
          <p className="text-[#44474f] text-sm mt-1">Accédez à votre espace document</p>
        </div>

        <form className="space-y-5" onSubmit={handleSubmit}>
          {/* Email */}
          <div className="space-y-1.5">
            <label className="text-[#1a1c1e] text-sm font-semibold tracking-wide" htmlFor="email">
              Adresse email
            </label>
            <div className="relative group">
              <Mail
                size={18}
                className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#74777f] group-focus-within:text-[#4f46e5] transition-colors"
              />
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="votre@email.com"
                className="w-full bg-white border border-[#d1d5db] rounded-lg pl-10 pr-4 py-2.5 text-[#1a1c1e] text-sm placeholder:text-[#9ca3af] focus:border-[#4f46e5] focus:ring-2 focus:ring-[#4f46e5]/10 outline-none transition-all"
              />
            </div>
          </div>

          {/* Password */}
          <div className="space-y-1.5">
            <label className="text-[#1a1c1e] text-sm font-semibold tracking-wide" htmlFor="password">
              Mot de passe
            </label>
            <div className="relative group">
              <Lock
                size={18}
                className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#74777f] group-focus-within:text-[#4f46e5] transition-colors"
              />
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-white border border-[#d1d5db] rounded-lg pl-10 pr-11 py-2.5 text-[#1a1c1e] text-sm placeholder:text-[#9ca3af] focus:border-[#4f46e5] focus:ring-2 focus:ring-[#4f46e5]/10 outline-none transition-all"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#74777f] hover:text-[#1a1c1e] transition-colors"
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {/* Role selector */}
          <div className="space-y-1.5">
            <span className="text-[#1a1c1e] text-sm font-semibold tracking-wide">Je suis :</span>
            <div className="grid grid-cols-2 gap-2">
              {([
                { value: "admin", label: "Administrateur" },
                { value: "professor", label: "Professeur" },
              ] as { value: UserRole; label: string }[]).map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setRole(opt.value)}
                  className={`flex items-center justify-center gap-2 rounded-lg border px-3 py-2.5 text-sm font-semibold transition-all ${
                    role === opt.value
                      ? "bg-[#eaedff] border-[#4f46e5] text-[#4f46e5]"
                      : "bg-white border-[#d1d5db] text-[#44474f]"
                  }`}
                >
                  <span
                    className={`h-3.5 w-3.5 rounded-full border flex items-center justify-center ${
                      role === opt.value ? "border-[#4f46e5]" : "border-[#d1d5db]"
                    }`}
                  >
                    {role === opt.value && <span className="h-1.5 w-1.5 rounded-full bg-[#4f46e5]" />}
                  </span>
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Remember & Forgot */}
          <div className="flex items-center justify-between">
            <label className="flex items-center gap-2 cursor-pointer group">
              <div className="relative flex items-center">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="peer appearance-none w-4 h-4 border border-[#c4c6cf] rounded bg-white checked:bg-[#4f46e5] checked:border-[#4f46e5] transition-all"
                />
                <span className="absolute text-[10px] text-white opacity-0 peer-checked:opacity-100 pointer-events-none left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 font-bold">
                  ✓
                </span>
              </div>
              <span className="text-[#44474f] text-sm group-hover:text-[#1a1c1e] transition-colors">
                Se souvenir de moi
              </span>
            </label>
            <a href="#" className="text-[#4f46e5] text-sm font-semibold hover:underline underline-offset-4">
              Mot de passe oublié ?
            </a>
          </div>

          {/* Error message */}
          {error && (
            <div className="bg-[#ffdad6] text-[#ba1a1a] text-sm px-4 py-2.5 rounded-lg font-medium">
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={isLoading}
            className="w-full bg-[#4f46e5] hover:bg-[#4f46e5]/90 disabled:opacity-70 text-white text-sm font-semibold h-12 rounded-lg flex items-center justify-center gap-2 transition-all duration-300 shadow-md shadow-[#4f46e5]/20 active:scale-[0.98]"
          >
            {isLoading ? (
              <>
                <Loader2 size={16} className="animate-spin" />
                <span>Connexion en cours…</span>
              </>
            ) : (
              <>
                <span>Se connecter</span>
                <ArrowRight size={16} />
              </>
            )}
          </button>
        </form>

        {/* Divider */}
        <div className="mt-6">
          <div className="relative flex items-center justify-center py-4">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-[#c4c6cf]" />
            </div>
            <span className="relative bg-white px-4 text-[#44474f] text-xs">ou</span>
          </div>
          <p className="text-center text-sm text-[#44474f] mt-1">
            Pas encore de compte?{" "}
            <a href="#" className="text-[#4f46e5] font-bold hover:underline underline-offset-4">
              Créer un compte
            </a>
          </p>
        </div>

        {/* Security footer */}
        <div className="mt-8 pt-5 border-t border-[#c4c6cf]/30 flex items-center justify-center gap-1.5 opacity-60">
          <ShieldCheck size={13} />
          <span className="text-[11px] uppercase tracking-wider text-[#1a1c1e] font-medium">
            Connexion sécurisée — ENIAD Berkane 2026
          </span>
        </div>
      </main>

      {/* Demo hint */}
      <p className="mt-4 text-xs text-[#74777f] text-center">
        Démo : admin@eniad.ma / admin2026 (Administrateur) — prof@eniad.ma / prof2026 (Professeur)
      </p>
    </div>
  );
}
