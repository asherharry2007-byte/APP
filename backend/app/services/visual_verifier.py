"""Live headless-browser visual capture and screenshot-to-webpage consistency verifier."""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
from PIL import Image

from app.services.live_fetcher import _is_safe_public_host
from urllib.parse import urlparse

EDGE_CANDIDATES = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
)


def _find_browser_exe() -> str | None:
    for path in EDGE_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def capture_live_screenshot(url: str) -> bytes | None:
    """Capture a 1280x720 PNG screenshot of a live public URL via headless Edge/Chrome."""
    exe = _find_browser_exe()
    if not exe:
        return None
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    ok, _ = _is_safe_public_host(parsed.hostname)
    if not ok:
        return None

    tmp_dir = tempfile.mkdtemp(prefix="phishlens_shot_")
    out_path = Path(tmp_dir) / "page.png"
    try:
        cmd = [
            exe,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={tmp_dir}",
            "--window-size=1280,720",
            "--virtual-time-budget=2000",
            f"--screenshot={out_path}",
            url,
        ]
        subprocess.run(cmd, capture_output=True, timeout=22, check=False)
        if out_path.exists() and out_path.stat().st_size > 1000:
            return out_path.read_bytes()
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return None


def _rgb_hist(img: Image.Image, bins: int = 8) -> np.ndarray:
    rgb = img.convert("RGB").resize((64, 64))
    arr = np.asarray(rgb, dtype=np.int32)
    q = (arr * bins) // 256
    idx = q[:, :, 0] * (bins * bins) + q[:, :, 1] * bins + q[:, :, 2]
    hist = np.bincount(idx.ravel(), minlength=bins ** 3).astype(np.float64)
    norm = np.linalg.norm(hist)
    return hist / norm if norm > 0 else hist


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0


def _content_tokens(text: str) -> set[str]:
    stop = {
        "the", "and", "for", "with", "your", "you", "are", "this", "that", "from",
        "have", "will", "http", "https", "www", "com", "org", "net", "sign", "login",
    }
    return {
        tok
        for tok in re.findall(r"[a-z]{3,}", text.lower())
        if tok not in stop
    }


def compare_screenshot_to_live_page(
    uploaded_bytes: bytes,
    uploaded_ocr_body_text: str,
    has_browser_chrome: bool,
    live_url: str,
    live_page_text: str,
) -> dict[str, Any]:
    """
    Compare an uploaded screenshot against the real live target webpage using:
      1. Live headless Edge screenshot perceptual + color comparison (pHash, dHash, RGB hist)
      2. Content token overlap between screenshot OCR body text and live page text
    """
    live_shot_bytes = capture_live_screenshot(live_url)

    visual_sim: float | None = None
    phash_dist: int | None = None
    color_sim: float | None = None

    if live_shot_bytes:
        try:
            with Image.open(io.BytesIO(uploaded_bytes)) as raw_up, Image.open(io.BytesIO(live_shot_bytes)) as raw_live:
                up_rgb = raw_up.convert("RGB")
                live_rgb = raw_live.convert("RGB")
                # If uploaded image includes desktop/browser bars at top, crop viewport portion
                if has_browser_chrome:
                    uw, uh = up_rgb.size
                    up_rgb = up_rgb.crop((0, int(uh * 0.13), uw, int(uh * 0.96)))

                p_up = imagehash.phash(up_rgb)
                p_live = imagehash.phash(live_rgb)
                d_up = imagehash.dhash(up_rgb)
                d_live = imagehash.dhash(live_rgb)

                phash_dist = int(p_up - p_live)
                dhash_dist = int(d_up - d_live)
                color_sim = _cosine(_rgb_hist(up_rgb), _rgb_hist(live_rgb))
                p_sim = 1.0 - (phash_dist / 64.0)
                d_sim = 1.0 - (dhash_dist / 64.0)
                visual_sim = round(0.45 * p_sim + 0.30 * d_sim + 0.25 * color_sim, 4)
                color_sim = round(color_sim, 4)
        except Exception:
            pass

    # OCR-to-Live-HTML word overlap
    up_tokens = _content_tokens(uploaded_ocr_body_text)
    live_tokens = _content_tokens(live_page_text)
    text_overlap: float | None = None
    if len(up_tokens) >= 3 and len(live_tokens) >= 3:
        shared = up_tokens & live_tokens
        text_overlap = round(len(shared) / min(len(up_tokens), 12), 4)
        text_overlap = min(1.0, text_overlap)

    mismatch_detected = False
    mismatch_reason: str | None = None

    if text_overlap is not None and text_overlap < 0.25 and (
        phash_dist is None or phash_dist >= 16 or visual_sim is None or visual_sim < 0.80
    ):
        mismatch_detected = True
        mismatch_reason = (
            f"Screenshot content does not match live '{live_url}' "
            f"(text overlap={text_overlap:.0%}"
            + (f", pHash dist={phash_dist})" if phash_dist is not None else ")")
        )
    elif visual_sim is not None and visual_sim < 0.55 and (text_overlap is None or text_overlap < 0.30):
        mismatch_detected = True
        mismatch_reason = (
            f"Uploaded screenshot visually differs from live '{live_url}' "
            f"(visual similarity={visual_sim:.0%})"
        )

    return {
        "live_capture_available": live_shot_bytes is not None,
        "visual_similarity": visual_sim,
        "phash_distance": phash_dist,
        "color_similarity": color_sim,
        "text_overlap": text_overlap,
        "mismatch_detected": mismatch_detected,
        "mismatch_reason": mismatch_reason,
    }
