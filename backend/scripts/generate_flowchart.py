"""Generate Unified TrustLens (PhishLens + ReviewShield) Architecture & Benchmark Diagrams."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = BACKEND_DIR.parent / "docs" / "assets"
REPORTS_DIR = BACKEND_DIR / "reports"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def draw_box(ax, x, y, w, h, title, subtitle, fc="#eff6ff", ec="#2563eb", tc="#0f172a"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.006,rounding_size=0.022",
        facecolor=fc, edgecolor=ec, linewidth=1.6,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=9.2, fontweight="bold", color=tc)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center", fontsize=7.3, color="#334155")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.35, shrinkA=2, shrinkB=2),
    )


def generate_architecture_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(12.2, 6.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5, 0.965,
        "TrustLens (PhishLens × ReviewShield): Unified Phishing, Brand & Review Trust Architecture",
        ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0f172a",
    )

    # Row 1: Dual Clients
    draw_box(
        ax, 0.08, 0.81, 0.39, 0.10,
        "Next.js 16 Unified Dashboard (Port 3000)",
        "Site Checker | Review Analyzer | Product Audit | Collusion Graph | Research",
        fc="#f0f9ff", ec="#0284c7",
    )
    draw_box(
        ax, 0.53, 0.81, 0.39, 0.10,
        "Chrome MV3 Extension + Background Worker",
        "Popup Scanner | Shadow-DOM Copilot | Multi-Site Review & Price Extractor",
        fc="#eef2ff", ec="#4f46e5",
    )

    arrow(ax, 0.275, 0.81, 0.35, 0.72)
    arrow(ax, 0.725, 0.81, 0.65, 0.72)

    # Row 2: Unified FastAPI Gateway
    draw_box(
        ax, 0.18, 0.62, 0.64, 0.095,
        "Unified FastAPI Trust API (Port 8000)",
        "/api/scan · /api/benchmarks · /api/reviews/* (predict, explain, page-intelligence, collusion-graph, product-chat)",
        fc="#f8fafc", ec="#1e293b",
    )

    # Arrows down to 4 engines (2 PhishLens + 2 ReviewShield)
    for tx in (0.13, 0.375, 0.625, 0.87):
        arrow(ax, 0.50, 0.62, tx, 0.52)

    # Row 3: 4 Parallel Intelligence Pillars
    draw_box(
        ax, 0.02, 0.34, 0.22, 0.17,
        "1. URL, DOM & Threat Intel",
        "34 URL + 29 DOM Features\nOpenPhish, Spamhaus, SURBL\nTranco 1M & RDAP Age",
        fc="#eef2ff", ec="#4f46e5",
    )
    draw_box(
        ax, 0.265, 0.34, 0.22, 0.17,
        "2. Brand & Visual Diff",
        "Wikidata P856 / DuckDuckGo\nRapidOCR Spatial + QR\nHeadless Edge pHash/dHash",
        fc="#ecfdf5", ec="#059669",
    )
    draw_box(
        ax, 0.515, 0.34, 0.22, 0.17,
        "3. Multilingual NLP & SHAP",
        "TF-IDF + Logistic Reg.\nHindi & Kannada Fallback\nAI-Authorship & SHAP XAI",
        fc="#fff7ed", ec="#ea580c",
    )
    draw_box(
        ax, 0.76, 0.34, 0.22, 0.17,
        "4. Collusion & Store Guard",
        "NetworkX Bipartite Graph\nCosine Clones (>= 0.72)\nPR Surge & Price Advisor",
        fc="#fdf4ff", ec="#9333ea",
    )

    for sx in (0.13, 0.375, 0.625, 0.87):
        arrow(ax, sx, 0.34, 0.50, 0.24)

    # Row 4: Unified Storage & Verdict Outputs
    draw_box(
        ax, 0.04, 0.06, 0.44, 0.17,
        "PhishLens Site & Storefront Verdict",
        "0/8 to 8/8 Multi-Engine Consensus (LEGITIMATE / SUSPICIOUS / PHISHING)\nTLS/RDAP Provenance, Risk Signals & Storefront Spoof Protection",
        fc="#ecfeff", ec="#0891b2",
    )
    draw_box(
        ax, 0.52, 0.06, 0.44, 0.17,
        "ReviewShield Audit, SQLite & Copilot",
        "SQLite History (review_history.db) | Adjusted Rating, Pros/Cons\nSHAP Token Attribution, Bridge Reviewers & Verified Store Links",
        fc="#f0fdf4", ec="#16a34a",
    )

    fig.tight_layout()
    out = ASSETS_DIR / "system_architecture.png"
    fig.savefig(out, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)
    return out


def generate_reviewshield_chart() -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    # Left: ReviewShield Model & Split Comparison
    labels = [
        "Rating-Only\nLR",
        "Writer-Grouped\nCV (Honest)",
        "TF-IDF +\nRandom Forest",
        "TF-IDF +\nLinear SVM",
        "TF-IDF +\nLogistic Reg.",
    ]
    accs = [66.88, 73.26, 92.60, 94.53, 95.18]
    f1s = [75.06, 40.64, 92.20, 94.43, 94.98]
    x = np.arange(len(labels))
    w = 0.35

    b1 = ax1.bar(x - w / 2, accs, w, label="Accuracy (%)", color="#4f46e5")
    b2 = ax1.bar(x + w / 2, f1s, w, label="F1-Score (%)", color="#06b6d4")
    ax1.set_ylim(0, 112)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.2)
    ax1.set_ylabel("Score (%)", fontsize=9)
    ax1.set_title("ReviewShield DeRev2018 Model & Split Evaluation", fontsize=10.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", fontsize=8)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.2)

    # Right: Confusion Matrix (N = 311 DeRev2018 holdout)
    cm = np.array([[154, 2], [13, 142]])
    im = ax2.imshow(cm, cmap="Blues")
    ax2.set_xticks([0, 1])
    ax2.set_yticks([0, 1])
    ax2.set_xticklabels(["Predicted Deceptive", "Predicted Genuine"], fontsize=8.8)
    ax2.set_yticklabels(["Actual Deceptive", "Actual Genuine"], fontsize=8.8)
    ax2.set_title("Holdout Confusion Matrix (N = 311, Acc = 95.18%)", fontsize=10.5, fontweight="bold")
    for i in range(2):
        for j in range(2):
            val = cm[i, j]
            ax2.text(
                j, i, f"{val}",
                ha="center", va="center", fontsize=14, fontweight="bold",
                color="white" if val > 80 else "#0f172a",
            )
    fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)

    fig.tight_layout()
    out = REPORTS_DIR / "reviewshield_benchmarks.png"
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)
    return out


if __name__ == "__main__":
    generate_architecture_diagram()
    generate_reviewshield_chart()
