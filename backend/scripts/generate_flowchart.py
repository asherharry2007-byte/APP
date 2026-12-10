"""Generate crisp System Architecture & Data-Flow Diagram for Report and PPT."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ASSETS_DIR = Path(__file__).resolve().parents[2] / "docs" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def draw_box(ax, x, y, w, h, title, subtitle, fc="#eff6ff", ec="#2563eb", tc="#0f172a"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.006,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=1.6,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=tc)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center", fontsize=7.6, color="#334155")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4, shrinkA=2, shrinkB=2),
    )


def main():
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5, 0.96,
        "PhishLens: Multimodal VirusTotal-Style Phishing & Visual Brand-Spoof Architecture",
        ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0f172a",
    )

    # Row 1: User Input
    draw_box(ax, 0.28, 0.81, 0.44, 0.10, "User Input (Next.js Web UI)", "Target URL  |  Optional Webpage / Login / QR Screenshot  |  Optional Raw HTML", fc="#f0f9ff", ec="#0284c7")

    # Arrows down to 4 parallel processing stages
    for tx in (0.13, 0.375, 0.625, 0.87):
        arrow(ax, 0.50, 0.81, tx, 0.72)

    # Row 2: 4 Parallel Extraction & Intelligence Stages
    draw_box(ax, 0.02, 0.56, 0.22, 0.15, "1. URL Lexical & Entropy", "34 scheme-free features\nChar 3-5 N-gram TF-IDF\nHistGBM Classifier", fc="#eef2ff", ec="#4f46e5")
    draw_box(ax, 0.265, 0.56, 0.22, 0.15, "2. Safe Live Fetch & DOM", "SSRF Guard (Public IPs)\n29 HTML/DOM Features\nWAF/CAPTCHA/SPA Filter", fc="#ecfdf5", ec="#059669")
    draw_box(ax, 0.515, 0.56, 0.22, 0.15, "3. Live Threat & Web Intel", "OpenPhish, Spamhaus DBL\nSURBL, PhishStats, RDAP\nTranco 1M & Wikidata P856", fc="#fff7ed", ec="#ea580c")
    draw_box(ax, 0.76, 0.56, 0.22, 0.15, "4. Screenshot OCR & Diff", "RapidOCR Spatial Bar/Body\nOpenCV QR & Layout\nHeadless Edge Visual Diff", fc="#fdf4ff", ec="#9333ea")

    # Arrows down to Two-Stage Fusion & Consensus
    for sx in (0.13, 0.375, 0.625, 0.87):
        arrow(ax, sx, 0.56, 0.50, 0.45)

    # Row 3: Two-Stage Fusion & Multi-Engine Consensus
    draw_box(
        ax, 0.16, 0.31, 0.68, 0.13,
        "Concurrent Multi-Engine Consensus & Adaptive Two-Stage Meta-Fusion",
        "ThreadPoolExecutor parallel execution  |  Graceful WAF/offline fallback  |  Redirect-chain final target re-scoring  |  8-9 Engine Consensus",
        fc="#f8fafc", ec="#1e293b",
    )

    arrow(ax, 0.50, 0.31, 0.24, 0.21)
    arrow(ax, 0.50, 0.31, 0.76, 0.21)

    # Row 4: Decision Outputs
    draw_box(ax, 0.05, 0.06, 0.38, 0.14, "VirusTotal-Style Detection Verdict", "Flagged Counter (e.g., 0/8 Clean vs 5/8 Phishing)\nLEGITIMATE / SUSPICIOUS / PHISHING / NEEDS_URL", fc="#ecfeff", ec="#0891b2")
    draw_box(ax, 0.57, 0.06, 0.38, 0.14, "Explainability & Audit Output", "Per-Engine Vendor Grid, TLS/RDAP/DNS Details,\nOCR/Visual Diff Metrics & Exportable JSON", fc="#f0fdf4", ec="#16a34a")

    fig.tight_layout()
    out = ASSETS_DIR / "system_architecture.png"
    fig.savefig(out, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    main()
