"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, RotateCcw, ShieldAlert, ThumbsUp, XCircle } from "lucide-react";
import { apiFetch, getApiBase } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { IssueDetail } from "@/types/civicx";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";
import { CivicMap } from "@/components/CivicMap";

export default function IssueDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [issue, setIssue] = useState<IssueDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState("");
  const [error, setError] = useState("");
  const [verifyFeedback, setVerifyFeedback] = useState("");
  const [reopenReason, setReopenReason] = useState("");
  const [rating, setRating] = useState(5);

  const load = async () => {
    setLoading(true);
    try {
      const data = await apiFetch<IssueDetail>(`/issues/${id}`);
      setIssue(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load issue");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (id) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleSupport = async () => {
    if (!issue) return;
    try {
      await apiFetch(`/issues/${issue.id}/support`, {
        method: "POST",
        body: JSON.stringify({ follow: true, support: true }),
      }, true);
      setActionMsg("Support recorded.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in to support issues");
    }
  };

  const handleVerify = async () => {
    if (!issue) return;
    try {
      await apiFetch(`/issues/${issue.id}/verify`, {
        method: "POST",
        body: JSON.stringify({ feedback: verifyFeedback || "Confirmed resolved" }),
      }, true);
      setActionMsg("Resolution confirmed! Status moved to RESOLVED.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    }
  };

  const handleDispute = async () => {
    if (!issue) return;
    try {
      await apiFetch(`/issues/${issue.id}/dispute`, {
        method: "POST",
        body: JSON.stringify({ feedback: verifyFeedback || "Issue remains unresolved on site." }),
      }, true);
      setActionMsg("Resolution disputed and flagged for departmental follow-up.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Dispute failed");
    }
  };

  const handleReopen = async () => {
    if (!issue || !reopenReason.trim()) return;
    try {
      await apiFetch(`/issues/${issue.id}/reopen`, {
        method: "POST",
        body: JSON.stringify({ reason: reopenReason }),
      }, true);
      setActionMsg("Issue reopened and recorded on the audit ledger.");
      setReopenReason("");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reopen failed");
    }
  };

  const handleFeedback = async () => {
    if (!issue) return;
    try {
      await apiFetch(`/issues/${issue.id}/feedback`, {
        method: "POST",
        body: JSON.stringify({ rating, comments: verifyFeedback }),
      }, true);
      setActionMsg("Citizen satisfaction feedback recorded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Feedback submission failed");
    }
  };

  if (loading) return <div className="max-w-6xl mx-auto p-8 text-sm">Loading issue details...</div>;
  if (!issue) return <div className="max-w-6xl mx-auto p-8 text-sm text-red-600">{error || "Issue not found"}</div>;

  const apiRoot = getApiBase().replace("/api/v1", "");

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      {actionMsg && (
        <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-teal-800 text-xs">{actionMsg}</div>
      )}
      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>
      )}

      {/* Header Card */}
      <div className="civic-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="font-mono text-sm font-bold text-[#2563EB]">{issue.issue_code}</span>
            <PriorityBadge priority={issue.priority} />
            <StatusBadge status={issue.status} />
          </div>
          <button
            onClick={handleSupport}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-blue-50 dark:bg-blue-950/50 text-[#2563EB] text-xs font-semibold hover:bg-blue-100"
          >
            <ThumbsUp className="w-3.5 h-3.5" /> Support Issue ({issue.supporter_count})
          </button>
        </div>

        <h1 className="text-2xl font-bold">{issue.title}</h1>
        <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">{issue.description}</p>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-xs">
          <div>
            <span className="text-slate-500 block">Category</span>
            <span className="font-semibold">
              {issue.category_name} {issue.subcategory_name ? `(${issue.subcategory_name})` : ""}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block">Assigned Department</span>
            <span className="font-semibold">{issue.department_name || "Administrative Review Queue"}</span>
          </div>
          <div>
            <span className="text-slate-500 block">Location &amp; Reporter</span>
            <span className="font-semibold">
              {issue.address || issue.city} · Reported by {issue.reported_by_name}
            </span>
          </div>
        </div>

        {issue.ai_summary && (
          <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 text-xs space-y-1">
            <div className="font-semibold text-slate-700 dark:text-slate-200">
              AI Triage Summary (mode: {issue.ai_provider_mode || "n/a"} · confidence:{" "}
              {issue.ai_confidence ? `${Math.round(issue.ai_confidence * 100)}%` : "n/a"})
            </div>
            <div className="text-slate-600 dark:text-slate-400">{issue.ai_summary}</div>
            {issue.human_review_required && (
              <div className="text-amber-700 dark:text-amber-300 flex items-center gap-1 pt-1">
                <ShieldAlert className="w-3.5 h-3.5" /> Human review flagged for low confidence or jurisdiction routing.
              </div>
            )}
          </div>
        )}

        {issue.sdg_mappings.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {issue.sdg_mappings.map((s, idx) => (
              <span
                key={idx}
                className="px-2.5 py-1 rounded-md bg-teal-50 dark:bg-teal-950/40 border border-teal-200 dark:border-teal-800 text-teal-800 dark:text-teal-200 text-xs"
              >
                <strong>{s.sdg_goal}</strong> (Target {s.sdg_target}): {s.sdg_title}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Citizen Verification / Reopen Controls */}
      {user && (
        <div className="civic-card p-6 space-y-4">
          <h2 className="font-semibold text-base">Citizen Verification &amp; Feedback</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <textarea
                rows={2}
                value={verifyFeedback}
                onChange={(e) => setVerifyFeedback(e.target.value)}
                placeholder="Optional verification remarks or quality feedback..."
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-xs"
              />
              <div className="flex flex-wrap gap-2">
                {issue.status === "AWAITING_CITIZEN_VERIFICATION" && (
                  <>
                    <button
                      onClick={handleVerify}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#0D9488] text-white text-xs font-semibold"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Confirm Resolution
                    </button>
                    <button
                      onClick={handleDispute}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-red-600 text-white text-xs font-semibold"
                    >
                      <XCircle className="w-4 h-4" /> Dispute Resolution
                    </button>
                  </>
                )}
                <div className="flex items-center gap-2">
                  <select
                    value={rating}
                    onChange={(e) => setRating(Number(e.target.value))}
                    className="px-2 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A] text-xs"
                  >
                    {[5, 4, 3, 2, 1].map((r) => (
                      <option key={r} value={r}>
                        {r} ★ Rating
                      </option>
                    ))}
                  </select>
                  <button
                    onClick={handleFeedback}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    Submit Feedback
                  </button>
                </div>
              </div>
            </div>

            {["RESOLVED", "CLOSED", "REJECTED"].includes(issue.status) && (
              <div className="space-y-2">
                <input
                  value={reopenReason}
                  onChange={(e) => setReopenReason(e.target.value)}
                  placeholder="Reason to reopen unresolved issue..."
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-xs"
                />
                <button
                  onClick={handleReopen}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-600 text-white text-xs font-semibold"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Reopen Issue
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Map + Evidence + Timeline */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 space-y-6">
          {issue.latitude !== null && issue.latitude !== undefined && issue.longitude !== null && issue.longitude !== undefined && (
            <div className="civic-card p-5 space-y-3">
              <h2 className="font-semibold text-sm">Geolocation</h2>
              <CivicMap
                markers={[
                  {
                    id: issue.id,
                    label: issue.issue_code,
                    sublabel: issue.address || issue.city,
                    latitude: issue.latitude,
                    longitude: issue.longitude,
                    priority: issue.priority,
                    status: issue.status,
                  },
                ]}
                center={[issue.latitude, issue.longitude]}
                zoom={14}
                heightClass="h-56"
              />
            </div>
          )}

          <div className="civic-card p-5 space-y-3">
            <h2 className="font-semibold text-sm">Uploaded Citizen Media ({issue.media.length})</h2>
            {issue.media.length === 0 ? (
              <p className="text-xs text-slate-500">No media files uploaded.</p>
            ) : (
              <div className="space-y-3">
                {issue.media.map((m) => (
                  <div key={m.id} className="p-3 rounded-lg border border-slate-200 dark:border-slate-700 text-xs space-y-2">
                    <div className="flex justify-between font-medium">
                      <span>{m.original_filename}</span>
                      <span className="text-slate-500">{m.media_type}</span>
                    </div>
                    {m.media_type === "image" && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={`${apiRoot}${m.url}`} alt={m.original_filename} className="rounded max-h-48 object-cover" />
                    )}
                    <a href={`${apiRoot}${m.url}`} target="_blank" rel="noreferrer" className="text-[#2563EB] hover:underline block">
                      Open attachment &rarr;
                    </a>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-7 space-y-6">
          <div className="civic-card p-5 space-y-3">
            <h2 className="font-semibold text-sm">Resolution Evidence &amp; Work Orders</h2>
            {issue.work_orders.map((wo) => (
              <div key={wo.id} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 text-xs space-y-1">
                <div className="flex justify-between font-semibold">
                  <span>Work Order</span>
                  <span className="uppercase">{wo.status}</span>
                </div>
                <p>{wo.description}</p>
              </div>
            ))}
            {issue.evidence.length === 0 ? (
              <p className="text-xs text-slate-500">No departmental resolution evidence submitted yet.</p>
            ) : (
              issue.evidence.map((ev) => (
                <div key={ev.id} className="p-3 rounded-lg border border-teal-200 dark:border-teal-800 text-xs space-y-1">
                  <div className="flex justify-between font-semibold text-teal-800 dark:text-teal-300">
                    <span>Evidence ({ev.evidence_type.toUpperCase()})</span>
                    <span>{new Date(ev.submitted_at).toLocaleString()}</span>
                  </div>
                  <p>{ev.notes || "Timestamped field evidence recorded."}</p>
                </div>
              ))
            )}
          </div>

          <div className="civic-card p-5 space-y-3">
            <h2 className="font-semibold text-sm">Lifecycle History</h2>
            <div className="space-y-3">
              {issue.history.map((h) => (
                <div key={h.id} className="flex items-start gap-3 text-xs border-l-2 border-[#2563EB] pl-3">
                  <div>
                    <div className="font-semibold">
                      {h.previous_status ? `${h.previous_status} → ` : ""}
                      {h.new_status}
                    </div>
                    <div className="text-slate-600 dark:text-slate-400">{h.remarks}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">
                      {new Date(h.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

