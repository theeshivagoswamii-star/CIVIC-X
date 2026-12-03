import React from "react";

const STATUS_STYLES: Record<string, string> = {
  SUBMITTED: "bg-slate-100 text-slate-700 border-slate-300",
  AI_PROCESSING: "bg-indigo-50 text-indigo-700 border-indigo-200",
  PENDING_REVIEW: "bg-amber-50 text-amber-800 border-amber-300",
  VERIFIED: "bg-blue-50 text-blue-700 border-blue-200",
  ASSIGNED: "bg-sky-50 text-sky-800 border-sky-200",
  ACKNOWLEDGED: "bg-cyan-50 text-cyan-800 border-cyan-200",
  IN_PROGRESS: "bg-blue-100 text-blue-900 border-blue-300",
  RESOLUTION_SUBMITTED: "bg-teal-50 text-teal-800 border-teal-200",
  AWAITING_CITIZEN_VERIFICATION: "bg-amber-100 text-amber-900 border-amber-300",
  RESOLVED: "bg-emerald-100 text-emerald-800 border-emerald-300",
  CLOSED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  ESCALATED: "bg-rose-100 text-rose-800 border-rose-300",
  DISPUTED: "bg-red-100 text-red-800 border-red-300",
  REOPENED: "bg-orange-100 text-orange-800 border-orange-300",
  NEEDS_INFORMATION: "bg-yellow-50 text-yellow-800 border-yellow-300",
  DUPLICATE: "bg-purple-50 text-purple-800 border-purple-200",
  REJECTED: "bg-zinc-200 text-zinc-700 border-zinc-300",
};

const PRIORITY_STYLES: Record<string, string> = {
  low: "bg-slate-100 text-slate-700",
  medium: "bg-blue-50 text-blue-700",
  high: "bg-amber-100 text-amber-900",
  critical: "bg-red-100 text-red-800 font-semibold",
};

export function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: string }) {
  const cls = PRIORITY_STYLES[priority] || "bg-slate-100 text-slate-700";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs uppercase tracking-wide ${cls}`}>
      {priority}
    </span>
  );
}

