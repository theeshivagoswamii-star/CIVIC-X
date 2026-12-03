"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { MapPin, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { Issue } from "@/types/civicx";
import { CivicMap } from "@/components/CivicMap";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";

export default function ExplorePage() {
  const [issues, setIssues] = useState<Issue[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);

  const loadIssues = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: "1", page_size: "50" });
      if (search.trim()) params.set("search", search.trim());
      if (city.trim()) params.set("city", city.trim());
      if (status) params.set("status", status);
      const res = await apiFetch<{ items: Issue[]; total: number }>(`/issues?${params.toString()}`);
      setIssues(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadIssues();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const markers = issues
    .filter((i) => i.latitude !== null && i.latitude !== undefined && i.longitude !== null && i.longitude !== undefined)
    .map((i) => ({
      id: i.id,
      label: `${i.issue_code}: ${i.title}`,
      sublabel: `${i.category_name} · ${i.status}`,
      latitude: i.latitude as number,
      longitude: i.longitude as number,
      priority: i.priority,
      status: i.status,
    }));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Explore Civic Issues</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Real-time geographic map and searchable registry of reported civic infrastructure issues ({total} total).
          </p>
        </div>
        <Link
          href="/citizen/report"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0D9488] text-white text-sm font-semibold hover:bg-[#0f766e]"
        >
          <MapPin className="w-4 h-4" /> Report New Issue
        </Link>
      </div>

      {/* Filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          loadIssues();
        }}
        className="civic-card p-4 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <div className="relative md:col-span-2">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by issue code (CIV-IND-...), keyword, or address"
            className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
          />
        </div>
        <input
          type="text"
          value={city}
          onChange={(e) => setCity(e.target.value)}
          placeholder="Filter city (e.g., Lucknow, Bengaluru)"
          className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
        />
        <div className="flex gap-2">
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="flex-1 px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A]"
          >
            <option value="">All Statuses</option>
            <option value="PENDING_REVIEW">Pending Review</option>
            <option value="ASSIGNED">Assigned</option>
            <option value="ACKNOWLEDGED">Acknowledged</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="AWAITING_CITIZEN_VERIFICATION">Awaiting Verification</option>
            <option value="RESOLVED">Resolved</option>
            <option value="ESCALATED">Escalated</option>
          </select>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-medium hover:bg-blue-700"
          >
            Apply
          </button>
        </div>
      </form>

      {/* Map Explorer */}
      <CivicMap markers={markers} heightClass="h-96" />

      {/* Issue Cards */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="civic-card p-5 h-32 animate-pulse bg-slate-100 dark:bg-slate-800/40" />
          ))}
        </div>
      ) : issues.length === 0 ? (
        <div className="civic-card p-10 text-center text-sm text-slate-500">
          No civic issues matched your filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {issues.map((issue) => (
            <Link
              key={issue.id}
              href={`/issues/${issue.id}`}
              className="civic-card p-5 hover:border-[#2563EB] transition-colors block"
            >
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="font-mono text-xs font-semibold text-[#2563EB]">{issue.issue_code}</span>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={issue.priority} />
                  <StatusBadge status={issue.status} />
                </div>
              </div>
              <h3 className="font-semibold text-base">{issue.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{issue.description}</p>
              <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
                <span>
                  {issue.category_name} · {issue.city}, {issue.state_code}
                </span>
                <span>{issue.department_name || "Pending Routing"}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

