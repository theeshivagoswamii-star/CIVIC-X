"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckSquare, ClipboardList, Wrench } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Department, Issue } from "@/types/civicx";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";

interface WorkOrder {
  id: string;
  issue_id: string;
  department_id: string;
  assigned_worker_id: string;
  description: string;
  status: string;
  created_at: string;
}

export default function GovernmentPortalPage() {
  const { user, loading, hasRole } = useAuth();
  const [issues, setIssues] = useState<Issue[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [selectedIssue, setSelectedIssue] = useState<Issue | null>(null);
  const [selectedDeptId, setSelectedDeptId] = useState("");
  const [workers, setWorkers] = useState<Array<{ id: string; full_name: string }>>([]);
  const [workerId, setWorkerId] = useState("");
  const [woDesc, setWoDesc] = useState("");
  const [evidenceNotes, setEvidenceNotes] = useState("");
  const [evidenceType, setEvidenceType] = useState("after");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadAll = async () => {
    if (!user) return;
    try {
      const [issRes, deptRes] = await Promise.all([
        apiFetch<{ items: Issue[] }>("/issues?page=1&page_size=50", {}, true),
        apiFetch<Department[]>("/departments"),
      ]);
      setIssues(issRes.items);
      setDepartments(deptRes);
      if (deptRes.length > 0 && !selectedDeptId) {
        setSelectedDeptId(deptRes[0].id);
      }
      const wos = await apiFetch<WorkOrder[]>("/work-orders", {}, true);
      setWorkOrders(wos);
    } catch {
      // handled cleanly
    }
  };

  useEffect(() => {
    if (user && hasRole("department_officer", "field_worker", "municipal_admin")) {
      loadAll();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  useEffect(() => {
    if (!selectedDeptId || !user || !hasRole("department_officer", "municipal_admin")) return;
    apiFetch<Array<{ id: string; full_name: string }>>(`/departments/${selectedDeptId}/workers`, {}, true)
      .then((list) => {
        setWorkers(list);
        if (list.length > 0) setWorkerId(list[0].id);
      })
      .catch(() => setWorkers([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedDeptId, user]);

  const runAction = async (fn: () => Promise<unknown>, successText: string) => {
    setMsg("");
    setErr("");
    try {
      await fn();
      setMsg(successText);
      await loadAll();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Action failed");
    }
  };

  if (loading) return <div className="max-w-7xl mx-auto p-8 text-sm">Loading government portal...</div>;

  if (!user || !hasRole("department_officer", "field_worker", "municipal_admin")) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-bold">Government &amp; Field Operations Portal</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Restricted to Department Officers, Field Workers, and Municipal Administrators.
        </p>
        <Link href="/login" className="inline-block px-5 py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
          Sign In with Institutional Role
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Government &amp; Field Operations Portal</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Signed in as <strong>{user.full_name}</strong> ({user.roles.join(", ")})
          </p>
        </div>
        <Link href="/observatory" className="text-sm font-semibold text-[#2563EB] hover:underline">
          View Department DPI Analytics &rarr;
        </Link>
      </div>

      {msg && <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-teal-800 text-xs">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">{err}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Issue Queue */}
        <div className="lg:col-span-7 civic-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-[#2563EB]" /> Active Municipal Queue ({issues.length})
            </h2>
          </div>
          <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-1">
            {issues.map((iss) => (
              <div
                key={iss.id}
                onClick={() => setSelectedIssue(iss)}
                className={`p-3.5 rounded-lg border cursor-pointer transition-colors ${
                  selectedIssue?.id === iss.id
                    ? "border-[#2563EB] bg-blue-50/40 dark:bg-blue-950/30"
                    : "border-slate-200 dark:border-slate-700 hover:border-slate-400"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="font-mono text-xs font-semibold text-[#2563EB]">{iss.issue_code}</span>
                  <div className="flex items-center gap-1.5">
                    <PriorityBadge priority={iss.priority} />
                    <StatusBadge status={iss.status} />
                  </div>
                </div>
                <div className="font-medium text-sm">{iss.title}</div>
                <div className="text-xs text-slate-500 mt-1 flex justify-between">
                  <span>{iss.department_name || "Unassigned / Review Queue"}</span>
                  <span>{iss.city}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Action Workbench */}
        <div className="lg:col-span-5 space-y-6">
          <div className="civic-card p-5 space-y-4">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <Wrench className="w-4 h-4 text-[#0D9488]" /> Issue Action Workbench
            </h2>
            {!selectedIssue ? (
              <p className="text-xs text-slate-500">Select an issue from the queue on the left to manage its lifecycle.</p>
            ) : (
              <div className="space-y-4 text-xs">
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 space-y-1">
                  <div className="font-mono font-bold text-[#2563EB]">{selectedIssue.issue_code}</div>
                  <div className="font-semibold text-sm">{selectedIssue.title}</div>
                  <div>Status: <strong>{selectedIssue.status}</strong></div>
                  <Link href={`/issues/${selectedIssue.id}`} className="text-[#2563EB] hover:underline inline-block pt-1">
                    Open Full Audit &amp; Media View &rarr;
                  </Link>
                </div>

                {/* Officer / Admin Triage Actions */}
                {hasRole("department_officer", "municipal_admin") && (
                  <div className="space-y-3 border-t border-slate-200 dark:border-slate-700 pt-3">
                    <div className="font-semibold">Officer / Municipal Controls</div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() =>
                          runAction(
                            () =>
                              apiFetch(`/issues/${selectedIssue.id}/acknowledge`, {
                                method: "POST",
                                body: JSON.stringify({ remarks: "Acknowledged by officer." }),
                              }),
                            "Issue acknowledged."
                          )
                        }
                        className="px-3 py-1.5 rounded bg-[#2563EB] text-white font-semibold"
                      >
                        Acknowledge
                      </button>
                      <button
                        onClick={() =>
                          runAction(
                            () =>
                              apiFetch(`/issues/${selectedIssue.id}/escalate`, {
                                method: "POST",
                                body: JSON.stringify({ remarks: "Escalated for priority oversight." }),
                              }),
                            "Issue escalated."
                          )
                        }
                        className="px-3 py-1.5 rounded bg-rose-600 text-white font-semibold inline-flex items-center gap-1"
                      >
                        <AlertCircle className="w-3.5 h-3.5" /> Escalate
                      </button>
                    </div>

                    {/* Assign Department */}
                    <div className="flex gap-2">
                      <select
                        value={selectedDeptId}
                        onChange={(e) => setSelectedDeptId(e.target.value)}
                        className="flex-1 px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A]"
                      >
                        {departments.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.name}
                          </option>
                        ))}
                      </select>
                      <button
                        onClick={() =>
                          runAction(
                            () =>
                              apiFetch(`/issues/${selectedIssue.id}/assign`, {
                                method: "POST",
                                body: JSON.stringify({ department_id: selectedDeptId }),
                              }),
                            "Department assigned."
                          )
                        }
                        className="px-3 py-1.5 rounded border border-slate-300 dark:border-slate-600 font-semibold"
                      >
                        Assign Dept
                      </button>
                    </div>

                    {/* Dispatch Field Work Order */}
                    <div className="space-y-2 pt-2">
                      <div className="font-medium">Dispatch Field Work Order</div>
                      <select
                        value={workerId}
                        onChange={(e) => setWorkerId(e.target.value)}
                        className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A]"
                      >
                        {workers.map((w) => (
                          <option key={w.id} value={w.id}>
                            {w.full_name}
                          </option>
                        ))}
                      </select>
                      <input
                        value={woDesc}
                        onChange={(e) => setWoDesc(e.target.value)}
                        placeholder="Work order instructions..."
                        className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                      />
                      <button
                        onClick={() =>
                          runAction(
                            () =>
                              apiFetch(`/issues/${selectedIssue.id}/work-orders`, {
                                method: "POST",
                                body: JSON.stringify({
                                  assigned_worker_id: workerId,
                                  description: woDesc || "Inspect and repair civic infrastructure issue.",
                                }),
                              }),
                            "Work order dispatched to field engineer."
                          )
                        }
                        className="w-full py-1.5 rounded bg-[#10243A] text-white font-semibold"
                      >
                        Create Work Order
                      </button>
                    </div>
                  </div>
                )}

                {/* Field Worker Execution */}
                <div className="space-y-2.5 border-t border-slate-200 dark:border-slate-700 pt-3">
                  <div className="font-semibold">Field Execution &amp; Resolution Evidence</div>
                  <button
                    onClick={() =>
                      runAction(
                        () =>
                          apiFetch(`/issues/${selectedIssue.id}/start-work`, {
                            method: "POST",
                            body: JSON.stringify({ remarks: "Field engineer arrived on site." }),
                          }),
                        "Work started (IN_PROGRESS)."
                      )
                    }
                    className="w-full py-1.5 rounded bg-sky-600 text-white font-semibold"
                  >
                    Start Field Work
                  </button>

                  <div className="flex gap-2">
                    <select
                      value={evidenceType}
                      onChange={(e) => setEvidenceType(e.target.value)}
                      className="px-2 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A]"
                    >
                      <option value="before">Before</option>
                      <option value="during">During</option>
                      <option value="after">After</option>
                    </select>
                    <input
                      value={evidenceNotes}
                      onChange={(e) => setEvidenceNotes(e.target.value)}
                      placeholder="Timestamped completion notes..."
                      className="flex-1 px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      onClick={() =>
                        runAction(
                          () =>
                            apiFetch(`/issues/${selectedIssue.id}/evidence`, {
                              method: "POST",
                              body: JSON.stringify({
                                evidence_type: evidenceType,
                                notes: evidenceNotes || "Site repaired and inspected.",
                                latitude: selectedIssue.latitude,
                                longitude: selectedIssue.longitude,
                              }),
                            }),
                          "Timestamped evidence logged."
                        )
                      }
                      className="py-1.5 rounded border border-[#0D9488] text-[#0D9488] font-semibold"
                    >
                      Log Evidence
                    </button>
                    <button
                      onClick={() =>
                        runAction(
                          () =>
                            apiFetch(`/issues/${selectedIssue.id}/submit-resolution`, {
                              method: "POST",
                              body: JSON.stringify({ remarks: "Submitted for citizen verification." }),
                            }),
                          "Resolution submitted! Citizen verification requested."
                        )
                      }
                      className="py-1.5 rounded bg-[#0D9488] text-white font-semibold inline-flex items-center justify-center gap-1"
                    >
                      <CheckSquare className="w-3.5 h-3.5" /> Submit Resolution
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="civic-card p-5 space-y-2.5">
            <h3 className="font-semibold text-sm">Assigned Work Orders ({workOrders.length})</h3>
            <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
              {workOrders.map((wo) => (
                <div key={wo.id} className="p-2.5 rounded border border-slate-200 dark:border-slate-700">
                  <div className="flex justify-between font-semibold">
                    <span>WO-{wo.id.slice(0, 6)}</span>
                    <span className="uppercase text-[#2563EB]">{wo.status}</span>
                  </div>
                  <p className="text-slate-600 dark:text-slate-400 mt-0.5">{wo.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

