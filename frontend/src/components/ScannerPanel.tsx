"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cpu,
  Download,
  Eye,
  FileCode2,
  Globe,
  Info,
  MinusCircle,
  Search,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Upload,
  X,
  XCircle,
} from "lucide-react";
import type { EngineVerdict, SampleCases, ScanResult } from "@/types/phishlens";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type ResultSubTab = "detection" | "details" | "screenshot" | "features";

interface HistoryEntry {
  id: string;
  target: string;
  result: ScanResult;
  scannedAt: string;
}

function EngineStatusBadge({ status }: { status: EngineVerdict["status"] }) {
  if (status === "malicious") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-300 bg-rose-500/15 border border-rose-500/30 px-2.5 py-0.5 rounded-full shrink-0">
        <XCircle className="h-3.5 w-3.5 text-rose-400" />
        Phishing
      </span>
    );
  }
  if (status === "suspicious") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-300 bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 rounded-full shrink-0">
        <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
        Suspicious
      </span>
    );
  }
  if (status === "clean") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-300 bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-0.5 rounded-full shrink-0">
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
        Clean
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400 bg-slate-800 border border-slate-700 px-2.5 py-0.5 rounded-full shrink-0">
      <MinusCircle className="h-3.5 w-3.5 text-slate-500" />
      Unrated
    </span>
  );
}

