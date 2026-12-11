"use client";

import React from "react";
import { ArrowRight, CheckCircle2, Cpu, Shield, XCircle } from "lucide-react";

const EXISTING_VS_PROPOSED = [
  {
    system: "Blocklist Systems (Google Safe Browsing, PhishTank)",
    limitations:
      "Reactive-only: cannot detect newly registered zero-day phishing domains until human verification or crawl indexing occurs (hours to days of exposure).",
    phishlensFix:
      "Zero-day generalization via lexical/entropy ML + DOM structural analysis + brand-spoofing detection without relying on static URL blacklists.",
  },
  {
    system: "Unimodal URL-Only ML Classifiers",
    limitations:
      "Blind to page content when attackers host cloned login forms on legitimate SaaS platforms (firebaseapp.com, framer.app, workers.dev) or URL shorteners.",
    phishlensFix:
      "Fuses URL features with live HTML/DOM inspection (external form actions, password fields, dead links, title-domain mismatch) and multi-source training to avoid path bias.",
  },
  {
    system: "Unimodal DOM-Only Scanners",
    limitations:
      "Fail completely when target servers block scrapers (Cloudflare/anti-bot) or go temporarily offline, and ignore brand logo visual spoofing.",
    phishlensFix:
      "Adaptive Graceful Degradation falls back cleanly to URL+TLS mode when DOM scraping is blocked, and supports manual HTML or screenshot upload.",
  },
  {
    system: "Black-Box Phishing Detectors",
    limitations:
      "Output an opaque 'unsafe' flag without explaining whether the issue is an external credential post, mismatched TLS certificate, or brand impersonation.",
    phishlensFix:
      "Per-modality risk breakdown plus ranked human-readable Risk & Safety Signals, Screenshot OCR/QR findings, RDAP age, and inspectable 63-feature vectors.",
  },
];

export default function ArchitectureComparison() {
  return (
    <div className="space-y-6">
      {/* Pipeline Overview */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2 mb-2">
          <Cpu className="h-5 w-5 text-sky-400" />
          PhishLens Multimodal Architecture Pipeline
        </h2>
        <p className="text-xs text-slate-400 mb-5">
          Four-stage adaptive pipeline combining independent signal modalities so evasion of one layer is caught by the remaining layers.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-stretch">
          {[
            {
              step: "Stage 1: URL & Lexical",
              desc: "34 leak-free features: Shannon entropy, subdomain depth, free-hosting abuse, punycode, obfuscation, and non-root brand tokens.",
              color: "border-sky-500/40 bg-sky-950/25",
            },
            {
              step: "Stage 2: Live DOM & TLS",
              desc: "SSRF-guarded fetcher extracts 29 structural DOM metrics (external form submit, password inputs, link ratios) + SSL cert validity.",
              color: "border-indigo-500/40 bg-indigo-950/25",
            },
            {
              step: "Stage 3: Screenshot UI & OCR",
              desc: "Spatial Neural OCR reads address-bar URLs, banking/credential fields, urgency text, QR codes, and OpenCV UI layout metrics from any screenshot.",
              color: "border-purple-500/40 bg-purple-950/25",
            },
            {
              step: "Stage 4: Adaptive Fusion",
              desc: "Calibrated fusion across available modalities with graceful fallback, brand-spoof override, and explainable risk attribution.",
              color: "border-emerald-500/40 bg-emerald-950/25",
            },
          ].map((card, i) => (
            <div key={card.step} className="flex items-center gap-2">
              <div className={`flex-1 h-full rounded-xl border p-4 ${card.color}`}>
                <p className="text-xs font-bold text-white mb-1">{card.step}</p>
                <p className="text-xs text-slate-300 leading-relaxed">{card.desc}</p>
              </div>
              {i < 3 && (
                <ArrowRight className="hidden md:block h-4 w-4 text-slate-500 shrink-0" />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Existing Systems Limitations & Novelty Matrix */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <h3 className="text-base font-semibold text-white flex items-center gap-2 mb-1">
          <Shield className="h-4 w-4 text-emerald-400" />
          Comparison with Existing Systems & Novelty Matrix
        </h3>
        <p className="text-xs text-slate-400 mb-4">
          Key limitations identified in current phishing detection approaches and how PhishLens directly addresses each gap.
        </p>

        <div className="space-y-3">
          {EXISTING_VS_PROPOSED.map((item) => (
            <div
              key={item.system}
              className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 grid grid-cols-1 lg:grid-cols-3 gap-4"
            >
              <div>
                <p className="text-xs uppercase tracking-wider text-slate-400 font-semibold">
                  Existing Approach
                </p>
                <p className="text-sm font-semibold text-white mt-1">
                  {item.system}
                </p>
              </div>
              <div className="flex items-start gap-2">
                <XCircle className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-semibold text-rose-300">Limitation</p>
                  <p className="text-xs text-slate-300 mt-0.5 leading-relaxed">
                    {item.limitations}
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-semibold text-emerald-300">
                    PhishLens Novelty
                  </p>
                  <p className="text-xs text-slate-300 mt-0.5 leading-relaxed">
                    {item.phishlensFix}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ReviewShield AI & Store Intelligence Pipeline */}
      <div className="rounded-2xl border border-indigo-500/30 bg-slate-900/60 p-6">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2 mb-2">
          <Cpu className="h-5 w-5 text-indigo-400" />
          ReviewShield AI &amp; Store Intelligence Pipeline (Integrated)
        </h2>
        <p className="text-xs text-slate-400 mb-5">
          Four-stage e-commerce trust pipeline fused directly with PhishLens domain verification and exposed via both this dashboard and the Chrome extension.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-stretch">
          {[
            {
              step: "Stage 1: Multilingual NLP",
              desc: "Calibrated TF-IDF (1–2 n-grams) + L2 Logistic Regression trained on DeRev2018 with live Hindi & Kannada translation and SHAP token attribution.",
              color: "border-indigo-500/40 bg-indigo-950/25",
            },
            {
              step: "Stage 2: AI & PR Surge Filter",
              desc: "Detects LLM-prompted reviews via sentence burstiness/buzzwords and exposes PR-agency mass-positive template surges.",
              color: "border-purple-500/40 bg-purple-950/25",
            },
            {
              step: "Stage 3: Collusion Graph",
              desc: "NetworkX bipartite Product–Reviewer graph + cosine similarity (≥ 0.72) exposing bridge accounts across scanned listings.",
              color: "border-rose-500/40 bg-rose-950/25",
            },
            {
              step: "Stage 4: PhishLens + Price",
              desc: "PhishLens URL/Tranco/OpenPhish/Brand-Spoof storefront guard paired with cross-store price comparison and live AI shopping copilot.",
              color: "border-emerald-500/40 bg-emerald-950/25",
            },
          ].map((card, i) => (
            <div key={card.step} className="flex items-center gap-2">
              <div className={`flex-1 h-full rounded-xl border p-4 ${card.color}`}>
                <p className="text-xs font-bold text-white mb-1">{card.step}</p>
                <p className="text-xs text-slate-300 leading-relaxed">{card.desc}</p>
              </div>
              {i < 3 && (
                <ArrowRight className="hidden md:block h-4 w-4 text-slate-500 shrink-0" />
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
