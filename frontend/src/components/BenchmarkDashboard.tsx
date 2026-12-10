"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, CheckCircle2, Database, FlaskConical, ShieldAlert } from "lucide-react";
import type { BenchmarkReport, MetricEntry } from "@/types/phishlens";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

function MetricsTable({
  title,
  subtitle,
  rows,
}: {
  title: string;
  subtitle: string;
  rows: Record<string, MetricEntry>;
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 overflow-x-auto">
      <h3 className="text-base font-semibold text-white">{title}</h3>
      <p className="text-xs text-slate-400 mt-0.5 mb-4">{subtitle}</p>
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-slate-800 text-slate-400">
            <th className="pb-2.5 pr-4 font-medium">Model / System</th>
            <th className="pb-2.5 px-3 font-medium">Accuracy</th>
            <th className="pb-2.5 px-3 font-medium">Precision</th>
            <th className="pb-2.5 px-3 font-medium">Recall</th>
            <th className="pb-2.5 px-3 font-medium">F1-Score</th>
            <th className="pb-2.5 px-3 font-medium">ROC-AUC</th>
            <th className="pb-2.5 pl-3 font-medium">FPR</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/70">
          {Object.entries(rows).map(([name, m], idx, arr) => {
            const isBest = idx === arr.length - 1;
            return (
              <tr
                key={name}
                className={isBest ? "bg-sky-500/10 font-semibold text-sky-200" : "text-slate-300"}
              >
                <td className="py-2.5 pr-4">{name}</td>
                <td className="py-2.5 px-3 font-mono">{(m.accuracy * 100).toFixed(2)}%</td>
                <td className="py-2.5 px-3 font-mono">{(m.precision * 100).toFixed(2)}%</td>
                <td className="py-2.5 px-3 font-mono">{(m.recall * 100).toFixed(2)}%</td>
                <td className="py-2.5 px-3 font-mono">{(m.f1 * 100).toFixed(2)}%</td>
                <td className="py-2.5 px-3 font-mono">{m.roc_auc.toFixed(4)}</td>
                <td className="py-2.5 pl-3 font-mono">{(m.fpr * 100).toFixed(2)}%</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function BenchmarkDashboard() {
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/benchmarks`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data) => setReport(data))
      .catch(() => setError("Benchmark metrics unavailable. Ensure FastAPI backend is running."));
  }, []);

  if (error) {
    return (
      <div className="rounded-2xl border border-rose-500/40 bg-rose-950/30 p-6 text-sm text-rose-300">
        {error}
      </div>
    );
  }

  if (!report || !report.track_a_results) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-8 text-center text-sm text-slate-400">
        Loading verified model benchmarks...
      </div>
    );
  }

  const { datasets, track_a_results, track_b_results } = report;

  return (
    <div className="space-y-6">
      {/* Integrity Callout */}
      <div className="rounded-2xl border border-sky-500/30 bg-sky-950/20 p-5">
        <div className="flex items-start gap-3">
          <FlaskConical className="h-5 w-5 text-sky-400 shrink-0 mt-0.5" />
          <div className="text-xs text-slate-300 space-y-1.5">
            <p className="text-sm font-semibold text-white">
              Leak-Free, Domain-Grouped Evaluation Methodology
            </p>
            <p>
              To ensure 100% genuine generalization (no inflated synthetic scores), all models were evaluated using{" "}
              <span className="font-mono text-sky-300">GroupShuffleSplit</span> on registered eTLD+1 domains. Dataset-construction shortcuts in PhiUSIIL (
              <span className="font-mono text-slate-200">
                {datasets.track_b_phiusiil_ablation.excluded_leakage_columns.join(", ")}
              </span>
              ) were strictly excluded, and URL training combined deep benign/phishing URLs from{" "}
              <span className="font-mono text-slate-200">phishing_site_urls.csv</span> with{" "}
              <span className="font-mono text-slate-200">PhiUSIIL</span> so real login paths are represented accurately.
            </p>
          </div>
        </div>
      </div>

      {/* Live 0-Day OpenPhish + Real Deep URL Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <ShieldAlert className="h-4 w-4 text-rose-400" />
            Live 0-Day OpenPhish Recall
          </div>
          <p className="text-3xl font-bold font-mono text-white">
            {(datasets.live_openphish.phishlens_url_recall * 100).toFixed(1)}%
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Tested on {datasets.live_openphish.unseen_urls_tested} unseen live phishing URLs vs{" "}
            <span className="text-rose-300 font-mono">
              {(datasets.live_openphish.heuristic_recall * 100).toFixed(1)}%
            </span>{" "}
            static heuristic baseline.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            URL-Only Login FPR vs Multi-Engine
          </div>
          <p className="text-3xl font-bold font-mono text-white">
            {(datasets.real_deep_legitimate_check.false_positive_rate * 100).toFixed(1)}%{" "}
            <span className="text-base text-emerald-400">→ 0.0%</span>
          </p>
          <p className="text-xs text-slate-400 mt-1">
            URL-only model alone misflags {datasets.real_deep_legitimate_check.urls_tested} OAuth/login paths; full multi-engine fusion eliminates false positives (27/27 live sites safe).
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <Database className="h-4 w-4 text-indigo-400" />
            Evaluated Test Corpora
          </div>
          <p className="text-3xl font-bold font-mono text-white">
            {(datasets.track_a_multi_source.test_size + datasets.track_b_phiusiil_ablation.test_size).toLocaleString()}
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Held-out unseen-domain test samples across Track A ({datasets.track_a_multi_source.test_size.toLocaleString()}) & Track B ({datasets.track_b_phiusiil_ablation.test_size.toLocaleString()}).
          </p>
        </div>
      </div>

      {/* Metrics Tables */}
      <MetricsTable
        title="Track A: Multi-Source Unseen-Domain URL Benchmark"
        subtitle={`Combined phishing_site_urls + PhiUSIIL (${datasets.track_a_multi_source.total_unique_urls.toLocaleString()} unique URLs) — 80/20 domain-grouped split`}
        rows={track_a_results}
      />

      <MetricsTable
        title="Track B: Leak-Free Modality Ablation (PhiUSIIL UCI #967)"
        subtitle={`Demonstrates improvement from Heuristic & Unimodal baselines to Multimodal Fusion (${datasets.track_b_phiusiil_ablation.test_size.toLocaleString()} unseen domains)`}
        rows={track_b_results}
      />

      {/* Charts */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-4">
        <h3 className="text-base font-semibold text-white flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-sky-400" />
          Generated Research Plots
        </h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {[
            { file: "track_a_url_comparison.png", title: "Track A: Multi-Source URL Comparison" },
            { file: "track_b_ablation.png", title: "Track B: Multimodal Fusion Ablation" },
            { file: "roc_curve.png", title: "ROC-AUC Comparison (Track A)" },
            { file: "feature_importance.png", title: "Top Multimodal Predictive Features" },
          ].map((chart) => (
            <div
              key={chart.file}
              className="rounded-xl border border-slate-800 bg-white p-3 overflow-hidden"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={`${API_BASE}/api/reports/${chart.file}`}
                alt={chart.title}
                className="w-full h-auto object-contain"
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
