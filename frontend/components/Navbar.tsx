"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Building2,
  Globe2,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PlusCircle,
  ShieldCheck,
  Sun,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";

export function Navbar() {
  const { user, logout, hasRole } = useAuth();
  const pathname = usePathname();
  const [dark, setDark] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("civicx_theme");
    if (saved === "dark") {
      document.documentElement.classList.add("dark");
      setDark(true);
    }
  }, []);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("civicx_theme", next ? "dark" : "light");
  };

  const navLinks = [
    { href: "/explore", label: "Explore Issues", icon: Globe2 },
    { href: "/observatory", label: "Global Observatory", icon: Globe2 },
    { href: "/sdg", label: "SDG Intelligence", icon: ShieldCheck },
    ...(user ? [{ href: "/citizen", label: "Citizen Portal", icon: LayoutDashboard }] : []),
    ...(user && hasRole("department_officer", "field_worker", "municipal_admin")
      ? [{ href: "/government", label: "Government Portal", icon: Building2 }]
      : []),
    ...(user && hasRole("super_admin", "municipal_admin")
      ? [{ href: "/admin", label: "Admin Console", icon: ShieldCheck }]
      : []),
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 dark:border-slate-800 bg-[#10243A] text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight">
          <div className="w-8 h-8 rounded-lg bg-[#2563EB] flex items-center justify-center font-mono text-sm font-bold">
            CX
          </div>
          <div>
            <span className="text-base font-bold tracking-wide">CIVIC-X</span>
            <span className="hidden sm:inline-block ml-2 text-xs text-slate-300 font-normal">
              Civic Intelligence Network
            </span>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-1">
          {navLinks.map((item) => {
            const active = pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  active ? "bg-white/15 text-white" : "text-slate-200 hover:bg-white/10"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="p-2 rounded-md text-slate-200 hover:bg-white/10"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>

          <Link
            href="/citizen/report"
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[#0D9488] hover:bg-[#0f766e] text-white text-sm font-medium"
          >
            <PlusCircle className="w-4 h-4" />
            Report Issue
          </Link>

          {user ? (
            <div className="hidden md:flex items-center gap-2 pl-2 border-l border-white/15">
              <Link href="/citizen" className="text-xs text-slate-200 hover:text-white">
                <div className="font-medium leading-tight">{user.full_name}</div>
                <div className="text-[10px] text-teal-300 uppercase tracking-wider">
                  {user.roles[0]?.replace("_", " ")}
                </div>
              </Link>
              <button
                onClick={() => logout()}
                title="Sign out"
                className="p-1.5 rounded-md text-slate-300 hover:text-white hover:bg-white/10"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              className="px-3 py-1.5 rounded-md bg-[#2563EB] hover:bg-blue-700 text-sm font-medium"
            >
              Sign In
            </Link>
          )}

          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="lg:hidden p-2 rounded-md text-slate-200 hover:bg-white/10"
            aria-label="Menu"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="lg:hidden border-t border-white/10 bg-[#0d1d30] px-4 py-3 space-y-1">
          {navLinks.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className="block px-3 py-2 rounded-md text-sm text-slate-200 hover:bg-white/10"
            >
              {item.label}
            </Link>
          ))}
          <Link
            href="/citizen/report"
            onClick={() => setMobileOpen(false)}
            className="block px-3 py-2 rounded-md text-sm font-medium text-teal-300 hover:bg-white/10"
          >
            + Report Civic Issue
          </Link>
          {user && (
            <button
              onClick={() => {
                logout();
                setMobileOpen(false);
              }}
              className="w-full text-left px-3 py-2 rounded-md text-sm text-rose-300 hover:bg-white/10"
            >
              Sign Out ({user.email})
            </button>
          )}
        </div>
      )}
    </header>
  );
}

