"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const DEMO_ACCOUNTS = [
  { label: "Citizen", email: "citizen@civicx.org", route: "/citizen" },
  { label: "Department Officer", email: "officer@civicx.org", route: "/government" },
  { label: "Field Worker", email: "worker@civicx.org", route: "/government" },
  { label: "Municipal Admin", email: "municipal@civicx.org", route: "/government" },
  { label: "NGO Observer", email: "ngo@civicx.org", route: "/observatory" },
  { label: "Researcher", email: "researcher@civicx.org", route: "/sdg" },
  { label: "Super Admin", email: "admin@civicx.org", route: "/admin" },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [lang, setLang] = useState("en");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") {
        const u = await login(email, password);
        if (u.roles.includes("super_admin")) router.push("/admin");
        else if (u.roles.some((r) => ["department_officer", "field_worker", "municipal_admin"].includes(r)))
          router.push("/government");
        else router.push("/citizen");
      } else {
        await register({ full_name: fullName, email, phone: phone || undefined, password, preferred_language: lang });
        router.push("/citizen");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  const quickLogin = async (demoEmail: string, route: string) => {
    setError("");
    setBusy(true);
    try {
      await login(demoEmail, "CivicX@2026");
      router.push(route);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-12 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
      <div className="lg:col-span-7 civic-card p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-700 pb-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-[#2563EB]" />
            <h1 className="text-xl font-bold">
              {mode === "login" ? "Sign in to CIVIC-X" : "Create Citizen Account"}
            </h1>
          </div>
          <div className="flex rounded-lg bg-slate-100 dark:bg-slate-800 p-1 text-xs font-medium">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`px-3 py-1 rounded-md ${mode === "login" ? "bg-white dark:bg-[#10243A] shadow" : ""}`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`px-3 py-1 rounded-md ${mode === "register" ? "bg-white dark:bg-[#10243A] shadow" : ""}`}
            >
              Register
            </button>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label className="block text-xs font-medium mb-1">Full Name</label>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                  placeholder="Aarav Sharma"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium mb-1">Phone (Optional, Kept Private)</label>
                  <input
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                    placeholder="+91 98XXXXXXXX"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium mb-1">Preferred Language</label>
                  <select
                    value={lang}
                    onChange={(e) => setLang(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A] text-sm"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi / Hinglish</option>
                    <option value="ta">Tamil</option>
                    <option value="bn">Bengali</option>
                  </select>
                </div>
              </div>
            </>
          )}

          <div>
            <label className="block text-xs font-medium mb-1">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              placeholder="you@example.org"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              placeholder="Minimum 8 characters"
            />
          </div>

          <button
            disabled={busy}
            type="submit"
            className="w-full py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white font-semibold text-sm disabled:opacity-50"
          >
            {busy ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Account (DPDPA Consent)"}
          </button>
        </form>
      </div>

      {/* Role Demo Accounts */}
      <div className="lg:col-span-5 civic-card p-6 space-y-4">
        <div>
          <h2 className="font-semibold text-base">Pilot Role Access (RBAC Verification)</h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
            Sign in directly to any of the 7 seeded institutional roles (password: <code className="font-mono">CivicX@2026</code>) to test server-enforced portals.
          </p>
        </div>
        <div className="space-y-2">
          {DEMO_ACCOUNTS.map((acc) => (
            <button
              key={acc.email}
              disabled={busy}
              onClick={() => quickLogin(acc.email, acc.route)}
              className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:border-[#2563EB] text-left transition-colors"
            >
              <div>
                <div className="text-sm font-medium">{acc.label}</div>
                <div className="text-[11px] text-slate-500 font-mono">{acc.email}</div>
              </div>
              <span className="text-xs font-semibold text-[#2563EB]">Sign in &rarr;</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

