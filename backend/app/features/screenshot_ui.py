"""Real-time Screenshot UI, Spatial OCR, Address-Bar URL, QR, and Visual Layout Analyzer."""

from __future__ import annotations

import re
from typing import Any

import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR

_OCR_ENGINE: RapidOCR | None = None

URL_PATTERN = re.compile(
    r"(?:https?://)?(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s<>\"']*)?",
    re.IGNORECASE,
)

URGENCY_PHRASES = (
    "account suspended",
    "account blocked",
    "verify your account",
    "update your kyc",
    "kyc pending",
    "kyc expired",
    "confirm your identity",
    "unauthorized login",
    "unusual activity",
    "action required",
    "immediately",
    "within 24 hours",
    "will be locked",
    "will be closed",
    "security alert",
    "update your payment",
    "billing problem",
    "reset your password",
)

CREDENTIAL_PHRASES = (
    "password",
    "passcode",
    "mpin",
    "otp",
    "one-time password",
    "cvv",
    "card number",
    "pin",
    "customer id",
    "user id",
    "netbanking",
    "pan number",
    "aadhaar",
    "ssn",
    "seed phrase",
    "recovery phrase",
)

BANKING_TERMS = (
    "netbanking",
    "internet banking",
    "mobile banking",
    "bank",
    "ifsc",
    "account number",
    "kyc",
    "beneficiary",
    "fund transfer",
    "credit card",
    "debit card",
)


def _get_ocr() -> RapidOCR:
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _extract_urls_from_text(text: str) -> list[str]:
    skip_suffixes = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf", ".css", ".js", ".html")
    normalized_text = re.sub(r"\b(https?):/(?=[^/])", r"\1://", text, flags=re.IGNORECASE)
    found: list[str] = []
    for m in URL_PATTERN.findall(normalized_text):
        cleaned = m.strip(".,;:()[]{}\"'")
        if len(cleaned) < 5:
            continue
        lower = cleaned.lower()
        if lower.endswith(skip_suffixes) or ".." in cleaned:
            continue
        if cleaned.isupper() and not lower.startswith(("http://", "https://")):
            continue
        host_part = re.sub(r"^https?://", "", lower).split("/")[0]
        tld_part = host_part.rsplit(".", 1)[-1] if "." in host_part else ""
        if not (2 <= len(tld_part) <= 6 and tld_part.isalpha()):
            continue
        if cleaned not in found:
            found.append(cleaned)

    def _rank(u: str) -> tuple[int, int]:
        lu = u.lower()
        score = 0
        if lu.startswith(("https://", "http://")):
            score += 10
        if "/" in re.sub(r"^https?://", "", lu):
            score += 5
        if "www." in lu:
            score += 4
        return (score, len(u))

    found.sort(key=_rank, reverse=True)
    return found


def _compute_visual_layout_metrics(img: np.ndarray, ocr_items: list[tuple[list[list[float]], str]]) -> dict[str, Any]:
    """Measure real OpenCV visual/UI layout properties of a webpage screenshot."""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    edges = cv2.Canny(gray, 80, 180)
    edge_density = float(np.mean(edges > 0))
    whitespace_ratio = float(np.mean(gray > 240))
    dark_ratio = float(np.mean(gray < 30))

    text_area = 0.0
    top_zone_lines = 0
    bottom_zone_lines = 0
    for box, _ in ocr_items:
        xs = [pt[0] for pt in box]
        ys = [pt[1] for pt in box]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)
        text_area += max(0.0, bw * bh)
        cy = sum(ys) / len(ys)
        if cy < 0.18 * h:
            top_zone_lines += 1
        elif cy > 0.85 * h:
            bottom_zone_lines += 1

    text_coverage = min(1.0, text_area / max(float(w * h), 1.0))

    return {
        "resolution": f"{w}x{h}",
        "edge_density": round(edge_density, 4),
        "whitespace_ratio": round(whitespace_ratio, 4),
        "dark_ratio": round(dark_ratio, 4),
        "text_coverage": round(text_coverage, 4),
        "text_blocks": len(ocr_items),
        "has_top_header_or_bar": top_zone_lines >= 1,
        "has_footer_content": bottom_zone_lines >= 1,
    }


