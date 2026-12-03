import React from "react";

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <h1 className="text-3xl font-bold tracking-tight">About CIVIC-X</h1>
      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
        CIVIC-X (Civic Intelligence &amp; Resolution Network) is an AI-assisted civic infrastructure and public accountability ecosystem built initially for Indian municipalities and designed for global civic observability.
      </p>
      <div className="civic-card p-6 space-y-3 text-sm">
        <h2 className="font-semibold text-base">Core Accountability Guarantees</h2>
        <ul className="list-disc pl-5 space-y-1.5 text-slate-600 dark:text-slate-400">
          <li>AI assists triage and classification, but never unilaterally claims an authority accepted or resolved an issue.</li>
          <li>Every resolution requires timestamped evidence and citizen verification or explicit dispute handling.</li>
          <li>Every lifecycle transition and administrative action is recorded on an append-only, hash-chained audit ledger.</li>
        </ul>
      </div>
    </div>
  );
}

