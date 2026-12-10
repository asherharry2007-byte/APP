"""Comprehensive end-to-end adversarial and real-world audit for PhishLens."""

from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.ml.fusion import PhishLensEngine  # noqa: E402


def main() -> None:
    eng = PhishLensEngine()

    legit_sites = [
        "https://www.amazon.in",
        "https://www.flipkart.com",
        "https://www.reddit.com",
        "https://stackoverflow.com",
        "https://www.youtube.com",
        "https://open.spotify.com",
        "https://www.onlinesbi.sbi",
        "https://www.icicibank.com",
        "https://zerodha.com",
        "https://paytm.com",
        "https://www.irctc.co.in",
        "https://www.bmsce.ac.in",
        "https://en.wikipedia.org/wiki/Phishing",
        "https://docs.python.org/3/",
        "https://discord.com/login",
        "https://chatgpt.com",
        "https://www.linkedin.com",
        "https://www.instagram.com",
        "https://www.dropbox.com",
        "https://www.apple.com",
        "https://www.microsoft.com/en-in",
        "https://accounts.google.com",
        "https://github.com/login",
        "https://www.netflix.com/in/",
        "https://www.hdfcbank.com/",
        # Non-Tranco or smaller legitimate sites (test without top-1M shield!)
        "https://fastapi.tiangolo.com/",
        "https://httpbin.org/",
    ]

    print("=== 1. LEGITIMATE SITES AUDIT (27 DIVERSE SITES) ===", flush=True)
    legit_fail = 0
    for u in legit_sites:
        r = eng.analyze(url=u, fetch_live=True)
        ba = r["brand_analysis"]
        risks = r["explanations"]["risk_signals"]
        print(
            f"{r['verdict']:10s} | {r['risk_score']:5.1f} | "
            f"url={str(r['modality_scores']['url_model']):>5s} "
            f"dom={str(r['modality_scores']['dom_model']):>5s} | "
            f"tranco={str(ba['tranco_rank']):>7s} | "
            f"org={str(ba['claimed_organization'])[:22]:22s} | "
            f"spoof={str(ba['brand_spoof_detected']):5s} | {u}",
            flush=True,
        )
        if r["verdict"] != "LEGITIMATE" or risks:
            print(f"   -> RISKS ({len(risks)}): {risks}", flush=True)
        if r["verdict"] != "LEGITIMATE":
            legit_fail += 1

    print(f"\nLegit non-LEGITIMATE count: {legit_fail}/{len(legit_sites)}", flush=True)

    # 2. Phishing Audit (OpenPhish URLs + URL-safe checks + synthetic phishing pages)
    print("\n=== 2. PHISHING URLS AUDIT (20 OPENPHISH LIVE MULTI-ENGINE) ===", flush=True)
    op_file = BACKEND_DIR / "data" / "openphish_feed.txt"
    op_urls = [ln.strip() for ln in op_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()][:20]
    phish_miss = 0
    for u in op_urls:
        # Enable live Threat Feed / DNSBL / RDAP checks without fetching unknown HTML if desired, or full analyze
        r = eng.analyze(url=u, html_override="<html></html>", fetch_live=True)
        ds = r["detection_summary"]
        print(
            f"{r['verdict']:10s} | {r['risk_score']:5.1f} | "
            f"engines={ds['flagged_total']}/{ds['total_engines']} | "
            f"url={str(r['modality_scores']['url_model']):>5s} | {u[:70]}",
            flush=True,
        )
        if r["verdict"] == "LEGITIMATE":
            phish_miss += 1
    print(f"OpenPhish missed (marked LEGITIMATE): {phish_miss}/{len(op_urls)}", flush=True)

    # 3. Edge Cases Audit (dead NXDOMAIN, redirect shortener, malformed URL, screenshot edge cases)
    print("\n=== 3. EDGE CASES AUDIT ===", flush=True)
    edge_urls = [
        "https://definitely-does-not-exist-982341.xyz/login",
        "http://192.168.1.1/admin",
        "javascript:alert(1)",
        "www.github.com/login",
    ]
    for u in edge_urls:
        r = eng.analyze(url=u, fetch_live=True)
        print(
            f"EDGE {u:50s} -> {r['verdict']:10s} ({r['risk_score']:5.1f}) "
            f"err={r['live_fetch'].get('error')} risks={[x['detail'] for x in r['explanations']['risk_signals'][:2]]}",
            flush=True,
        )


if __name__ == "__main__":
    main()
