"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  FileCheck2,
  Globe2,
  MapPin,
  ShieldCheck,
  Users,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { Issue, PlatformAnalytics } from "@/types/civicx";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";

export default function HomePage() {
  const [stats, setStats] = useState<PlatformAnalytics | null>(null);
  const [recentIssues, setRecentIssues] = useState<Issue[]>([]);

  useEffect(() => {
    apiFetch<PlatformAnalytics>("/analytics/platform")
      .then(setStats)
      .catch(() => setStats(null));
    apiFetch<{ items: Issue[] }>("/issues?page=1&page_size=4")
      .then((res) => setRecentIssues(res.items))
      .catch(() => setRecentIssues([]));
  }, []);

  return (
    <div>
      {/* Hero */}
      <section className="bg-[#10243A] text-white border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-16 md:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-teal-300 text-xs font-medium border border-white/10">
              <ShieldCheck className="w-3.5 h-3.5" />
              India-Ready Civic Intelligence Infrastructure · Global Observatory
            </div>
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight leading-tight">
              Every civic issue deserves visibility. Every resolution deserves evidence.
            </h1>
            <p className="text-slate-300 text-base sm:text-lg max-w-2xl leading-relaxed">
              CIVIC-X connects citizens, municipal departments, field engineers, NGOs, and researchers through AI-assisted triage, verified resolution workflows, and tamper-evident public accountability.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href="/citizen/report"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-[#0D9488] hover:bg-[#0f766e] text-white font-semibold text-sm"
              >
                Report a Civic Issue
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/observatory"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white font-semibold text-sm"
              >
                Open Global Observatory
              </Link>
              <Link
                href="/login"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-white/10 hover:bg-white/20 text-white font-medium text-sm border border-white/15"
              >
                Role Portals Sign In
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-xl bg-[#0B1726] border border-white/15 p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <span className="text-xs font-mono uppercase tracking-wider text-teal-300">
                  Live Database Telemetry
                </span>
                <span className="text-xs text-slate-400">Real-time SQLite/PostGIS</span>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3.5 rounded-lg bg-white/5 border border-white/10">
                  <div className="text-xs text-slate-400">Tracked Issues</div>
                  <div className="text-2xl font-bold mt-1">{stats ? stats.total_issues : "—"}</div>
                </div>
                <div className="p-3.5 rounded-lg bg-white/5 border border-white/10">
                  <div className="text-xs text-slate-400">Verified Resolution</div>
                  <div className="text-2xl font-bold text-teal-300 mt-1">
                    {stats ? `${stats.verified_resolution_pct}%` : "—"}
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-white/5 border border-white/10">
                  <div className="text-xs text-slate-400">Active / Pending</div>
                  <div className="text-2xl font-bold text-blue-300 mt-1">
                    {stats ? stats.pending_issues : "—"}
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-white/5 border border-white/10">
                  <div className="text-xs text-slate-400">Overdue SLA</div>
                  <div className="text-2xl font-bold text-amber-300 mt-1">
                    {stats ? stats.overdue_issues : "—"}
                  </div>
                </div>
              </div>
              <p className="text-[11px] text-slate-400">
                All figures above are computed directly from live persisted database records via{" "}
                <code className="text-slate-200">/api/v1/analytics/platform</code>.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight">End-to-End Evidence-Based Workflow</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            No complaint is silently closed. Every stage is governed by a strict 17-state lifecycle and recorded on a hash-chained Civic Transparency Ledger.
          </p>
        </div>
        <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            {
              icon: MapPin,
              title: "1. Citizen Reports",
              desc: "Multilingual text, photo/video/audio evidence, GPS pin, and DPDPA privacy preference generate a unique CIV code.",
            },
            {
              icon: BrainCircuit,
              title: "2. AI Triage & Routing",
              desc: "AI classifies category, detects spatial-semantic duplicates, maps UN SDGs, and routes to the jurisdictional department.",
            },
            {
              icon: Activity,
              title: "3. Field Work & Proof",
              desc: "Department officers issue work orders; field engineers upload timestamped geolocated before/after resolution proof.",
            },
            {
              icon: CheckCircle2,
              title: "4. Citizen Verification",
              desc: "The reporting citizen confirms or disputes the fix. Unresolved cases can be reopened with full audit visibility.",
            },
          ].map((step) => (
            <div key={step.title} className="civic-card p-5 space-y-2.5">
              <step.icon className="w-6 h-6 text-[#2563EB]" />
              <h3 className="font-semibold text-base">{step.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Interactive Issue Preview */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">Recent Civic Reports</h2>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Live public queue with privacy-protected reporter controls.
            </p>
          </div>
          <Link href="/explore" className="text-sm font-medium text-[#2563EB] hover:underline inline-flex items-center gap-1">
            Explore all &amp; Map <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {recentIssues.map((issue) => (
            <Link key={issue.id} href={`/issues/${issue.id}`} className="civic-card p-5 hover:border-[#2563EB] transition-colors block">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="font-mono text-xs font-semibold text-[#2563EB]">{issue.issue_code}</span>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={issue.priority} />
                  <StatusBadge status={issue.status} />
                </div>
              </div>
              <h3 className="font-semibold text-base line-clamp-1">{issue.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{issue.description}</p>
              <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
                <span>{issue.category_name} · {issue.city}</span>
                <span>{issue.supporter_count} supporters</span>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* Institutional & SDG Pillars */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12 grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="civic-card p-6 space-y-2">
          <Globe2 className="w-6 h-6 text-[#0D9488]" />
          <h3 className="font-semibold text-base">Global Civic Observatory</h3>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Compare city-level resolution rates, severity-adjusted Department Performance Index (DPI) scores, and recurring civic risk estimates.
          </p>
          <Link href="/observatory" className="inline-block pt-1 text-xs font-semibold text-[#2563EB]">
            View Observatory &rarr;
          </Link>
        </div>
        <div className="civic-card p-6 space-y-2">
          <FileCheck2 className="w-6 h-6 text-[#2563EB]" />
          <h3 className="font-semibold text-base">UN SDG Alignment</h3>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Transparent methodology mapping municipal reports to SDG 3, 6, 7, 9, 11, 13, and 16 targets for NGOs and researchers.
          </p>
          <Link href="/sdg" className="inline-block pt-1 text-xs font-semibold text-[#2563EB]">
            Explore SDG Analytics &rarr;
          </Link>
        </div>
        <div className="civic-card p-6 space-y-2">
          <Users className="w-6 h-6 text-[#10243A] dark:text-slate-200" />
          <h3 className="font-semibold text-base">7-Role Institutional RBAC</h3>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Dedicated portals for Citizens, Department Officers, Field Workers, Municipal Commissioners, NGOs, Researchers, and Super Admins.
          </p>
          <Link href="/login" className="inline-block pt-1 text-xs font-semibold text-[#2563EB]">
            Switch Role / Sign In &rarr;
          </Link>
        </div>
      </section>
    </div>
  );
}

