"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, BookOpen, ShieldCheck } from "lucide-react";
import ArchitectureComparison from "@/components/ArchitectureComparison";
import BenchmarkDashboard from "@/components/BenchmarkDashboard";
import ScannerPanel from "@/components/ScannerPanel";

type TabId = "scanner" | "benchmarks" | "architecture";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<TabId>("scanner");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const t = params.get("tab");
    if (t === "benchmarks" || t === "architecture" || t === "scanner") {
      setActiveTab(t);
    }
  }, []);

  const tabs: Array<{
    id: TabId;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
  }> = [
    { id: "scanner", label: "Site Checker", icon: ShieldCheck },
    { id: "benchmarks", label: "Research Data", icon: BarChart3 },
    { id: "architecture", label: "How It Works", icon: BookOpen },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#070b14] text-slate-100">
      {/* Subtle top ambient gradient */}
      <div className="pointer-events-none fixed inset-x-0 top-0 h-80 bg-gradient-to-b from-sky-500/8 via-indigo-500/4 to-transparent" />

      {/* Header */}
      <header className="relative border-b border-slate-800/80 bg-[#070b14]/85 backdrop-blur-md sticky top-0 z-20">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-sky-400 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
              <ShieldCheck className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-white">
                PhishLens
              </span>
              <span className="hidden sm:inline-block ml-2 text-xs text-slate-400">
                Real-Time Website &amp; Screenshot Verifier
              </span>
            </div>
          </div>

          <nav className="flex items-center gap-1 bg-slate-900/90 p-1 rounded-xl border border-slate-800">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer ${
                    active
                      ? "bg-sky-500 text-slate-950 font-semibold shadow-sm"
                      : "text-slate-300 hover:text-white hover:bg-slate-800/80"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8">
        {activeTab === "scanner" && <ScannerPanel />}
        {activeTab === "benchmarks" && <BenchmarkDashboard />}
        {activeTab === "architecture" && <ArchitectureComparison />}
      </main>

      <footer className="relative border-t border-slate-800/60 py-5 text-center text-xs text-slate-500">
        PhishLens — Live Link, Webpage Security, Domain Age, Tranco Reputation &amp; Visual Screenshot Verification
      </footer>
    </div>
  );
}
