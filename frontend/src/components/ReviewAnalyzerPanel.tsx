"use client";

import React, { useState } from "react";
import {
  Bot,
  CheckCircle2,
  Globe2,
  MessageSquareText,
  Sparkles,
  UserCheck,
  XCircle,
} from "lucide-react";
import type { ReviewExplainResult } from "@/types/reviewshield";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

const SAMPLE_REVIEWS = [
  {
    label: "Genuine Buyer",
    text: "Been using these earbuds for 3 weeks on my daily commute. Battery lasts around 6 hours with ANC on, mic is decent indoors but struggles a bit in heavy wind. Worth the price I paid during the sale.",
  },
  {
    label: "PR / Deceptive Hype",
    text: "This is the best product ever! 100% original and superb quality, just wow! Must buy, blindly go for it, mind blowing paisa vasool, exceeded my expectations in every possible way!",
  },
  {
    label: "AI-Prompted Style",
    text: "Overall, this sleek design is a true game-changer that seamlessly elevates your daily workflow. Furthermore, the build quality is a testament to unparalleled craftsmanship. In conclusion, it is a solid choice and worth every penny.",
  },
  {
    label: "Hindi (Multilingual)",
    text: "यह प्रोडक्ट बहुत खराब है, दो दिन में बैटरी खराब हो गई और पैसे बर्बाद हो गए।",
  },
];

