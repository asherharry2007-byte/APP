"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Network,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Store,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import type {
  CollusionGraphResult,
  PageIntelligenceResult,
  ReviewExplainResult,
  ScanDetailResult,
  ScanHistoryItem,
} from "@/types/reviewshield";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

function cleanDisplayTitle(raw: string): string {
  let text = (raw || "Scanned Product").trim();
  text = text.replace(/^Amazon\.[a-z.]+\s*:\s*Customer reviews\s*:\s*/i, "");
  text = text.replace(/^(Amazon|Flipkart|Myntra|Ajio|Nykaa|Meesho|Croma)[a-z.]*\s*:\s*/i, "");
  text = text.replace(/^Buy\s+/i, "");
  text = text.replace(/\s*[:|\-–—]\s*(Amazon|Flipkart|Myntra|Ajio|Nykaa|Trustpilot).*$/i, "");
  return text.trim() || "Scanned Product";
}

function detectPlatformBadge(url: string): string {
  try {
    const host = new URL(url).hostname.toLowerCase();
    if (host.includes("amazon.")) return "Amazon";
    if (host.includes("flipkart.")) return "Flipkart";
    if (host.includes("myntra.")) return "Myntra";
    if (host.includes("google.")) return "Google Maps";
    if (host.includes("trustpilot.")) return "Trustpilot";
    return host.replace(/^www\./, "") || "Web Store";
  } catch {
    return "Web Store";
  }
}

