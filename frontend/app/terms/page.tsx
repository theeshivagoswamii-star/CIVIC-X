import React from "react";

export default function TermsPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <h1 className="text-3xl font-bold tracking-tight">Terms &amp; Disclaimers</h1>
      <div className="civic-card p-6 space-y-3 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
        <p>
          CIVIC-X is an independent civic intelligence platform. Predictive risk hotspots are statistical estimates based on historical report density and do not represent confirmed active incidents.
        </p>
        <p>
          UN Sustainable Development Goal (SDG) mappings reflect CIVIC-X&apos;s open taxonomy methodology and do not imply official United Nations certification or endorsement.
        </p>
      </div>
    </div>
  );
}

