import React from "react";
import Link from "next/link";

export function Footer() {
  return (
    <footer className="border-t border-slate-200 dark:border-slate-800 bg-[#10243A] text-slate-300 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-4 gap-8 text-sm">
        <div>
          <div className="text-white font-bold text-base tracking-wide">CIVIC-X</div>
          <p className="mt-2 text-xs text-slate-400 leading-relaxed">
            Civic Intelligence &amp; Resolution Network. Independent public accountability infrastructure built for transparent governance.
          </p>
        </div>
        <div>
          <div className="text-white font-semibold mb-2">Platform</div>
          <ul className="space-y-1.5 text-xs">
            <li><Link href="/explore" className="hover:text-white">Explore Civic Issues</Link></li>
            <li><Link href="/observatory" className="hover:text-white">Global Civic Observatory</Link></li>
            <li><Link href="/sdg" className="hover:text-white">UN SDG Intelligence</Link></li>
            <li><Link href="/citizen/report" className="hover:text-white">Report an Issue</Link></li>
          </ul>
        </div>
        <div>
          <div className="text-white font-semibold mb-2">Portals</div>
          <ul className="space-y-1.5 text-xs">
            <li><Link href="/citizen" className="hover:text-white">Citizen Dashboard</Link></li>
            <li><Link href="/government" className="hover:text-white">Government Department Portal</Link></li>
            <li><Link href="/admin" className="hover:text-white">Administration &amp; Audit Ledger</Link></li>
            <li><Link href="/login" className="hover:text-white">Sign In / Register</Link></li>
          </ul>
        </div>
        <div>
          <div className="text-white font-semibold mb-2">Governance &amp; Privacy</div>
          <ul className="space-y-1.5 text-xs">
            <li><Link href="/about" className="hover:text-white">About &amp; Institutional Model</Link></li>
            <li><Link href="/privacy" className="hover:text-white">Privacy Policy (DPDPA 2023)</Link></li>
            <li><Link href="/terms" className="hover:text-white">Terms &amp; Disclaimers</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 py-4 px-4 text-center text-xs text-slate-400">
        CIVIC-X is an independent civic platform and does not claim official UN or government endorsement without explicit institutional authorization.
      </div>
    </footer>
  );
}

