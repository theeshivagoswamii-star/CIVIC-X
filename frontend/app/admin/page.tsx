"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle, ShieldCheck, XCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface AdminUser {
  id: string;
  full_name: string;
  email: string;
  status: string;
  roles: string[];
}

interface DuplicateItem {
  id: string;
  master_issue_code: string;
  master_title: string;
  duplicate_issue_code: string;
  duplicate_title: string;
  confidence_score: number;
  review_status: string;
}

interface AuditEntry {
  id: string;
  sequence_number: number;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  record_hash: string;
  previous_hash: string;
  created_at: string;
}

export default function AdminPortalPage() {
  const { user, loading, hasRole } = useAuth();
  const [tab, setTab] = useState<"audit" | "duplicates" | "users" | "ai">("audit");
  const [auditData, setAuditData] = useState<{
    chain_integrity: { valid: boolean; checked_records: number };
    logs: AuditEntry[];
  } | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateItem[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [aiStatus, setAiStatus] = useState<Record<string, unknown> | null>(null);
  const [msg, setMsg] = useState("");

  const loadAdmin = async () => {
    if (!user) return;
    try {
      const [aud, dups, usr, ai] = await Promise.all([
        apiFetch<{ chain_integrity: { valid: boolean; checked_records: number }; logs: AuditEntry[] }>(
          "/admin/audit-logs",
          {},
          true
        ),
        apiFetch<DuplicateItem[]>("/admin/duplicates", {}, true),
        apiFetch<AdminUser[]>("/admin/users", {}, true),
        apiFetch<Record<string, unknown>>("/ai/status"),
      ]);
      setAuditData(aud);
      setDuplicates(dups);
      setUsers(usr);
      setAiStatus(ai);
    } catch {
      // handled cleanly
    }
  };

  useEffect(() => {
    if (user && hasRole("super_admin", "municipal_admin")) {
      loadAdmin();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const reviewDuplicate = async (id: string, decision: "confirmed" | "rejected") => {
    await apiFetch(`/admin/duplicates/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    }, true);
    setMsg(`Duplicate candidate marked ${decision}.`);
    loadAdmin();
  };

  if (loading) return <div className="max-w-7xl mx-auto p-8 text-sm">Loading admin console...</div>;

  if (!user || !hasRole("super_admin", "municipal_admin")) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-bold">Administration &amp; Transparency Ledger</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Restricted to Super Administrators and Municipal Administrators.
        </p>
        <Link href="/login" className="inline-block px-5 py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
          Sign In as Administrator
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">CIVIC-X Administration &amp; Transparency Console</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Tamper-evident hash-chained audit ledger, duplicate issue review queue, RBAC directory, and AI configuration.
        </p>
      </div>

      {msg && <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-teal-800 text-xs">{msg}</div>}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
        {[
          { id: "audit", label: "Civic Transparency Ledger" },
          { id: "duplicates", label: `Duplicate Review Queue (${duplicates.length})` },
          { id: "users", label: `User & Role Directory (${users.length})` },
          { id: "ai", label: "AI Configuration" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id as typeof tab)}
            className={`px-3.5 py-1.5 rounded-lg text-sm font-medium ${
              tab === t.id
                ? "bg-[#10243A] text-white"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "audit" && auditData && (
        <div className="civic-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <ShieldCheck className={`w-5 h-5 ${auditData.chain_integrity.valid ? "text-[#0D9488]" : "text-red-600"}`} />
              <span>
                Cryptographic Hash Chain:{" "}
                {auditData.chain_integrity.valid ? "VERIFIED INTACT" : "INTEGRITY FAILURE"} (
                {auditData.chain_integrity.checked_records} append-only records)
              </span>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-700 uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Seq</th>
                  <th className="py-2 px-3">Action</th>
                  <th className="py-2 px-3">Actor Role</th>
                  <th className="py-2 px-3">Entity</th>
                  <th className="py-2 px-3">Record Hash (SHA-256)</th>
                  <th className="py-2 px-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                {auditData.logs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2 pr-3">#{log.sequence_number}</td>
                    <td className="py-2 px-3 font-sans font-semibold">{log.action}</td>
                    <td className="py-2 px-3">{log.actor_role}</td>
                    <td className="py-2 px-3">{log.entity_type}</td>
                    <td className="py-2 px-3 text-slate-500">{log.record_hash.slice(0, 18)}...</td>
                    <td className="py-2 px-3 font-sans">{new Date(log.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "duplicates" && (
        <div className="space-y-3">
          {duplicates.map((d) => (
            <div key={d.id} className="civic-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-4 text-xs">
              <div className="space-y-1">
                <div className="font-semibold text-sm">
                  {d.duplicate_issue_code} &rarr; Master {d.master_issue_code} ({Math.round(d.confidence_score * 100)}% match)
                </div>
                <div className="text-slate-600 dark:text-slate-400">
                  Duplicate: &ldquo;{d.duplicate_title}&rdquo; | Master: &ldquo;{d.master_title}&rdquo;
                </div>
                <div>Status: <strong className="uppercase">{d.review_status}</strong></div>
              </div>
              {d.review_status === "pending_review" && (
                <div className="flex gap-2">
                  <button
                    onClick={() => reviewDuplicate(d.id, "confirmed")}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-[#0D9488] text-white font-semibold"
                  >
                    <CheckCircle className="w-3.5 h-3.5" /> Merge to Master
                  </button>
                  <button
                    onClick={() => reviewDuplicate(d.id, "rejected")}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-slate-200 dark:bg-slate-700 font-semibold"
                  >
                    <XCircle className="w-3.5 h-3.5" /> Keep Separate
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "users" && (
        <div className="civic-card p-5 overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-700 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 px-3">Email</th>
                <th className="py-2 px-3">Roles</th>
                <th className="py-2 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                  <td className="py-2.5 px-3 font-mono">{u.email}</td>
                  <td className="py-2.5 px-3">{u.roles.join(", ")}</td>
                  <td className="py-2.5 px-3 uppercase">{u.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "ai" && aiStatus && (
        <div className="civic-card p-5 space-y-3 text-sm">
          <h2 className="font-semibold text-base">AI Civic Intelligence Engine Status</h2>
          <pre className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900 text-xs overflow-x-auto font-mono">
            {JSON.stringify(aiStatus, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

