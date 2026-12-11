"""Integration tests for the unified ReviewShield endpoints & PhishLens-backed storefront guard."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


def test_unified_health_and_review_endpoints():
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    hdata = health.json()
    assert hdata["status"] == "ok"
    assert "phishlens-multimodal" in hdata["engines"]
    assert "reviewshield-nlp-collusion" in hdata["engines"]

    diag = client.get("/api/reviews/model-diagnostics")
    assert diag.status_code == 200
    ddata = diag.json()
    assert ddata["metrics"]["accuracy"] > 90
    assert len(ddata["top_deceptive_features"]) > 0

    pred = client.post(
        "/api/reviews/predict",
        json={"review": "Battery backup is around 6 hours and build quality feels solid for daily office use."},
    )
    assert pred.status_code == 200
    pdata = pred.json()
    assert pdata["prediction"] in ("Genuine", "Deceptive")
    assert "ai_probability" in pdata
    assert "probabilities" in pdata

    # Legacy alias for Chrome extension compatibility
    legacy_pred = client.post(
        "/predict",
        json={"review": "Best product ever! 100% original, must buy, blindly go for it!"},
    )
    assert legacy_pred.status_code == 200

    expl = client.post(
        "/api/reviews/explain",
        json={"review": "Overall, this sleek design is a game-changer that exceeded my expectations."},
    )
    assert expl.status_code == 200
    edata = expl.json()
    assert "explanations" in edata
    assert edata["author_type"] == "AI-Prompted"


def test_storefront_intelligence_phishlens_integration_and_history():
    client = TestClient(app)

    # Suspicious typosquatted storefront should trigger both ReviewShield + PhishLens signals
    intel_bad = client.post(
        "/api/reviews/page-intelligence",
        json={
            "product_name": "Boat Rockerz 450 Headphones",
            "product_url": "http://amaz0n-offer-deal.xyz/dp/B091234567",
            "current_price": "₹299",
            "urgency_timer_detected": True,
            "deep_phish_scan": False,
            "reviews": [],
        },
    )
    assert intel_bad.status_code == 200
    bdata = intel_bad.json()
    assert bdata["phishing"]["risk_level"] == "Phishing Risk"
    assert bdata["phishing"]["phishlens"] is not None
    assert len(bdata["recommendations"]) >= 2

    # Official Amazon India storefront should verify safe
    intel_safe = client.post(
        "/api/reviews/page-intelligence",
        json={
            "product_name": "Sony WH-1000XM5",
            "product_url": "https://www.amazon.in/dp/B09XS7JWHH",
            "reviews": [],
        },
    )
    assert intel_safe.status_code == 200
    sdata = intel_safe.json()
    assert sdata["phishing"]["risk_level"] == "Safe"

    history = client.get("/api/reviews/scan-history")
    assert history.status_code == 200
    assert isinstance(history.json(), list)

    graph = client.get("/api/reviews/collusion-graph")
    assert graph.status_code == 200
    gdata = graph.json()
    assert "nodes" in gdata
    assert "bridge_reviewers" in gdata
