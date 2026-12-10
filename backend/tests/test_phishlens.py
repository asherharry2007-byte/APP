"""Unit and integration tests for PhishLens multimodal phishing detection."""

from __future__ import annotations

import io
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.features.dom_features import extract_dom_features  # noqa: E402
from app.features.screenshot_ui import analyze_screenshot_ui  # noqa: E402
from app.features.url_features import extract_url_features, heuristic_baseline_score  # noqa: E402
from app.main import app  # noqa: E402
from app.services.internet_intel import lookup_tranco_rank, verify_domain_and_brand_live  # noqa: E402
from app.services.live_fetcher import _is_safe_public_host  # noqa: E402


def _render_ui_screenshot(address_bar: str, body_lines: list[str], footer: str = "") -> bytes:
    """Render a realistic webpage screenshot PNG in memory for testing OCR/UI analysis."""
    img = Image.new("RGB", (1100, 680), (248, 250, 252))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=22)
    draw.rectangle([0, 0, 1100, 80], fill=(226, 232, 240))
    draw.text((40, 26), address_bar, fill=(15, 23, 42), font=font)
    y = 140
    for line in body_lines:
        draw.text((60, y), line, fill=(15, 23, 42), font=font)
        y += 55
    if footer:
        draw.text((60, 610), footer, fill=(71, 85, 105), font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_url_feature_extraction_and_malformed_url():
    feats = extract_url_features("https://paypal.login-evil.xyz/auth/verify?id=42")
    assert feats["brand_in_non_root"] == 1
    assert feats["suspicious_tld"] == 1
    assert feats["sensitive_keyword_count"] >= 2
    assert feats["url_shannon_entropy"] > 3.0

    bad_feats = extract_url_features("http://[not-an-ip]/login")
    assert bad_feats["url_length"] > 0

    score, reasons = heuristic_baseline_score(feats)
    assert score > 0.4
    assert len(reasons) >= 2


def test_dom_feature_extraction_external_form_and_links():
    html = """
    <html>
      <head><title>PayPal Account Verification</title><meta name="viewport" content="width=device-width"></head>
      <body>
        <form action="https://evil-stealer.tk/post.php" method="POST">
          <input type="hidden" name="t" value="1">
          <input type="password" name="pw">
          <button type="submit">Verify</button>
        </form>
        <a href="#">Help</a>
        <a href="javascript:void(0)">Privacy</a>
      </body>
    </html>
    """
    dom = extract_dom_features(html, "https://fake-login.xyz/signin")
    assert dom["HasExternalFormSubmit"] == 1
    assert dom["HasPasswordField"] == 1
    assert dom["HasHiddenFields"] == 1
    assert dom["HasSubmitButton"] == 1
    assert dom["EmptyRefRatio"] > 0.5
    assert dom["DomainTitleMatchScore"] == 0.0


def test_live_tranco_and_dynamic_brand_resolution():
    # Real Tranco Top-1M lookup (no hardcoded list)
    assert lookup_tranco_rank("netflix.com") is not None
    assert lookup_tranco_rank("zerodha.com") is not None
    # Free hosting platforms must NOT receive Tranco trust
    assert lookup_tranco_rank("firebaseapp.com", "evil.firebaseapp.com") is None

    # Dynamic live resolution for an arbitrary org not in any hardcoded list (e.g. Zerodha)
    spoof = verify_domain_and_brand_live(
        reg_domain="zerodha-kyc-update.xyz",
        host="zerodha-kyc-update.xyz",
        title_text="Zerodha Kite Login",
        has_login_or_credential_ui=True,
    )
    assert spoof["brand_spoof_detected"] is True
    assert "zerodha.com" in spoof["official_domains"]

    official = verify_domain_and_brand_live(
        reg_domain="zerodha.com",
        host="kite.zerodha.com",
        title_text="Zerodha Kite Login",
        has_login_or_credential_ui=True,
    )
    assert official["brand_verified_official"] is True
    assert official["brand_spoof_detected"] is False


def test_screenshot_ui_ocr_and_ssrf_guard():
    fake_bank_png = _render_ui_screenshot(
        "https://canarabank-kyc-alert.xyz/netbanking/login",
        [
            "Canara Bank NetBanking Login",
            "Action required: Your account will be locked immediately.",
            "Enter Customer ID, Password and OTP to verify your account:",
        ],
    )
    res_fake = analyze_screenshot_ui(fake_bank_png)
    assert res_fake["screenshot_valid"] is True
    assert res_fake["banking_ui_detected"] is True
    assert len(res_fake["address_bar_urls"]) >= 1
    assert res_fake["ui_risk_score"] >= 0.7

    for blocked in ("localhost", "127.0.0.1", "10.0.0.1", "169.254.169.254", "192.168.1.1"):
        ok, _ = _is_safe_public_host(blocked)
        assert ok is False


def test_fastapi_endpoints_end_to_end():
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    b_data = client.get("/api/benchmarks").json()
    assert "track_a_results" in b_data

    # Legitimate login URL verified via Tranco + live Wikidata/URL
    legit_scan = client.post(
        "/api/scan",
        data={"url": "https://github.com/login", "fetch_live": "false"},
    )
    assert legit_scan.status_code == 200
    assert legit_scan.json()["verdict"] == "LEGITIMATE"

    # Arbitrary unseen bank screenshot upload (Canara Bank) on fake domain
    fake_bank_png = _render_ui_screenshot(
        "https://canarabank-kyc-alert.xyz/login",
        [
            "Canara Bank",
            "Urgent: Update your KYC immediately or account will be locked.",
            "Customer ID Password OTP",
        ],
    )
    scan_res = client.post(
        "/api/scan",
        data={"fetch_live": "false"},
        files={"screenshot": ("fake_canara.png", fake_bank_png, "image/png")},
    )
    assert scan_res.status_code == 200
    sdata = scan_res.json()
    assert sdata["auto_url_source"] == "screenshot_address_bar"
    assert sdata["brand_analysis"]["brand_spoof_detected"] is True
    assert sdata["verdict"] == "PHISHING"
    assert sdata["risk_score"] >= 75.0

    # Cropped fake screenshot (NO address bar) uploaded alongside github.com -> caught via screenshot mismatch
    cropped_netmirror = _render_ui_screenshot(
        "",
        [
            "NetMirror - Unlimited Free Movies & TV Shows",
            "Watch latest movies and web series free",
        ],
    )
    mismatch_res = client.post(
        "/api/scan",
        data={"url": "https://github.com/login", "fetch_live": "true"},
        files={"screenshot": ("netmirror.png", cropped_netmirror, "image/png")},
    )
    assert mismatch_res.status_code == 200
    mdata = mismatch_res.json()
    assert mdata["verdict"] == "PHISHING"
    assert mdata["risk_score"] >= 70.0