def analyze_screenshot_ui(image_bytes: bytes) -> dict[str, Any]:
    """
    Analyze any uploaded webpage, banking login, or message screenshot using:
      1. Spatial Neural OCR (separating address bar vs page body vs footer)
      2. OpenCV QR-code detection
      3. OpenCV UI visual layout metrics
      4. Credential, urgency, and banking intent detection
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {
            "screenshot_valid": False,
            "ocr_text": "",
            "ocr_lines": [],
            "copyright_text": "",
            "address_bar_urls": [],
            "body_urls": [],
            "qr_urls": [],
            "urgency_hits": [],
            "credential_hits": [],
            "banking_ui_detected": False,
            "has_copyright_footer": False,
            "layout_metrics": {},
            "ui_risk_score": 0.0,
            "reasons": ["Uploaded file could not be decoded as an image."],
        }

    h, _w = img.shape[:2]

    # 1. QR Code detection
    qr_urls: list[str] = []
    try:
        detector = cv2.QRCodeDetector()
        ok, decoded_info, _, _ = detector.detectAndDecodeMulti(img)
        candidates = decoded_info if ok and decoded_info else []
        if not candidates:
            single, _, _ = detector.detectAndDecode(img)
            if single:
                candidates = [single]
        for payload in candidates:
            val = (payload or "").strip()
            if val and ("http://" in val.lower() or "https://" in val.lower() or "." in val):
                qr_urls.append(val)
    except Exception:
        pass

    # 2. Spatial OCR extraction
    ocr_items: list[tuple[list[list[float]], str]] = []
    top_texts: list[str] = []
    body_texts: list[str] = []
    footer_texts: list[str] = []

    try:
        ocr = _get_ocr()
        result, _ = ocr(img)
        if result:
            for item in result:
                if len(item) >= 2 and isinstance(item[1], str):
                    box = item[0]
                    txt = item[1].strip()
                    if not txt:
                        continue
                    ocr_items.append((box, txt))
                    ys = [pt[1] for pt in box]
                    cy = sum(ys) / len(ys)
                    if cy < 0.18 * h:
                        top_texts.append(txt)
                    else:
                        body_texts.append(txt)
                    if cy > 0.85 * h:
                        footer_texts.append(txt)
    except Exception:
        pass

    top_str = " ".join(top_texts)
    full_str = " ".join(top_texts + body_texts)
    footer_str = " ".join(footer_texts)
    lower_full = full_str.lower()

    address_bar_urls = _extract_urls_from_text(top_str)
    all_body_urls = _extract_urls_from_text(" ".join(body_texts))
    body_urls = [u for u in all_body_urls if u not in address_bar_urls]

    layout_metrics = _compute_visual_layout_metrics(img, ocr_items)

    urgency_hits = [p for p in URGENCY_PHRASES if p in lower_full]
    credential_hits = [p for p in CREDENTIAL_PHRASES if p in lower_full]
    banking_hits = [p for p in BANKING_TERMS if p in lower_full]
    banking_ui_detected = len(banking_hits) > 0

    has_copyright_footer = (
        ("©" in footer_str)
        or ("copyright" in footer_str.lower())
        or ("all rights reserved" in footer_str.lower())
    )

    reasons: list[str] = []
    if qr_urls:
        reasons.append(f"QR code inside screenshot points to: {qr_urls[0]}")
    if urgency_hits:
        reasons.append(f"Urgency / coercion phrasing in UI: {', '.join(urgency_hits[:3])}")
    if credential_hits:
        reasons.append(f"Sensitive credential fields visible in UI: {', '.join(credential_hits[:4])}")
    if banking_ui_detected and not has_copyright_footer and layout_metrics["text_blocks"] < 15:
        reasons.append("Sparse banking/login UI lacking standard legal/copyright footer navigation")

    # Continuous UI risk score from observed visual/OCR signals
    ui_risk = 0.0
    if urgency_hits:
        ui_risk += min(0.40, 0.16 * len(urgency_hits))
    if credential_hits:
        ui_risk += min(0.30, 0.10 * len(credential_hits))
    if banking_ui_detected and (urgency_hits or not has_copyright_footer):
        ui_risk += 0.15
    if qr_urls:
        ui_risk += 0.15

    ui_risk = min(max(ui_risk, 0.0), 0.95)

    return {
        "screenshot_valid": True,
        "ocr_text": full_str[:2500],
        "ocr_body_text": " ".join(body_texts)[:2500],
        "ocr_lines": body_texts[:30],
        "copyright_text": footer_str,
        "address_bar_urls": address_bar_urls[:5],
        "body_urls": body_urls[:8],
        "qr_urls": qr_urls[:5],
        "urgency_hits": urgency_hits,
        "credential_hits": credential_hits,
        "banking_ui_detected": banking_ui_detected,
        "has_copyright_footer": has_copyright_footer,
        "layout_metrics": layout_metrics,
        "ui_risk_score": round(ui_risk, 4),
        "reasons": reasons,
    }
