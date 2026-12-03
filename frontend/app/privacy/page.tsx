import React from "react";

export default function PrivacyPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <h1 className="text-3xl font-bold tracking-tight">Privacy Policy &amp; DPDPA 2023 Compliance</h1>
      <div className="civic-card p-6 space-y-4 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
        <p>
          CIVIC-X is architected in alignment with India&apos;s Digital Personal Data Protection Act (DPDPA), 2023.
        </p>
        <ul className="list-disc pl-5 space-y-2">
          <li><strong>Purpose Limitation:</strong> Citizen contact details are collected solely for civic issue updates and resolution verification.</li>
          <li><strong>Public Redaction:</strong> Personal emails, phone numbers, internal administrative remarks, and anonymous reporter coordinates are never exposed in public feeds or observatory CSV exports.</li>
          <li><strong>Right to Erasure:</strong> Citizens can anonymize and delete their personal account data directly from their Citizen Portal settings via <code className="font-mono">DELETE /api/v1/auth/me</code>.</li>
        </ul>
      </div>
    </div>
  );
}