export default function ScannerPanel({
  externalScanUrl,
}: {
  externalScanUrl?: string | null;
} = {}) {
  const [url, setUrl] = useState("");
  const [htmlContent, setHtmlContent] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [fetchLive, setFetchLive] = useState(true);
  const [screenshot, setScreenshot] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [resultTab, setResultTab] = useState<ResultSubTab>("detection");
  const [samples, setSamples] = useState<SampleCases | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  const handleFileChange = (file: File | null) => {
    setScreenshot(file);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    if (file) {
      setPreviewUrl(URL.createObjectURL(file));
    } else {
      setPreviewUrl(null);
    }
  };

  const runScan = async (
    overrideUrl?: string,
    overrideHtml?: string,
    overrideLive?: boolean
  ) => {
    const targetUrl = overrideUrl !== undefined ? overrideUrl : url;
    const targetHtml = overrideHtml !== undefined ? overrideHtml : htmlContent;
    const liveFlag = overrideLive !== undefined ? overrideLive : fetchLive;

    if (!targetUrl.trim() && !targetHtml.trim() && !screenshot) {
      setError("Enter a URL or drop a webpage screenshot to scan.");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const form = new FormData();
      if (targetUrl.trim()) form.append("url", targetUrl.trim());
      if (targetHtml.trim()) form.append("html_content", targetHtml);
      form.append("fetch_live", String(liveFlag));
      if (screenshot) form.append("screenshot", screenshot);

      const res = await fetch(`${API_BASE}/api/scan`, {
        method: "POST",
        body: form,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Scan failed (${res.status})`);
      }
      const data: ScanResult = await res.json();
      setResult(data);
      setResultTab("detection");

      const label =
        data.live_fetch.final_url ||
        targetUrl.trim() ||
        screenshot?.name ||
        "Screenshot Scan";
      setHistory((prev) => [
        {
          id: `${Date.now()}`,
          target: label,
          result: data,
          scannedAt: new Date().toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
        },
        ...prev.slice(0, 4),
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Unable to connect to PhishLens API at ${API_BASE}.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetch(`${API_BASE}/api/samples`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) setSamples(data);
      })
      .catch(() => {});

    const params = new URLSearchParams(window.location.search);
    const initialScan = params.get("scan");
    if (initialScan) {
      const liveParam = params.get("live") !== "false";
      queueMicrotask(() => {
        setUrl(initialScan);
        setFetchLive(liveParam);
        void runScan(initialScan, "", liveParam);
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (externalScanUrl) {
      queueMicrotask(() => {
        setUrl(externalScanUrl);
        setFetchLive(true);
        void runScan(externalScanUrl, "", true);
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [externalScanUrl]);

  const downloadReport = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], {
      type: "application/json",
    });
    const href = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = href;
    a.download = `phishlens-scan-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(href);
  };

  const flaggedTotal = result?.detection_summary?.flagged_total ?? 0;
  const totalEngines = result?.detection_summary?.total_engines ?? (result?.engines?.length || 0);

  const ringTheme = (() => {
    if (!result) return null;
    if (result.verdict === "PHISHING") {
      return {
        ringBorder: "border-rose-500 bg-rose-500/10 text-rose-300",
        bannerCls: "border-rose-500/40 bg-gradient-to-r from-rose-950/50 via-slate-900 to-slate-900",
        headline: `${flaggedTotal} / ${totalEngines} security engines flagged this site as phishing`,
        subline: "Dangerous phishing indicators detected across threat intelligence, ML, or identity checks.",
        badgeCls: "bg-rose-500/20 text-rose-300 border-rose-500/40",
        Icon: ShieldAlert,
      };
    }
    if (result.verdict === "SUSPICIOUS") {
      return {
        ringBorder: "border-amber-400 bg-amber-500/10 text-amber-300",
        bannerCls: "border-amber-500/40 bg-gradient-to-r from-amber-950/40 via-slate-900 to-slate-900",
        headline: `${flaggedTotal} / ${totalEngines} security engines flagged suspicious signals`,
        subline: "Proceed with caution and verify the sender and domain spelling before entering credentials.",
        badgeCls: "bg-amber-500/20 text-amber-300 border-amber-500/40",
        Icon: AlertTriangle,
      };
    }
    if (result.verdict === "NEEDS_URL") {
      return {
        ringBorder: "border-sky-400 bg-sky-500/10 text-sky-300",
        bannerCls: "border-sky-500/40 bg-gradient-to-r from-sky-950/40 via-slate-900 to-slate-900",
        headline: "Screenshot scanned — enter website URL to verify authenticity",
        subline: "No visible address-bar or QR URL was detected inside the uploaded image.",
        badgeCls: "bg-sky-500/20 text-sky-300 border-sky-500/40",
        Icon: Info,
      };
    }
    return {
      ringBorder: "border-emerald-500 bg-emerald-500/10 text-emerald-300",
      bannerCls: "border-emerald-500/35 bg-gradient-to-r from-emerald-950/35 via-slate-900 to-slate-900",
      headline:
        flaggedTotal === 0
          ? "No security engines flagged this site"
          : `${flaggedTotal} / ${totalEngines} minor notice — overall domain verified safe`,
      subline: "Live threat feeds, DNS blocklists, SSL, reputation, and ML engines indicate a legitimate site.",
      badgeCls: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
      Icon: ShieldCheck,
    };
  })();

  return (
    <div className="space-y-6">
      {/* VirusTotal-style Centered Hero Scanner */}
      <section className="rounded-2xl border border-slate-800/90 bg-slate-900/55 backdrop-blur p-6 sm:p-7 shadow-2xl">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-5">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
              Analyze suspicious URLs &amp; webpage screenshots
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 mt-1">
              Simultaneously scans across OpenPhish, Spamhaus DBL, SURBL, PhishStats, Tranco Top-1M, RDAP, SSL, URL/DOM AI, and live browser visual verification.
            </p>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runScan();
          }}
          className="space-y-4"
        >
          {/* Main Search Bar */}
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Globe className="h-4 w-4 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="Search or paste a URL (e.g., https://github.com/login or https://suspicious-site.xyz)"
                className="w-full rounded-xl border border-slate-700/90 bg-slate-950/90 pl-11 pr-10 py-3.5 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20 transition"
              />
              {url && (
                <button
                  type="button"
                  onClick={() => setUrl("")}
                  aria-label="Clear URL"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-60 px-7 py-3.5 text-sm font-semibold text-slate-950 shadow-lg shadow-sky-500/20 transition cursor-pointer shrink-0"
            >
              <Search className="h-4 w-4" />
              {loading ? "Scanning Engines..." : "Scan"}
            </button>
          </div>

          {/* Drag & Drop Screenshot Upload */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setIsDragging(false);
              const file = e.dataTransfer.files?.[0];
              if (file && file.type.startsWith("image/")) handleFileChange(file);
            }}
            className={`rounded-xl border border-dashed transition p-3.5 ${
              isDragging
                ? "border-sky-400 bg-sky-500/10"
                : "border-slate-700/80 bg-slate-950/50 hover:border-slate-600"
            }`}
          >
            {!previewUrl ? (
              <label className="flex flex-col sm:flex-row items-center justify-between gap-3 cursor-pointer">
                <div className="flex items-center gap-3">
                  <div className="h-9 w-9 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center shrink-0">
                    <Upload className="h-4 w-4 text-sky-400" />
                  </div>
                  <div>
                    <p className="text-xs font-medium text-slate-200">
                      Optional: Drop a webpage, login UI, or QR screenshot to cross-check
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Extracts address-bar URLs, QR payloads, OCR text, and compares live against the real website
                    </p>
                  </div>
                </div>
                <span className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 shrink-0">
                  Choose Screenshot
                </span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
                />
              </label>
            ) : (
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-3 min-w-0">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={previewUrl}
                    alt="Uploaded screenshot preview"
                    className="h-14 w-24 rounded-lg object-cover border border-slate-700 bg-slate-900 shrink-0"
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white truncate">
                      {screenshot?.name}
                    </p>
                    <p className="text-[11px] text-emerald-400 mt-0.5">
                      Screenshot attached — OCR, QR &amp; live visual diff ready
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleFileChange(null)}
                  className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 text-xs text-rose-300 hover:bg-rose-500/20 cursor-pointer shrink-0"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </button>
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-4">
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={fetchLive}
                  onChange={(e) => setFetchLive(e.target.checked)}
                  className="accent-sky-500 rounded"
                />
                Query live threat feeds, DNSBLs, SSL, RDAP &amp; live webpage
              </label>
              <button
                type="button"
                onClick={() => setShowAdvanced((v) => !v)}
                className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200 cursor-pointer"
              >
                <FileCode2 className="h-3.5 w-3.5" />
                {showAdvanced ? "Hide HTML override" : "Paste raw HTML"}
              </button>
            </div>
          </div>

          {showAdvanced && (
            <textarea
              rows={4}
              value={htmlContent}
              onChange={(e) => setHtmlContent(e.target.value)}
              placeholder="Optional: Paste raw HTML source for offline DOM inspection..."
              className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-slate-200 placeholder-slate-600 focus:border-sky-500 focus:outline-none"
            />
          )}
        </form>

        {/* Live Examples Strip */}
        {samples && (
          <div className="mt-5 pt-4 border-t border-slate-800/80 flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-medium text-slate-400 mr-1">
              Test live URLs:
            </span>
            {samples.legitimate.map((s) => (
              <button
                key={s.url}
                type="button"
                onClick={() => {
                  setUrl(s.url);
                  setHtmlContent("");
                  runScan(s.url, "", true);
                }}
                className="rounded-full border border-emerald-500/25 bg-emerald-500/10 hover:bg-emerald-500/20 px-3 py-1 text-xs text-emerald-300 transition cursor-pointer"
              >
                {s.label}
              </button>
            ))}
            {samples.phishing_openphish.slice(0, 2).map((s) => (
              <button
                key={s.url}
                type="button"
                onClick={() => {
                  setUrl(s.url);
                  setHtmlContent("");
                  runScan(s.url, "", true);
                }}
                className="rounded-full border border-rose-500/25 bg-rose-500/10 hover:bg-rose-500/20 px-3 py-1 text-xs text-rose-300 transition cursor-pointer"
                title={s.url}
              >
                {s.label}
              </button>
            ))}
          </div>
        )}

        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-950/40 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}
      </section>

      {/* VirusTotal-style Results Panel */}
      {result && ringTheme && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/55 overflow-hidden shadow-2xl">
          {/* Top Detection Banner */}
          <div className={`p-6 border-b border-slate-800 ${ringTheme.bannerCls}`}>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-center gap-5">
                {/* Circular Detection Score Ring */}
                <div
                  className={`h-24 w-24 rounded-full border-4 flex flex-col items-center justify-center shrink-0 shadow-inner ${ringTheme.ringBorder}`}
                >
                  {result.verdict === "NEEDS_URL" ? (
                    <>
                      <Info className="h-6 w-6" />
                      <span className="text-[10px] font-semibold mt-1 uppercase">Add URL</span>
                    </>
                  ) : (
                    <>
                      <span className="text-2xl font-bold font-mono leading-none">
                        {flaggedTotal}
                        <span className="text-sm opacity-70">/{totalEngines}</span>
                      </span>
                      <span className="text-[10px] uppercase tracking-wider opacity-80 mt-1">
                        Flagged
                      </span>
                    </>
                  )}
                </div>

                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full border ${ringTheme.badgeCls}`}
                    >
                      {result.verdict === "NEEDS_URL" ? "Link Needed" : result.verdict}
                    </span>
                    <span className="text-[11px] font-mono px-2.5 py-0.5 rounded-full bg-slate-800/90 text-slate-300 border border-slate-700">
                      Risk Index: {result.risk_score.toFixed(0)}/100
                    </span>
                    {result.brand_analysis.tranco_rank && (
                      <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-800/90 text-slate-200 border border-slate-700">
                        Tranco #{result.brand_analysis.tranco_rank.toLocaleString()}
                      </span>
                    )}
                    {result.live_fetch.rdap?.domain_age_days !== null &&
                      result.live_fetch.rdap?.domain_age_days !== undefined && (
                        <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-800/90 text-slate-200 border border-slate-700">
                          Age:{" "}
                          {result.live_fetch.rdap.domain_age_days >= 365
                            ? `${(result.live_fetch.rdap.domain_age_days / 365.25).toFixed(1)} yrs`
                            : `${result.live_fetch.rdap.domain_age_days} days`}
                        </span>
                      )}
                  </div>

                  <h2 className="text-lg sm:text-xl font-bold text-white">
                    {ringTheme.headline}
                  </h2>
                  <p className="text-xs text-slate-300">{ringTheme.subline}</p>
                  {result.live_fetch.final_url && (
                    <p className="text-xs font-mono text-sky-300 break-all pt-0.5">
                      {result.live_fetch.final_url}
                      {result.auto_url_source && (
                        <span className="ml-2 text-slate-400 font-sans">
                          (extracted from screenshot)
                        </span>
                      )}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={downloadReport}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800/90 hover:bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-200 transition cursor-pointer"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export JSON
                </button>
              </div>
            </div>
          </div>

          {/* VirusTotal-style Sub-Tabs */}
          <div className="flex items-center gap-1 px-6 pt-3 border-b border-slate-800 bg-slate-950/50 overflow-x-auto">
            {[
              { id: "detection" as ResultSubTab, label: `Detection (${totalEngines})`, icon: ShieldCheck },
              { id: "details" as ResultSubTab, label: "Details", icon: Globe },
              { id: "screenshot" as ResultSubTab, label: "Screenshot & Visual", icon: Eye },
              { id: "features" as ResultSubTab, label: "Raw ML Features", icon: Cpu },
            ].map((t) => {
              const Icon = t.icon;
              const active = resultTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setResultTab(t.id)}
                  className={`inline-flex items-center gap-1.5 px-4 py-2.5 text-xs font-semibold border-b-2 transition cursor-pointer whitespace-nowrap ${
                    active
                      ? "border-sky-400 text-sky-300"
                      : "border-transparent text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {t.label}
                </button>
              );
            })}
          </div>

          {/* Sub-Tab Content */}
          <div className="p-6">
            {resultTab === "detection" && (
              <div className="space-y-6">
                {/* Per-Engine Vendor Grid */}
                {result.engines && result.engines.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
                      Security Vendors &amp; Analysis Engines
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                      {result.engines.map((eng) => (
                        <div
                          key={eng.name}
                          className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3"
                        >
                          <div className="min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-semibold text-white">
                                {eng.name}
                              </span>
                              <span className="text-[10px] text-slate-500">
                                {eng.category}
                              </span>
                            </div>
                            <p className="text-[11px] text-slate-400 truncate mt-0.5" title={eng.detail}>
                              {eng.detail}
                            </p>
                          </div>
                          <EngineStatusBadge status={eng.status} />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Key Findings */}
                {(result.explanations.risk_signals.length > 0 ||
                  result.explanations.safety_signals.length > 0) && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-800/80">
                    <div className="space-y-2">
                      <h4 className="text-xs font-semibold text-rose-300">
                        Risk Signals ({result.explanations.risk_signals.length})
                      </h4>
                      {result.explanations.risk_signals.length > 0 ? (
                        result.explanations.risk_signals.map((sig, i) => (
                          <div
                            key={i}
                            className="flex items-start gap-2 rounded-lg border border-rose-500/20 bg-rose-950/20 px-3 py-2 text-xs"
                          >
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-400 shrink-0 mt-0.5" />
                            <span className="text-slate-200">
                              <strong className="text-rose-300">[{sig.modality}]</strong>{" "}
                              {sig.detail}
                            </span>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-slate-500">No risk signals triggered.</p>
                      )}
                    </div>

                    <div className="space-y-2">
                      <h4 className="text-xs font-semibold text-emerald-300">
                        Integrity &amp; Trust Signals ({result.explanations.safety_signals.length})
                      </h4>
                      {result.explanations.safety_signals.length > 0 ? (
                        result.explanations.safety_signals.map((msg, i) => (
                          <div
                            key={i}
                            className="flex items-start gap-2 rounded-lg border border-emerald-500/20 bg-emerald-950/15 px-3 py-2 text-xs text-emerald-200"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                            <span>{msg}</span>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-slate-500">No verified trust signals found.</p>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {resultTab === "details" && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
                  <h3 className="font-semibold text-white mb-2">HTTP &amp; Network Details</h3>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Final URL:</span>
                    <span className="font-mono text-sky-300 text-right break-all">
                      {result.live_fetch.final_url ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">HTTP Status:</span>
                    <span className="font-mono text-slate-200">
                      {result.live_fetch.status_code ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Redirects:</span>
                    <span className="font-mono text-slate-200">
                      {result.live_fetch.redirect_count}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Resolved DNS IPs:</span>
                    <span className="font-mono text-slate-200 text-right">
                      {result.live_fetch.dns_ips?.join(", ") || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Page Title:</span>
                    <span className="text-slate-200 text-right">
                      {result.live_fetch.page_title ?? "—"}
                    </span>
                  </div>
                  {result.live_fetch.redirect_chain.length > 1 && (
                    <div className="pt-2 border-t border-slate-800">
                      <span className="text-slate-400 block mb-1">Redirect Chain:</span>
                      {result.live_fetch.redirect_chain.map((hop, idx) => (
                        <p key={idx} className="font-mono text-[11px] text-slate-300 break-all">
                          {idx + 1}. {hop}
                        </p>
                      ))}
                    </div>
                  )}
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
                  <h3 className="font-semibold text-white mb-2">SSL, RDAP &amp; Identity</h3>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">SSL Valid:</span>
                    <span className="font-mono text-slate-200">
                      {result.live_fetch.tls.tls_valid ? "Yes" : "No / Unavailable"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">SSL Issuer:</span>
                    <span className="text-slate-200 text-right">
                      {result.live_fetch.tls.issuer ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">TLS Protocol:</span>
                    <span className="font-mono text-slate-200">
                      {result.live_fetch.tls.protocol ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">RDAP Registrar:</span>
                    <span className="text-slate-200 text-right">
                      {result.live_fetch.rdap?.registrar ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Registration Date:</span>
                    <span className="font-mono text-slate-200">
                      {result.live_fetch.rdap?.registration_date?.slice(0, 10) ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Claimed Brand:</span>
                    <span className="text-slate-200 font-semibold">
                      {result.brand_analysis.claimed_organization ?? "—"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-400">Official Domain(s):</span>
                    <span className="font-mono text-sky-300 text-right">
                      {result.brand_analysis.official_domains?.join(", ") || "—"}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {resultTab === "screenshot" && (
              <div className="text-xs space-y-4">
                {result.screenshot_analysis?.screenshot_valid ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                    <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2">
                      <h3 className="font-semibold text-white mb-2">OCR &amp; QR Extraction</h3>
                      <p>
                        <span className="text-slate-400">Address Bar URL(s): </span>
                        <span className="font-mono text-sky-300">
                          {result.screenshot_analysis.address_bar_urls.join(", ") || "None detected"}
                        </span>
                      </p>
                      <p>
                        <span className="text-slate-400">QR Code URL(s): </span>
                        <span className="font-mono text-amber-300">
                          {result.screenshot_analysis.qr_urls.join(", ") || "None"}
                        </span>
                      </p>
                      <p>
                        <span className="text-slate-400">Banking UI Detected: </span>
                        <span className="font-mono text-slate-200">
                          {result.screenshot_analysis.banking_ui_detected ? "Yes" : "No"}
                        </span>
                      </p>
                      <div className="pt-2 border-t border-slate-800">
                        <span className="text-slate-400 block mb-1">Extracted Page Text:</span>
                        <p className="text-slate-300 bg-slate-900/90 p-2.5 rounded-lg max-h-40 overflow-auto">
                          {result.screenshot_analysis.ocr_text || "No readable text found."}
                        </p>
                      </div>
                    </div>

                    <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2">
                      <h3 className="font-semibold text-white mb-2">
                        Live Browser Visual Diff &amp; Layout
                      </h3>
                      <p>
                        <span className="text-slate-400">Resolution: </span>
                        <span className="font-mono text-slate-200">
                          {result.screenshot_analysis.layout_metrics.resolution ?? "—"}
                        </span>
                      </p>
                      <p>
                        <span className="text-slate-400">Text Blocks / Edge Density: </span>
                        <span className="font-mono text-slate-200">
                          {result.screenshot_analysis.layout_metrics.text_blocks ?? 0} /{" "}
                          {((result.screenshot_analysis.layout_metrics.edge_density ?? 0) * 100).toFixed(1)}%
                        </span>
                      </p>
                      {result.visual_diff && (
                        <>
                          <p>
                            <span className="text-slate-400">Live Edge Capture: </span>
                            <span className="font-mono text-slate-200">
                              {result.visual_diff.live_capture_available ? "Captured" : "Timed out / N/A"}
                            </span>
                          </p>
                          <p>
                            <span className="text-slate-400">Text Content Overlap: </span>
                            <span className="font-mono text-slate-200">
                              {result.visual_diff.text_overlap !== null &&
                              result.visual_diff.text_overlap !== undefined
                                ? `${(result.visual_diff.text_overlap * 100).toFixed(1)}%`
                                : "—"}
                            </span>
                          </p>
                          <p>
                            <span className="text-slate-400">Visual Similarity / pHash Dist: </span>
                            <span className="font-mono text-slate-200">
                              {result.visual_diff.visual_similarity !== null &&
                              result.visual_diff.visual_similarity !== undefined
                                ? `${(result.visual_diff.visual_similarity * 100).toFixed(1)}%`
                                : "—"}
                              {result.visual_diff.phash_distance !== null &&
                              result.visual_diff.phash_distance !== undefined
                                ? ` (dist ${result.visual_diff.phash_distance})`
                                : ""}
                            </span>
                          </p>
                        </>
                      )}
                    </div>
                  </div>
                ) : (
                  <p className="text-slate-400">
                    No screenshot was uploaded for this scan. Drop an image in the scanner box above to inspect visual layout, OCR text, QR codes, and live site comparison.
                  </p>
                )}
              </div>
            )}

            {resultTab === "features" && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {result.features.url && (
                  <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 max-h-72 overflow-auto">
                    <p className="text-xs font-semibold text-slate-300 mb-2">
                      URL Features (34)
                    </p>
                    <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] font-mono">
                      {Object.entries(result.features.url).map(([k, v]) => (
                        <React.Fragment key={k}>
                          <span className="text-slate-400 truncate">{k}</span>
                          <span className="text-slate-200 text-right">{String(v)}</span>
                        </React.Fragment>
                      ))}
                    </div>
                  </div>
                )}
                {result.features.dom && (
                  <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 max-h-72 overflow-auto">
                    <p className="text-xs font-semibold text-slate-300 mb-2">
                      DOM Structural Features (29)
                    </p>
                    <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] font-mono">
                      {Object.entries(result.features.dom).map(([k, v]) => (
                        <React.Fragment key={k}>
                          <span className="text-slate-400 truncate">{k}</span>
                          <span className="text-slate-200 text-right">{String(v)}</span>
                        </React.Fragment>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Recent Checks Strip */}
      {history.length > 0 && (
        <section className="rounded-2xl border border-slate-800/80 bg-slate-900/40 p-5">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-300 mb-3">
            <Clock className="h-3.5 w-3.5 text-sky-400" />
            Recent Scans
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
            {history.map((item) => {
              const badgeColor =
                item.result.verdict === "PHISHING"
                  ? "text-rose-300 border-rose-500/30 bg-rose-500/10"
                  : item.result.verdict === "SUSPICIOUS"
                  ? "text-amber-300 border-amber-500/30 bg-amber-500/10"
                  : item.result.verdict === "NEEDS_URL"
                  ? "text-sky-300 border-sky-500/30 bg-sky-500/10"
                  : "text-emerald-300 border-emerald-500/30 bg-emerald-500/10";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setResult(item.result);
                    setResultTab("detection");
                  }}
                  className="text-left rounded-xl border border-slate-800 bg-slate-950/70 hover:border-slate-700 p-3 transition cursor-pointer"
                >
                  <div className="flex items-center justify-between gap-1 mb-1">
                    <span
                      className={`text-[10px] font-semibold px-1.5 py-0.5 rounded border ${badgeColor}`}
                    >
                      {item.result.verdict}
                    </span>
                    <span className="text-[10px] text-slate-500">{item.scannedAt}</span>
                  </div>
                  <p className="text-xs text-slate-200 truncate font-mono">
                    {item.target}
                  </p>
                </button>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
