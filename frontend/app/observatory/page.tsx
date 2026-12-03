"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, Download, Info } from "lucide-react";
import { apiFetch, getApiBase } from "@/lib/api";
import type { PlatformAnalytics } from "@/types/civicx";
import { CivicMap } from "@/components/CivicMap";

interface DeptRow {
  department_id: string;
  department_name: string;
  department_code: string;
  category: string;
  total_assigned: number;
  resolved_count: number;
  pending_count: number;
  overdue_count: number;
  reopened_pct: number;
  verified_resolution_pct: number;
  avg_ack_hours: number;
  avg_resolution_hours: number;
  citizen_satisfaction: number | null;
  dpi_score: number | null;
  score_note: string;
}

interface CityRow {
  country_code: string;
  state_code: string;
  city: string;
  total_issues: number;
  resolved_issues: number;
  pending_issues: number;
  critical_issues: number;
  resolution_rate_pct: number;
}

interface RiskHotspot {
  city: string;
  category: string;
  center_lat: number;
  center_lng: number;
  incident_count: number;
  severity_index: number;
  confidence_indicator: number;
  risk_level: string;
  recommendation: string;
  is_estimate: boolean;
  methodology_note: string;
}

export default function ObservatoryPage() {
  const [platform, setPlatform] = useState<PlatformAnalytics | null>(null);
  const [deptData, setDeptData] = useState<{ formula: { description: string }; departments: DeptRow[] } | null>(null);
  const [cityData, setCityData] = useState<{
    cities: CityRow[];
    heatmap_points: Array<{
      issue_code: string;
      title: string;
      category: string;
      priority: string;
      status: string;
      latitude: number;
      longitude: number;
    }>;
  } | null>(null);
  const [riskData, setRiskData] = useState<{ disclaimer: string; hotspots: RiskHotspot[] } | null>(null);

  useEffect(() => {
    apiFetch<PlatformAnalytics>("/analytics/platform").then(setPlatform).catch(() => {});
    apiFetch<{ formula: { description: string }; departments: DeptRow[] }>("/analytics/departments")
      .then(setDeptData)
      .catch(() => {});
    apiFetch<{
      cities: CityRow[];
      heatmap_points: Array<{
        issue_code: string;
        title: string;
        category: string;
        priority: string;
        status: string;
        latitude: number;
        longitude: number;
      }>;
    }>("/analytics/cities")
      .then(setCityData)
      .catch(() => {});
    apiFetch<{ disclaimer: string; hotspots: RiskHotspot[] }>("/analytics/risk").then(setRiskData).catch(() => {});
  }, []);

  const markers = (cityData?.heatmap_points || []).map((p) => ({
    id: p.issue_code,
    label: `${p.issue_code}: ${p.title}`,
    sublabel: `${p.category} · ${p.status}`,
    latitude: p.latitude,
    longitude: p.longitude,
    priority: p.priority,
    status: p.status,
  }));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Global Civic Observatory</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Privacy-protected public intelligence: Department Performance Index (DPI), city comparisons, and civic risk estimates.
          </p>
        </div>
        <a
          href={`${getApiBase()}/analytics/export`}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#10243A] text-white text-sm font-medium hover:bg-slate-800"
        >
          <Download className="w-4 h-4" /> Export Public CSV
        </a>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: "Total Reported", value: platform?.total_issues ?? "—" },
          { label: "Verified Resolution", value: platform ? `${platform.verified_resolution_pct}%` : "—" },
          { label: "Pending Issues", value: platform?.pending_issues ?? "—" },
          { label: "Overdue SLA", value: platform?.overdue_issues ?? "—" },
          { label: "Avg Ack Time", value: platform ? `${platform.avg_acknowledgement_hours}h` : "—" },
        ].map((kpi) => (
          <div key={kpi.label} className="civic-card p-4">
            <div className="text-xs text-slate-500">{kpi.label}</div>
            <div className="text-2xl font-bold mt-1">{kpi.value}</div>
          </div>
        ))}
      </div>

      {/* Geographic Heatmap / Distribution */}
      <div className="civic-card p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-lg">Geographic Civic Intelligence Map</h2>
          <span className="text-xs text-slate-500">{markers.length} geolocated public reports</span>
        </div>
        <CivicMap markers={markers} heightClass="h-80" />
      </div>

      {/* Department Performance Index */}
      <div className="civic-card p-5 space-y-4">
        <div>
          <h2 className="font-semibold text-lg">Department Performance Index (DPI)</h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 flex items-start gap-1.5">
            <Info className="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
            <span>{deptData?.formula.description}</span>
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-700 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2.5 pr-4">Department</th>
                <th className="py-2.5 px-3">Assigned</th>
                <th className="py-2.5 px-3">Resolved</th>
                <th className="py-2.5 px-3">Overdue</th>
                <th className="py-2.5 px-3">Verified %</th>
                <th className="py-2.5 px-3">Avg Ack</th>
                <th className="py-2.5 px-3">DPI Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(deptData?.departments || []).map((d) => (
                <tr key={d.department_id}>
                  <td className="py-3 pr-4">
                    <div className="font-medium">{d.department_name}</div>
                    <div className="text-xs text-slate-500 font-mono">{d.department_code} · {d.score_note}</div>
                  </td>
                  <td className="py-3 px-3">{d.total_assigned}</td>
                  <td className="py-3 px-3">{d.resolved_count}</td>
                  <td className="py-3 px-3 text-amber-600 font-medium">{d.overdue_count}</td>
                  <td className="py-3 px-3">{d.verified_resolution_pct}%</td>
                  <td className="py-3 px-3">{d.avg_ack_hours}h</td>
                  <td className="py-3 px-3">
                    {d.dpi_score !== null ? (
                      <span className="px-2.5 py-1 rounded-md bg-teal-50 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 font-bold">
                        {d.dpi_score} / 100
                      </span>
                    ) : (
                      <span className="text-xs text-slate-400">N/A</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* City Comparison & Predictive Civic Risk */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="civic-card p-5 space-y-3">
          <h2 className="font-semibold text-lg">City &amp; Regional Breakdown</h2>
          <div className="space-y-3">
            {(cityData?.cities || []).map((c) => (
              <div key={`${c.country_code}-${c.state_code}-${c.city}`} className="p-3 rounded-lg border border-slate-200 dark:border-slate-700 flex items-center justify-between">
                <div>
                  <div className="font-semibold text-sm">
                    {c.city}, {c.state_code} ({c.country_code})
                  </div>
                  <div className="text-xs text-slate-500">
                    {c.total_issues} total · {c.pending_issues} pending · {c.critical_issues} high/critical
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold text-[#0D9488]">{c.resolution_rate_pct}%</div>
                  <div className="text-[11px] text-slate-500">Resolution Rate</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="civic-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-lg">Civic Risk Hotspots (Estimates)</h2>
            <span className="text-[11px] px-2 py-0.5 rounded bg-amber-100 text-amber-900 font-medium">
              Statistical Estimate
            </span>
          </div>
          <p className="text-xs text-amber-700 dark:text-amber-300 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{riskData?.disclaimer}</span>
          </p>
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {(riskData?.hotspots || []).map((h, idx) => (
              <div key={idx} className="p-3 rounded-lg border border-slate-200 dark:border-slate-700 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{h.city} — {h.category}</span>
                  <span className="uppercase font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                    {h.risk_level} ({Math.round(h.confidence_indicator * 100)}% conf.)
                  </span>
                </div>
                <div className="text-slate-600 dark:text-slate-400">{h.recommendation}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

