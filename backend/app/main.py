"""Unified FastAPI backend for PhishLens & ReviewShield Trust Intelligence Platform."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ml.fusion import PhishLensEngine
from app.ml.review_engine import ReviewShieldEngine
from app.routers.reviews import create_reviews_routers

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BACKEND_DIR / "reports"
DATA_DIR = BACKEND_DIR / "data"

app = FastAPI(
    title="PhishLens × ReviewShield Unified API",
    description=(
        "Unified Multimodal Phishing & Brand-Spoof Detection + "
        "Multilingual Fake Review, AI-Authorship, Collusion Graph & Store Intelligence API"
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_private_network_access_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


_engine: PhishLensEngine | None = None
_review_engine: ReviewShieldEngine | None = None


def get_engine() -> PhishLensEngine:
    global _engine
    if _engine is None:
        _engine = PhishLensEngine()
    return _engine


def get_review_engine() -> ReviewShieldEngine:
    global _review_engine
    if _review_engine is None:
        _review_engine = ReviewShieldEngine(phishlens_engine=get_engine())
    return _review_engine


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "phishlens-reviewshield-unified-api",
        "engines": ["phishlens-multimodal", "reviewshield-nlp-collusion"],
    }


@app.post("/api/scan")
async def scan_target(
    url: Optional[str] = Form(default=None),
    html_content: Optional[str] = Form(default=None),
    fetch_live: bool = Form(default=True),
    screenshot: Optional[UploadFile] = File(default=None),
) -> dict:
    if not (url and url.strip()) and not (html_content and html_content.strip()) and screenshot is None:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one input: url, html_content, or screenshot.",
        )

    img_bytes: bytes | None = None
    if screenshot is not None:
        img_bytes = await screenshot.read()
        if len(img_bytes) > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Screenshot exceeds 5 MB limit.")

    engine = get_engine()
    return engine.analyze(
        url=url,
        html_override=html_content,
        screenshot_bytes=img_bytes,
        fetch_live=fetch_live,
    )


@app.get("/api/benchmarks")
def get_benchmarks() -> dict:
    engine = get_engine()
    return engine.get_benchmarks()


@app.get("/api/reports/{filename}")
def get_report_chart(filename: str):
    allowed = {
        "track_a_url_comparison.png",
        "track_b_ablation.png",
        "roc_curve.png",
        "feature_importance.png",
    }
    if filename not in allowed:
        raise HTTPException(status_code=404, detail="Chart not found.")
    path = REPORTS_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Chart not generated yet.")
    return FileResponse(path, media_type="image/png")


@app.get("/api/samples")
def get_sample_cases() -> dict:
    """Return real legitimate URLs and live OpenPhish threat-feed URLs for quick verification."""
    openphish_samples: list[str] = []
    op_path = DATA_DIR / "openphish_feed.txt"
    if op_path.exists():
        lines = [ln.strip() for ln in op_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        openphish_samples = lines[:4]

    return {
        "legitimate": [
            {"label": "GitHub Login", "url": "https://github.com/login"},
            {"label": "Google Accounts", "url": "https://accounts.google.com"},
            {"label": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Phishing"},
        ],
        "phishing_openphish": [
            {"label": f"Live OpenPhish #{i+1}", "url": u}
            for i, u in enumerate(openphish_samples)
        ],
    }


_reviews_api_router, _reviews_legacy_router = create_reviews_routers(get_review_engine)
app.include_router(_reviews_api_router)
app.include_router(_reviews_legacy_router)
