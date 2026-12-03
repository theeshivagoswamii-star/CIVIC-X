"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, CheckCircle2, PlusCircle, ThumbsUp, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Issue } from "@/types/civicx";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";

interface NotificationItem {
  id: string;
  issue_id?: string | null;
  title: string;
  message: string;
  type: string;
  read_at?: string | null;
  created_at: string;
}

export default function CitizenDashboardPage() {
  const { user, loading, logout } = useAuth();
  const [myIssues, setMyIssues] = useState<Issue[]>([]);
  const [communityIssues, setCommunityIssues] = useState<Issue[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [tab, setTab] = useState<"mine" | "community" | "notifications" | "settings">("mine");
  const [feedbackMsg, setFeedbackMsg] = useState("");

  const loadData = async () => {
    if (!user) return;
    try {
      const [mineRes, commRes, notifRes] = await Promise.all([
        apiFetch<{ items: Issue[] }>("/issues?mine=true&page=1&page_size=50", {}, true),
        apiFetch<{ items: Issue[] }>("/issues?page=1&page_size=20"),
        apiFetch<NotificationItem[]>("/notifications", {}, true),
      ]);
      setMyIssues(mineRes.items);
      setCommunityIssues(commRes.items);
      setNotifications(notifRes);
    } catch {
      // handled cleanly
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleSupport = async (issueId: string) => {
    try {
      const res = await apiFetch<{ supporter_count: number }>(
        `/issues/${issueId}/support`,
        { method: "POST", body: JSON.stringify({ follow: true, support: true }) },
        true
      );
      setCommunityIssues((prev) =>
        prev.map((i) => (i.id === issueId ? { ...i, supporter_count: res.supporter_count } : i))
      );
    } catch (err) {
      setFeedbackMsg(err instanceof Error ? err.message : "Could not support issue");
    }
  };

  const handleQuickVerify = async (issueId: string) => {
    try {
      await apiFetch(`/issues/${issueId}/verify`, {
        method: "POST",
        body: JSON.stringify({ feedback: "Verified via Citizen Dashboard" }),
      });
      setFeedbackMsg("Resolution verified and recorded on ledger.");
      loadData();
    } catch (err) {
      setFeedbackMsg(err instanceof Error ? err.message : "Verification error");
    }
  };

  const markNotifRead = async (id: string) => {
    await apiFetch(`/notifications/${id}/read`, { method: "POST" }, true);
    loadData();
  };

  const handleDeleteAccount = async () => {
    if (!confirm("Are you sure you want to anonymize and delete your account under DPDPA 2023?")) return;
    await apiFetch("/auth/me", { method: "DELETE" }, true);
    await logout();
  };

  if (loading) return <div className="max-w-7xl mx-auto p-8 text-sm">Loading citizen workspace...</div>;

  if (!user) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-bold">Citizen Portal</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Sign in to report civic issues, track resolution verification, and support community reports.
        </p>
        <Link href="/login" className="inline-block px-5 py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
          Sign In / Register
        </Link>
      </div>
    );
  }

  const pendingVerification = myIssues.filter((i) => i.status === "AWAITING_CITIZEN_VERIFICATION");
  const unreadCount = notifications.filter((n) => !n.read_at).length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome, {user.full_name}</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Track your civic submissions, verify departmental resolutions, and support community priorities.
          </p>
        </div>
        <Link
          href="/citizen/report"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#0D9488] hover:bg-[#0f766e] text-white text-sm font-semibold"
        >
          <PlusCircle className="w-4 h-4" /> Report New Issue
        </Link>
      </div>

      {feedbackMsg && (
        <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-teal-800 text-xs">{feedbackMsg}</div>
      )}

      {/* Action Alert for Pending Verifications */}
      {pendingVerification.length > 0 && (
        <div className="p-4 rounded-xl border border-amber-300 bg-amber-50 dark:bg-amber-950/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="text-sm">
            <strong className="text-amber-900 dark:text-amber-200">
              {pendingVerification.length} issue(s) await your resolution verification:
            </strong>{" "}
            <span className="text-amber-800 dark:text-amber-300">{pendingVerification[0].title}</span>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => handleQuickVerify(pendingVerification[0].id)}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#0D9488] text-white text-xs font-semibold"
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> Confirm Resolved
            </button>
            <Link
              href={`/issues/${pendingVerification[0].id}`}
              className="px-3 py-1.5 rounded-lg border border-amber-400 text-xs font-semibold"
            >
              Inspect Evidence
            </Link>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
        {[
          { id: "mine", label: `My Reports (${myIssues.length})` },
          { id: "community", label: `Community Feed (${communityIssues.length})` },
          { id: "notifications", label: `Notifications (${unreadCount} unread)` },
          { id: "settings", label: "Profile & DPDPA Privacy" },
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

      {tab === "mine" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {myIssues.length === 0 ? (
            <div className="civic-card p-8 text-sm text-slate-500 md:col-span-2">
              You have not submitted any civic issues yet. Click &ldquo;Report New Issue&rdquo; to submit one.
            </div>
          ) : (
            myIssues.map((issue) => (
              <Link key={issue.id} href={`/issues/${issue.id}`} className="civic-card p-5 hover:border-[#2563EB] block">
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-mono text-xs font-semibold text-[#2563EB]">{issue.issue_code}</span>
                  <div className="flex items-center gap-2">
                    <PriorityBadge priority={issue.priority} />
                    <StatusBadge status={issue.status} />
                  </div>
                </div>
                <h3 className="font-semibold text-base">{issue.title}</h3>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{issue.description}</p>
                <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-between text-xs text-slate-500">
                  <span>{issue.department_name || "Pending Routing"}</span>
                  <span>{issue.supporter_count} supporters</span>
                </div>
              </Link>
            ))
          )}
        </div>
      )}

      {tab === "community" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {communityIssues.map((issue) => (
            <div key={issue.id} className="civic-card p-5 flex flex-col justify-between gap-3">
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <Link href={`/issues/${issue.id}`} className="font-mono text-xs font-semibold text-[#2563EB] hover:underline">
                    {issue.issue_code}
                  </Link>
                  <StatusBadge status={issue.status} />
                </div>
                <Link href={`/issues/${issue.id}`} className="font-semibold text-base hover:text-[#2563EB]">
                  {issue.title}
                </Link>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{issue.description}</p>
              </div>
              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                <span className="text-slate-500">{issue.category_name} · {issue.city}</span>
                <button
                  onClick={() => handleSupport(issue.id)}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-blue-50 dark:bg-blue-950/50 text-[#2563EB] font-semibold hover:bg-blue-100"
                >
                  <ThumbsUp className="w-3.5 h-3.5" /> Support ({issue.supporter_count})
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "notifications" && (
        <div className="space-y-3">
          {notifications.length === 0 ? (
            <div className="civic-card p-6 text-sm text-slate-500">No notifications yet.</div>
          ) : (
            notifications.map((n) => (
              <div key={n.id} className="civic-card p-4 flex items-start justify-between gap-4">
                <div className="flex items-start gap-3">
                  <Bell className={`w-4 h-4 mt-1 ${n.read_at ? "text-slate-400" : "text-[#2563EB]"}`} />
                  <div>
                    <div className="font-semibold text-sm">{n.title}</div>
                    <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">{n.message}</p>
                    {n.issue_id && (
                      <Link href={`/issues/${n.issue_id}`} className="inline-block mt-1 text-xs text-[#2563EB] hover:underline">
                        View Issue &rarr;
                      </Link>
                    )}
                  </div>
                </div>
                {!n.read_at && (
                  <button onClick={() => markNotifRead(n.id)} className="text-xs text-[#2563EB] hover:underline shrink-0">
                    Mark read
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === "settings" && (
        <div className="civic-card p-6 max-w-2xl space-y-4">
          <h2 className="font-semibold text-base">Account &amp; DPDPA 2023 Data Controls</h2>
          <div className="text-sm space-y-1">
            <div><strong>Name:</strong> {user.full_name}</div>
            <div><strong>Email:</strong> {user.email}</div>
            <div><strong>Language:</strong> {user.preferred_language}</div>
            <div><strong>Roles:</strong> {user.roles.join(", ")}</div>
          </div>
          <div className="pt-4 border-t border-slate-200 dark:border-slate-700">
            <button
              onClick={handleDeleteAccount}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-xs font-semibold"
            >
              <Trash2 className="w-4 h-4" /> Request Account Erasure (DPDPA)
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

