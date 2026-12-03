"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BrainCircuit, LocateFixed, UploadCloud } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { CivicMap } from "@/components/CivicMap";
import type { IssueDetail } from "@/types/civicx";

interface AIClassifyPreview {
  category: string;
  subcategory: string;
  priority: string;
  suggested_department_label: string;
  confidence: number;
  language_detected: string;
  human_review_required: boolean;
  provider_mode: string;
  disclaimer: string;
  sdg_mappings: Array<{ sdg_goal: string; sdg_target: string; sdg_title: string }>;
}

export default function ReportIssuePage() {
  const { user } = useAuth();
  const router = useRouter();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryName, setCategoryName] = useState("");
  const [priority, setPriority] = useState("");
  const [city, setCity] = useState("Lucknow");
  const [stateCode, setStateCode] = useState("UP");
  const [address, setAddress] = useState("");
  const [coords, setCoords] = useState<{ lat: number; lng: number }>({ lat: 26.8467, lng: 80.9462 });
  const [anonymousPublic, setAnonymousPublic] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [aiPreview, setAiPreview] = useState<AIClassifyPreview | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const runAiAnalyze = async () => {
    if (!title.trim() || !description.trim()) return;
    setAnalyzing(true);
    try {
      const res = await apiFetch<AIClassifyPreview>("/ai/classify", {
        method: "POST",
        body: JSON.stringify({ title, description }),
      });
      setAiPreview(res);
      if (!categoryName) setCategoryName(res.category);
      if (!priority) setPriority(res.priority);
    } catch {
      // ignore preview error; submission still works
    } finally {
      setAnalyzing(false);
    }
  };

  const detectGps = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser; click on the map to set coordinates.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(5)),
          lng: Number(pos.coords.longitude.toFixed(5)),
        });
      },
      () => setError("Unable to read GPS location; please click on the map pin instead.")
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      router.push("/login");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const created = await apiFetch<IssueDetail>(
        "/issues",
        {
          method: "POST",
          body: JSON.stringify({
            title,
            description,
            category_name: categoryName || undefined,
            priority: priority || undefined,
            latitude: coords.lat,
            longitude: coords.lng,
            address: address || `${city}, ${stateCode}`,
            city,
            state_code: stateCode,
            country_code: "IND",
            is_anonymous_public: anonymousPublic,
          }),
        },
        true
      );

      for (const f of files) {
        const fd = new FormData();
        fd.append("file", f);
        await apiFetch(`/issues/${created.id}/media`, { method: "POST", body: fd }, true);
      }

      router.push(`/issues/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit issue");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Report a Civic Issue</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Submit multilingual text, GPS location, and multimedia evidence. Every report receives a unique CIV tracking ID.
          </p>
        </div>
        {!user && (
          <Link href="/login" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-medium">
            Sign In to Submit
          </Link>
        )}
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 civic-card p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Issue Title *</label>
            <input
              required
              minLength={4}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Large pothole near Hazratganj Metro Gate 2"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Description (English, Hindi, Hinglish, or Regional) *</label>
            <textarea
              required
              minLength={8}
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g., Road par bahut bada pothole hai aur accidents ho rahe hain."
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
            <div className="mt-2 flex items-center justify-between">
              <span className="text-[11px] text-slate-500">
                AI automatically classifies category, priority, and SDG alignment on submit.
              </span>
              <button
                type="button"
                onClick={runAiAnalyze}
                disabled={analyzing || !title || !description}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-xs font-medium"
              >
                <BrainCircuit className="w-3.5 h-3.5 text-[#2563EB]" />
                {analyzing ? "Analyzing..." : "Preview AI Triage"}
              </button>
            </div>
          </div>

          {aiPreview && (
            <div className="p-3.5 rounded-lg bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800 text-xs space-y-1.5">
              <div className="flex items-center justify-between font-semibold text-blue-900 dark:text-blue-200">
                <span>AI Triage Preview ({aiPreview.provider_mode})</span>
                <span>Confidence: {Math.round(aiPreview.confidence * 100)}%</span>
              </div>
              <div>
                <strong>Category:</strong> {aiPreview.category} ({aiPreview.subcategory}) · <strong>Priority:</strong>{" "}
                {aiPreview.priority} · <strong>Suggested Dept:</strong> {aiPreview.suggested_department_label}
              </div>
              <div>
                <strong>SDG:</strong> {aiPreview.sdg_mappings.map((s) => `${s.sdg_goal} (${s.sdg_target})`).join(", ")}
                {" · "}
                <strong>Language:</strong> {aiPreview.language_detected}
              </div>
              <div className="text-[11px] text-slate-600 dark:text-slate-400">{aiPreview.disclaimer}</div>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Category (Optional AI Override)</label>
              <select
                value={categoryName}
                onChange={(e) => setCategoryName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A] text-sm"
              >
                <option value="">Auto-detect with AI</option>
                <option value="Road Infrastructure">Road Infrastructure</option>
                <option value="Sanitation & Solid Waste">Sanitation &amp; Solid Waste</option>
                <option value="Water Supply & Leakage">Water Supply &amp; Leakage</option>
                <option value="Drainage & Flooding">Drainage &amp; Flooding</option>
                <option value="Street Lighting & Power">Street Lighting &amp; Power</option>
                <option value="Public Parks & Spaces">Public Parks &amp; Spaces</option>
                <option value="Traffic & Road Safety">Traffic &amp; Road Safety</option>
                <option value="Public Health & Hazards">Public Health &amp; Hazards</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Priority (Optional AI Override)</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#10243A] text-sm"
              >
                <option value="">Auto-recommend</option>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Upload Photo / Video / Audio Evidence</label>
            <label className="flex items-center justify-center gap-2 p-4 rounded-lg border border-dashed border-slate-300 dark:border-slate-700 cursor-pointer hover:border-[#2563EB] text-xs text-slate-600 dark:text-slate-400">
              <UploadCloud className="w-4 h-4 text-[#2563EB]" />
              <span>
                {files.length > 0 ? `${files.length} file(s) selected` : "Select images, video, or audio (max 25 MB each)"}
              </span>
              <input
                type="file"
                multiple
                accept="image/*,video/*,audio/*,.pdf"
                onChange={(e) => setFiles(Array.from(e.target.files || []))}
                className="hidden"
              />
            </label>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
            <input
              type="checkbox"
              checked={anonymousPublic}
              onChange={(e) => setAnonymousPublic(e.target.checked)}
              className="rounded"
            />
            Hide my name &amp; truncate exact coordinates on public dashboards (DPDPA Privacy Mode)
          </label>

          <button
            disabled={submitting}
            type="submit"
            className="w-full py-2.5 rounded-lg bg-[#0D9488] hover:bg-[#0f766e] text-white font-semibold text-sm disabled:opacity-50"
          >
            {submitting ? "Submitting & Routing Issue..." : "Submit Civic Issue"}
          </button>
        </div>

        {/* Location Picker */}
        <div className="lg:col-span-5 civic-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm">Geographic Location</h2>
            <button
              type="button"
              onClick={detectGps}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 text-xs font-medium hover:bg-slate-200"
            >
              <LocateFixed className="w-3.5 h-3.5 text-[#2563EB]" /> Use GPS
            </button>
          </div>

          <CivicMap
            pickMode
            pickedCoords={coords}
            onPickCoords={(lat, lng) => setCoords({ lat, lng })}
            center={[coords.lat, coords.lng]}
            heightClass="h-64"
          />
          <div className="text-[11px] font-mono text-slate-500">
            Click anywhere on the map to move pin · Selected: {coords.lat}, {coords.lng}
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">City</label>
              <input
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">State Code</label>
              <input
                value={stateCode}
                onChange={(e) => setStateCode(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Landmark / Street Address</label>
            <input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="Hazratganj Crossing, Lucknow"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
          </div>
        </div>
      </form>
    </div>
  );
}