export default function ReviewAnalyzerPanel() {
  const [reviewText, setReviewText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReviewExplainResult | null>(null);

  const analyzeReview = async (overrideText?: string) => {
    const target = (overrideText ?? reviewText).trim();
    if (!target) {
      setError("Please enter or paste a customer review to analyze.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/reviews/explain`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ review: target }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Analysis failed (${res.status})`);
      }
      const data: ReviewExplainResult = await res.json();
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Unable to connect to unified API at ${API_BASE}.`
      );
    } finally {
      setLoading(false);
    }
  };

  const shapItems = result
    ? [
        ...result.explanations.towards_deceptive.map((x) => ({
          ...x,
          direction: "deceptive" as const,
        })),
        ...result.explanations.towards_genuine.map((x) => ({
          ...x,
          direction: "genuine" as const,
        })),
      ].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
    : [];

  const maxAbsShap = shapItems.reduce(
    (m, item) => Math.max(m, Math.abs(item.contribution)),
    0.001
  );

  return (
    <div className="space-y-6">
      {/* Input Card */}
      <section className="rounded-2xl border border-slate-800/90 bg-slate-900/55 backdrop-blur p-6 sm:p-7 shadow-2xl">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
              AI Review Authenticity &amp; SHAP Analyzer
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 mt-1">
              Detects deceptive &amp; PR-agency reviews across English, Hindi &amp; Kannada, scores AI-prompted authorship, and explains token contributions via SHAP.
            </p>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            analyzeReview();
          }}
          className="space-y-4"
        >
          <textarea
            rows={5}
            value={reviewText}
            onChange={(e) => setReviewText(e.target.value)}
            placeholder="Paste any customer review (English, हिन्दी, ಕನ್ನಡ) to audit authenticity, AI-authorship, and SHAP word signals..."
            className="w-full rounded-xl border border-slate-700/90 bg-slate-950/90 p-4 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20 transition"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold">
                Try Sample:
              </span>
              {SAMPLE_REVIEWS.map((s) => (
                <button
                  key={s.label}
                  type="button"
                  onClick={() => {
                    setReviewText(s.text);
                    analyzeReview(s.text);
                  }}
                  className="text-xs px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-800/80 text-slate-300 hover:text-white hover:border-sky-500/50 transition cursor-pointer"
                >
                  {s.label}
                </button>
              ))}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-60 px-6 py-2.5 text-sm font-semibold text-slate-950 shadow-lg shadow-sky-500/20 transition cursor-pointer"
            >
              <Sparkles className="h-4 w-4" />
              {loading ? "Running NLP & SHAP..." : "Analyze Review"}
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-950/35 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}
      </section>

      {/* Results */}
      {result && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Verdict Summary */}
            <div
              className={`lg:col-span-5 rounded-2xl border p-6 space-y-4 ${
                result.prediction === "Genuine"
                  ? "border-emerald-500/40 bg-gradient-to-br from-emerald-950/35 via-slate-900 to-slate-900"
                  : "border-rose-500/40 bg-gradient-to-br from-rose-950/40 via-slate-900 to-slate-900"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-2 text-xs uppercase tracking-wider font-semibold text-slate-400">
                  <MessageSquareText className="h-4 w-4 text-sky-400" />
                  NLP Verdict
                </span>
                <span className="inline-flex items-center gap-1 text-[11px] px-2.5 py-0.5 rounded-full border border-slate-700 bg-slate-800/80 text-slate-300">
                  <Globe2 className="h-3 w-3 text-sky-400" />
                  {result.language}
                </span>
              </div>

              <div className="flex items-center gap-3">
                {result.prediction === "Genuine" ? (
                  <CheckCircle2 className="h-9 w-9 text-emerald-400 shrink-0" />
                ) : (
                  <XCircle className="h-9 w-9 text-rose-400 shrink-0" />
                )}
                <div>
                  <h2 className="text-2xl font-bold text-white">
                    {result.prediction === "Genuine"
                      ? "Genuine Review"
                      : "Potentially Deceptive"}
                  </h2>
                  <p className="text-xs text-slate-300">
                    Confidence:{" "}
                    <span className="font-mono font-semibold text-white">
                      {result.confidence.toFixed(2)}%
                    </span>
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {result.author_type === "AI-Prompted" ? (
                    <Bot className="h-4 w-4 text-amber-400" />
                  ) : (
                    <UserCheck className="h-4 w-4 text-emerald-400" />
                  )}
                  <div>
                    <p className="text-xs font-semibold text-white">
                      {result.author_type}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Stylometric authorship estimate
                    </p>
                  </div>
                </div>
                <span
                  className={`text-xs font-mono font-bold px-2.5 py-1 rounded-lg ${
                    result.author_type === "AI-Prompted"
                      ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                      : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                  }`}
                >
                  {result.ai_probability}% AI
                </span>
              </div>

              {result.translation_applied && (
                <div className="rounded-xl border border-sky-500/30 bg-sky-950/30 p-3 text-xs text-sky-200">
                  <span className="font-semibold">Translated ({result.language} → EN):</span>{" "}
                  <span className="italic">{result.translated_review}</span>
                </div>
              )}
            </div>

            {/* Probability Split */}
            <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 flex flex-col justify-between space-y-5">
              <div>
                <h3 className="text-base font-semibold text-white">
                  Calibrated Class Probability Split
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  TF-IDF (1–2 n-grams) + L2 Logistic Regression probability distribution
                </p>
              </div>

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="font-medium text-emerald-300">
                      Genuine Signal
                    </span>
                    <span className="font-mono font-bold text-white">
                      {result.probabilities.genuine.toFixed(2)}%
                    </span>
                  </div>
                  <div className="h-3 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-500 to-teal-400 rounded-full transition-all duration-500"
                      style={{ width: `${result.probabilities.genuine}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="font-medium text-rose-300">
                      Deceptive / PR Signal
                    </span>
                    <span className="font-mono font-bold text-white">
                      {result.probabilities.deceptive.toFixed(2)}%
                    </span>
                  </div>
                  <div className="h-3 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-rose-500 to-pink-400 rounded-full transition-all duration-500"
                      style={{ width: `${result.probabilities.deceptive}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 text-xs text-slate-300 leading-relaxed">
                <span className="text-slate-400 font-semibold uppercase tracking-wider text-[10px] block mb-1">
                  Audited Text
                </span>
                {result.original_review}
              </div>
            </div>
          </div>

          {/* SHAP Explainability */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="text-base font-semibold text-white">
                  SHAP Token-Level Feature Contributions
                </h3>
                <p className="text-xs text-slate-400">
                  Words and n-grams pushing the classifier toward{" "}
                  <span className="text-rose-300 font-medium">Deceptive (+)</span> vs{" "}
                  <span className="text-emerald-300 font-medium">Genuine (-)</span>
                </p>
              </div>
              <div className="flex items-center gap-4 text-[11px]">
                <span className="inline-flex items-center gap-1.5 text-rose-300">
                  <span className="h-2.5 w-2.5 rounded-sm bg-rose-500 inline-block" />
                  Towards Deceptive
                </span>
                <span className="inline-flex items-center gap-1.5 text-emerald-300">
                  <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500 inline-block" />
                  Towards Genuine
                </span>
              </div>
            </div>

            {shapItems.length === 0 ? (
              <p className="text-xs text-slate-400">
                No vocabulary tokens matched the DeRev2018 TF-IDF feature dictionary for this short text.
              </p>
            ) : (
              <div className="space-y-2.5">
                {shapItems.map((item) => {
                  const pct = Math.min(
                    100,
                    Math.max(4, (Math.abs(item.contribution) / maxAbsShap) * 100)
                  );
                  const isDec = item.direction === "deceptive";
                  return (
                    <div
                      key={`${item.word}-${item.contribution}`}
                      className="grid grid-cols-12 items-center gap-3 text-xs"
                    >
                      <div className="col-span-4 sm:col-span-3 font-mono text-slate-200 truncate text-right pr-2">
                        {item.word}
                      </div>
                      <div className="col-span-6 sm:col-span-7 h-5 rounded-md bg-slate-950/80 border border-slate-800/80 overflow-hidden flex items-center px-1">
                        <div
                          className={`h-3 rounded-sm ${
                            isDec ? "bg-rose-500" : "bg-emerald-500"
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <div
                        className={`col-span-2 font-mono text-right ${
                          isDec ? "text-rose-300" : "text-emerald-300"
                        }`}
                      >
                        {item.contribution > 0 ? "+" : ""}
                        {item.contribution.toFixed(4)}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