export default function ProductAuditPanel({
  onInspectUrlInPhishLens,
}: {
  onInspectUrlInPhishLens?: (url: string) => void;
}) {
  const [history, setHistory] = useState<ScanHistoryItem[]>([]);
  const [graph, setGraph] = useState<CollusionGraphResult | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<ScanDetailResult | null>(null);
  const [intel, setIntel] = useState<PageIntelligenceResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [shapCache, setShapCache] = useState<Record<number, ReviewExplainResult>>({});
  const [shapLoadingId, setShapLoadingId] = useState<number | null>(null);

  const loadDashboard = async () => {
    setLoading(true);
    setError(null);
    try {
      const [hRes, gRes] = await Promise.all([
        fetch(`${API_BASE}/api/reviews/scan-history`),
        fetch(`${API_BASE}/api/reviews/collusion-graph`),
      ]);
      if (!hRes.ok) throw new Error(`Failed to load scan history (${hRes.status})`);
      const hData: ScanHistoryItem[] = await hRes.json();
      setHistory(hData);
      if (gRes.ok) {
        setGraph(await gRes.json());
      }
      if (hData.length > 0 && selectedId === null) {
        setSelectedId(hData[0].id);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Unable to load product audit data from ${API_BASE}.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch(`${API_BASE}/api/reviews/scan-history`),
      fetch(`${API_BASE}/api/reviews/collusion-graph`),
    ])
      .then(async ([hRes, gRes]) => {
        if (!hRes.ok) throw new Error(`Failed to load scan history (${hRes.status})`);
        const hData: ScanHistoryItem[] = await hRes.json();
        const gData: CollusionGraphResult | null = gRes.ok ? await gRes.json() : null;
        if (cancelled) return;
        setHistory(hData);
        if (gData) setGraph(gData);
        if (hData.length > 0) {
          setSelectedId((prev) => (prev === null ? hData[0].id : prev));
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : `Unable to load product audit data from ${API_BASE}.`
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (selectedId === null) return;
    let cancelled = false;
    const loadDetail = async () => {
      setDetailLoading(true);
      try {
        const res = await fetch(`${API_BASE}/api/reviews/scan-history/${selectedId}`);
        if (!res.ok) return;
        const d: ScanDetailResult = await res.json();
        if (cancelled) return;
        setDetail(d);

        const intelRes = await fetch(`${API_BASE}/api/reviews/page-intelligence`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            product_name: cleanDisplayTitle(d.product.product_name),
            product_url: d.product.product_url,
            reviews: d.reviews.map((r) => ({
              review: r.review_text,
              reviewer_name: r.reviewer_name || "Anonymous",
              reviewer_id: r.reviewer_id || "",
              review_date: r.review_date || "",
              prediction: r.prediction || "Genuine",
              confidence: Number(r.confidence || 0.5),
            })),
          }),
        });
        if (intelRes.ok && !cancelled) {
          setIntel(await intelRes.json());
        }
      } finally {
        if (!cancelled) setDetailLoading(false);
      }
    };
    loadDetail();
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const explainStoredReview = async (reviewId: number, text: string) => {
    if (shapCache[reviewId]) return;
    setShapLoadingId(reviewId);
    try {
      const res = await fetch(`${API_BASE}/api/reviews/explain`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ review: text }),
      });
      if (res.ok) {
        const data: ReviewExplainResult = await res.json();
        setShapCache((prev) => ({ ...prev, [reviewId]: data }));
      }
    } finally {
      setShapLoadingId(null);
    }
  };

  const uniqueProducts = new Set(history.map((h) => cleanDisplayTitle(h.product_name))).size;
  const totalReviews = history.reduce((acc, h) => acc + (h.total_reviews || 0), 0);
  const totalGenuine = history.reduce((acc, h) => acc + (h.genuine || 0), 0);
  const totalDeceptive = history.reduce((acc, h) => acc + (h.deceptive || 0), 0);
  const trustRate = totalReviews > 0 ? ((totalGenuine / totalReviews) * 100).toFixed(1) : "0.0";
  const bridgeCount = graph?.bridge_reviewers.length ?? 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Product &amp; Storefront Trust Ledger
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Live telemetry from scanned e-commerce products, fused with PhishLens domain safety and alternative store price comparison.
          </p>
        </div>
        <button
          type="button"
          onClick={loadDashboard}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/80 hover:bg-slate-700 px-4 py-2 text-xs font-semibold text-slate-200 cursor-pointer self-start"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Telemetry
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/35 px-4 py-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: "Unique Products", value: uniqueProducts, note: `${history.length} total scan runs`, icon: ShoppingBag, color: "text-sky-400" },
          { label: "Reviews Audited", value: totalReviews, note: "Multilingual & PR filtered", icon: Sparkles, color: "text-indigo-400" },
          { label: "Genuine Rate", value: `${trustRate}%`, note: `${totalGenuine} verified reviews`, icon: CheckCircle2, color: "text-emerald-400" },
          { label: "Deceptive Flagged", value: totalDeceptive, note: "Bot, PR & AI-prompted", icon: ShieldAlert, color: "text-rose-400" },
          { label: "Collusion Rings", value: bridgeCount, note: "Multi-product reviewers", icon: Network, color: "text-amber-400" },
        ].map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div
              key={kpi.label}
              className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4"
            >
              <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                <span>{kpi.label}</span>
                <Icon className={`h-4 w-4 ${kpi.color}`} />
              </div>
              <p className="text-2xl font-bold font-mono text-white mt-2">
                {kpi.value}
              </p>
              <p className="text-[11px] text-slate-500 mt-0.5">{kpi.note}</p>
            </div>
          );
        })}
      </div>

      {/* Product Ledger Table */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-base font-semibold text-white">
              Audited Product Ledger
            </h2>
            <p className="text-xs text-slate-400">
              Click any scanned product row to inspect its PhishLens storefront audit, pros/cons, and SHAP review explanations.
            </p>
          </div>
          {history.length > 0 && (
            <select
              value={selectedId ?? ""}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200 focus:border-sky-500 focus:outline-none max-w-xs"
            >
              {history.map((item) => (
                <option key={item.id} value={item.id}>
                  #{item.id} · {cleanDisplayTitle(item.product_name).slice(0, 48)}
                </option>
              ))}
            </select>
          )}
        </div>

        {history.length === 0 && !loading ? (
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-6 text-center text-xs text-slate-400">
            No scanned products in database yet. Load the Chrome extension from <code className="text-sky-300">extension/</code> on Amazon, Flipkart, Myntra, or Google Maps to audit live pages.
          </div>
        ) : (
          <div className="overflow-x-auto max-h-72 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-900 border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2.5 pr-3 font-medium">Storefront</th>
                  <th className="py-2.5 px-3 font-medium">Product / Place</th>
                  <th className="py-2.5 px-3 font-medium">Audited</th>
                  <th className="py-2.5 px-3 font-medium">Genuine Score</th>
                  <th className="py-2.5 px-3 font-medium">Verdict</th>
                  <th className="py-2.5 pl-3 font-medium text-right">Page</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {history.slice(0, 20).map((item) => {
                  const genPct = item.total_reviews > 0
                    ? Math.round((item.genuine / item.total_reviews) * 100)
                    : 0;
                  const active = item.id === selectedId;
                  return (
                    <tr
                      key={item.id}
                      onClick={() => setSelectedId(item.id)}
                      className={`cursor-pointer transition ${
                        active ? "bg-sky-500/12" : "hover:bg-slate-800/40"
                      }`}
                    >
                      <td className="py-2.5 pr-3 text-slate-300 whitespace-nowrap">
                        {detectPlatformBadge(item.product_url)}
                      </td>
                      <td className="py-2.5 px-3 font-medium text-white max-w-xs truncate">
                        {cleanDisplayTitle(item.product_name)}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-slate-300">
                        {item.total_reviews}
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="flex items-center gap-2">
                          <div className="w-20 h-2 rounded-full bg-slate-800 overflow-hidden">
                            <div
                              className={`h-full rounded-full ${
                                genPct >= 75
                                  ? "bg-emerald-400"
                                  : genPct >= 50
                                  ? "bg-amber-400"
                                  : "bg-rose-400"
                              }`}
                              style={{ width: `${genPct}%` }}
                            />
                          </div>
                          <span className="font-mono text-slate-300">{genPct}%</span>
                        </div>
                      </td>
                      <td className="py-2.5 px-3 whitespace-nowrap">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-medium border ${
                            item.recommendation === "Recommended"
                              ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                              : item.recommendation.includes("Caution")
                              ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
                              : "bg-rose-500/15 text-rose-300 border-rose-500/30"
                          }`}
                        >
                          {item.recommendation}
                        </span>
                      </td>
                      <td className="py-2.5 pl-3 text-right">
                        <a
                          href={item.product_url}
                          target="_blank"
                          rel="noreferrer"
                          onClick={(e) => e.stopPropagation()}
                          className="inline-flex items-center gap-1 text-sky-400 hover:underline"
                        >
                          Open <ExternalLink className="h-3 w-3" />
                        </a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Selected Product Deep Audit */}
      {detail && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-xs text-sky-400 font-semibold">
                <span>Scan #{detail.product.id}</span>
                <span>·</span>
                <span>{detectPlatformBadge(detail.product.product_url)}</span>
              </div>
              <h3 className="text-lg font-bold text-white truncate mt-0.5">
                {cleanDisplayTitle(detail.product.product_name)}
              </h3>
            </div>
            <div className="flex flex-wrap items-center gap-2 shrink-0">
              {onInspectUrlInPhishLens && detail.product.product_url && (
                <button
                  type="button"
                  onClick={() => onInspectUrlInPhishLens(detail.product.product_url)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-sky-500 hover:bg-sky-400 px-3.5 py-2 text-xs font-semibold text-slate-950 cursor-pointer"
                >
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Deep PhishLens Scan
                </button>
              )}
              <a
                href={detail.product.product_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 hover:bg-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200"
              >
                Open Page <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>

          {detailLoading ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 text-xs text-slate-400">
              Running PhishLens storefront verification &amp; extracting buyer themes...
            </div>
          ) : (
            intel && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Storefront PhishLens Audit */}
                <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                      <ShieldCheck className="h-4 w-4 text-sky-400" />
                      Storefront Authenticity
                    </h4>
                    <span
                      className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${
                        intel.phishing.risk_level === "Safe"
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                          : intel.phishing.risk_level === "Phishing Risk"
                          ? "bg-rose-500/15 text-rose-300 border-rose-500/30"
                          : "bg-amber-500/15 text-amber-300 border-amber-500/30"
                      }`}
                    >
                      {intel.phishing.status}
                    </span>
                  </div>
                  <ul className="space-y-1.5 text-xs text-slate-300">
                    {intel.phishing.reasons.map((r, idx) => (
                      <li key={idx} className="flex items-start gap-1.5">
                        <span className="text-sky-400">•</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                  {intel.phishing.phishlens && (
                    <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-[11px] text-slate-400 space-y-1">
                      <div className="flex justify-between">
                        <span>PhishLens Verdict</span>
                        <span className="font-mono text-slate-200">
                          {intel.phishing.phishlens.verdict} ({intel.phishing.phishlens.risk_score}%)
                        </span>
                      </div>
                      {intel.phishing.phishlens.tranco_rank && (
                        <div className="flex justify-between">
                          <span>Tranco Top-1M</span>
                          <span className="font-mono text-emerald-300">
                            #{intel.phishing.phishlens.tranco_rank.toLocaleString()}
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Genuine Buyer Themes & PR Check */}
                <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-white">
                      Genuine Themes &amp; PR Check
                    </h4>
                    <span className="text-xs font-mono font-bold text-amber-300 bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 rounded-full">
                      True Score: {intel.insights.adjusted_rating} ★
                    </span>
                  </div>
                  <div className="space-y-2 text-xs">
                    <div className="flex items-start gap-2">
                      <ThumbsUp className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                      <span className="text-slate-300">
                        <strong className="text-white">Pros:</strong>{" "}
                        {intel.insights.pros.join(", ")}
                      </span>
                    </div>
                    <div className="flex items-start gap-2">
                      <ThumbsDown className="h-3.5 w-3.5 text-rose-400 shrink-0 mt-0.5" />
                      <span className="text-slate-300">
                        <strong className="text-white">Cons:</strong>{" "}
                        {intel.insights.cons.join(", ")}
                      </span>
                    </div>
                  </div>
                  <div
                    className={`rounded-xl border p-2.5 text-xs ${
                      intel.insights.burst_detected
                        ? "border-amber-500/40 bg-amber-950/30 text-amber-200"
                        : "border-emerald-500/30 bg-emerald-950/25 text-emerald-200"
                    }`}
                  >
                    {intel.insights.burst_detected ? (
                      <span className="flex items-center gap-1.5">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                        {intel.insights.burst_note}
                      </span>
                    ) : (
                      <span>✓ {intel.insights.burst_note}</span>
                    )}
                  </div>
                </div>

                {/* Alternative Verified Stores */}
                <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
                  <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Store className="h-4 w-4 text-emerald-400" />
                    Compare on Verified Stores
                  </h4>
                  <div className="space-y-2">
                    {intel.recommendations.map((s) => (
                      <a
                        key={s.domain}
                        href={s.url}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 hover:border-sky-500/50 px-3 py-2 text-xs transition"
                      >
                        <div>
                          <p className="font-semibold text-white">{s.store}</p>
                          <p className="text-[11px] text-sky-400">{s.tag}</p>
                        </div>
                        <ExternalLink className="h-3.5 w-3.5 text-slate-400" />
                      </a>
                    ))}
                  </div>
                </div>
              </div>
            )
          )}

          {/* Extracted Reviews with Inline SHAP */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
            <h4 className="text-sm font-semibold text-white">
              Extracted Reviews &amp; Per-Review SHAP Audit ({detail.reviews.length})
            </h4>
            <div className="space-y-2.5 max-h-[540px] overflow-y-auto pr-1">
              {detail.reviews.map((rev) => {
                const isGen = rev.prediction === "Genuine";
                const confPct =
                  rev.confidence <= 1 ? rev.confidence * 100 : rev.confidence;
                const shapData = shapCache[rev.id];

                return (
                  <div
                    key={rev.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 text-xs">
                        <span
                          className={`px-2 py-0.5 rounded-full font-semibold border ${
                            isGen
                              ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                              : "bg-rose-500/15 text-rose-300 border-rose-500/30"
                          }`}
                        >
                          {rev.prediction} ({confPct.toFixed(1)}%)
                        </span>
                        <span className="font-medium text-white">
                          {rev.reviewer_name || "Anonymous"}
                        </span>
                        {rev.review_date && (
                          <span className="text-slate-500">· {rev.review_date}</span>
                        )}
                      </div>

                      <button
                        type="button"
                        onClick={() => explainStoredReview(rev.id, rev.review_text)}
                        disabled={shapLoadingId === rev.id}
                        className="text-[11px] px-2.5 py-1 rounded-lg border border-slate-700 bg-slate-800 hover:border-sky-500/50 text-sky-300 cursor-pointer"
                      >
                        {shapLoadingId === rev.id
                          ? "Explaining..."
                          : shapData
                          ? "SHAP Loaded"
                          : "Explain with SHAP"}
                      </button>
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">
                      {rev.review_text}
                    </p>

                    {shapData && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-800/80 text-[11px]">
                        <div>
                          <p className="font-semibold text-rose-300 mb-1">
                            Towards Deceptive (+)
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {shapData.explanations.towards_deceptive.slice(0, 6).map((c) => (
                              <span
                                key={c.word}
                                className="px-2 py-0.5 rounded bg-rose-500/15 border border-rose-500/30 text-rose-200 font-mono"
                              >
                                {c.word} (+{c.contribution.toFixed(3)})
                              </span>
                            ))}
                          </div>
                        </div>
                        <div>
                          <p className="font-semibold text-emerald-300 mb-1">
                            Towards Genuine (-)
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {shapData.explanations.towards_genuine.slice(0, 6).map((c) => (
                              <span
                                key={c.word}
                                className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 font-mono"
                              >
                                {c.word} ({c.contribution.toFixed(3)})
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
