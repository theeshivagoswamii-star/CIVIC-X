"use client";

import React, { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface SDGGoalSummary {
  sdg_goal: string;
  sdg_title: string;
  targets: string[];
  issue_count: number;
  resolved_count: number;
  cities_covered: string[];
  methodology: string;
  confidence_score: number;
}

interface SDGMappingRow {
  category_name: string;
  sdg_goal: string;
  sdg_title: string;
  sdg_target: string;
  explanation: string;
  confidence_score: number;
  methodology: string;
}

export default function SDGPage() {
  const [data, setData] = useState<{
    disclaimer: string;
    goals: SDGGoalSummary[];
    mappings: SDGMappingRow[];
  } | null>(null);

  useEffect(() => {
    apiFetch<{ disclaimer: string; goals: SDGGoalSummary[]; mappings: SDGMappingRow[] }>("/analytics/sdg")
      .then(setData)
      .catch(() => {});
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">UN SDG Civic Intelligence</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
          Structured mapping of civic infrastructure reports to Sustainable Development Goal targets for researchers, NGOs, and municipal planners.
        </p>
      </div>

      <div className="p-4 rounded-xl border border-amber-300 bg-amber-50 dark:bg-amber-950/30 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-200 flex items-center gap-2.5">
        <ShieldAlert className="w-5 h-5 shrink-0" />
        <span>
          {data?.disclaimer ||
            "CIVIC-X is an independent civic intelligence platform and does not claim official United Nations affiliation, certification, or endorsement."}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {(data?.goals || []).map((g) => (
          <div key={g.sdg_goal} className="civic-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-1 rounded-md bg-[#10243A] text-white font-mono text-xs font-bold">
                {g.sdg_goal}
              </span>
              <span className="text-xs text-slate-500">Confidence {Math.round(g.confidence_score * 100)}%</span>
            </div>
            <h2 className="font-semibold text-base">{g.sdg_title}</h2>
            <div className="grid grid-cols-2 gap-2 text-xs pt-1">
              <div className="p-2.5 rounded bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-500">Mapped Issues</div>
                <div className="text-lg font-bold">{g.issue_count}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-500">Resolved</div>
                <div className="text-lg font-bold text-[#0D9488]">{g.resolved_count}</div>
              </div>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-400">
              <strong>Targets:</strong> {g.targets.join(", ")} · <strong>Cities:</strong> {g.cities_covered.join(", ")}
            </div>
          </div>
        ))}
      </div>

      <div className="civic-card p-5 space-y-3">
        <h2 className="font-semibold text-lg">Category-to-SDG Mapping Methodology</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-700 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Issue Category</th>
                <th className="py-2 px-3">SDG Goal</th>
                <th className="py-2 px-3">Target</th>
                <th className="py-2 px-3">Confidence</th>
                <th className="py-2 px-3">Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
              {(data?.mappings || []).map((m, i) => (
                <tr key={i}>
                  <td className="py-2.5 pr-4 font-medium">{m.category_name}</td>
                  <td className="py-2.5 px-3 font-mono font-semibold">{m.sdg_goal}</td>
                  <td className="py-2.5 px-3 font-mono">{m.sdg_target}</td>
                  <td className="py-2.5 px-3">{Math.round(m.confidence_score * 100)}%</td>
                  <td className="py-2.5 px-3 text-slate-600 dark:text-slate-400">{m.explanation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

