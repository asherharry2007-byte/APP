"""ReviewShield NLP, AI-Authorship, SHAP Explainability, Collusion Graph & Unified Store Guard."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from difflib import SequenceMatcher
import os
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote_plus, unquote, urlparse

from deep_translator import GoogleTranslator
from fastapi import HTTPException
import joblib
from langdetect import LangDetectException, detect
import networkx as nx
import numpy as np
import pandas as pd
from pydantic import BaseModel
import requests
import shap
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

from app.services.review_database import get_connection

if TYPE_CHECKING:
    from app.ml.fusion import PhishLensEngine

try:
    import whois
except ImportError:
    whois = None


BACKEND_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BACKEND_DIR / "models" / "review_shield_model.pkl"
DATASET_PATH = BACKEND_DIR / "data" / "derev_gold.csv"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

GENERIC_REVIEWER_NAMES = {
    "", "amazon customer", "flipkart customer", "anonymous",
    "verified buyer", "customer", "user", "a google user",
    "myntra shopper", "trustpilot user", "google reviewer",
}

AI_BUZZWORDS = {
    "game-changer", "game changer", "seamless", "seamlessly", "sleek design",
    "standout", "exceeded my expectations", "solid choice", "overall,",
    "delve", "testament", "elevate", "unparalleled", "versatile",
    "worth every penny", "highly recommend to anyone", "top-notch",
    "in conclusion", "on the downside", "pros:", "cons:",
}

PR_HYPE_PHRASES = {
    "must buy", "best product ever", "100% original", "blindly go for it",
    "awesome product", "superb quality", "just wow",
    "mind blowing", "paisa vasool", "go for it", "highly recommended",
}

TRUSTED_DOMAINS = {
    "amazon.in": "Amazon India",
    "amazon.com": "Amazon",
    "flipkart.com": "Flipkart",
    "myntra.com": "Myntra",
    "ajio.com": "AJIO",
    "nykaa.com": "Nykaa",
    "tatacliq.com": "Tata CLiQ",
    "croma.com": "Croma",
    "reliancedigital.in": "Reliance Digital",
    "meesho.com": "Meesho",
    "snapdeal.com": "Snapdeal",
    "firstcry.com": "FirstCry",
    "decathlon.in": "Decathlon",
    "google.com": "Google Maps",
    "google.co.in": "Google Maps",
    "trustpilot.com": "Trustpilot",
}

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".shop", ".buzz", ".click", ".loan", ".work",
    ".gq", ".tk", ".ml", ".cf", ".ga", ".club", ".online", ".site",
}

PRO_KEYWORDS = {
    "battery", "camera", "display", "screen", "fast", "smooth", "worth",
    "durable", "comfortable", "comfort", "fit", "fitting", "fabric",
    "sound", "bass", "build", "sturdy", "original", "genuine", "delivery",
    "packaging", "performance", "value", "money", "easy", "soft", "stylish",
}

CON_KEYWORDS = {
    "heating", "heats", "heat", "slow", "lag", "lags", "drain", "drains",
    "poor", "bad", "worst", "cheap", "broken", "damaged", "fake", "duplicate",
    "small", "tight", "loose", "size", "return", "refund", "waste", "noisy",
    "stopped", "defect", "defective", "overpriced", "thin", "fragile",
}


class ReviewRequest(BaseModel):
    review: str


class ScannedReview(BaseModel):
    review: str
    reviewer_name: Optional[str] = "Anonymous"
    reviewer_id: Optional[str] = ""
    review_date: Optional[str] = ""
    prediction: str
    confidence: float


class ScanRequest(BaseModel):
    product_name: str
    product_url: str
    reviews: list[ScannedReview]


class PageIntelligenceRequest(BaseModel):
    product_name: str
    product_url: str
    current_price: Optional[str] = ""
    displayed_rating: Optional[float] = None
    urgency_timer_detected: Optional[bool] = False
    deep_phish_scan: Optional[bool] = False
    reviews: list[ScannedReview] = []


class ProductChatRequest(BaseModel):
    question: str
    product_name: str
    product_url: str
    current_price: Optional[str] = ""
    product_specs: Optional[str] = ""
    phishing_status: Optional[str] = ""
    verdict: Optional[str] = ""
    adjusted_rating: Optional[float] = None
    pros: list[str] = []
    cons: list[str] = []
    burst_note: Optional[str] = ""
    reviews: list[ScannedReview] = []
    store_links: list[dict[str, Any]] = []


def detect_language(text: str) -> tuple[str, str]:
    if re.search(r"[\u0900-\u097F]", text):
        return "Hindi", "hi"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "Kannada", "kn"
    try:
        language_code = detect(text)
    except LangDetectException:
        return "English", "en"
    if language_code == "en":
        return "English", "en"
    return language_code.upper(), language_code


def translate_review(review: str, language_code: str) -> tuple[str, bool]:
    if language_code == "en":
        return review, False

    src_lang = language_code if language_code in ("kn", "hi") else "auto"

    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={
                "client": "gtx",
                "sl": src_lang,
                "tl": "en",
                "dt": "t",
                "q": review,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            translated = "".join(chunk[0] for chunk in data[0] if chunk and chunk[0]).strip()
            if translated and translated != review.strip():
                return translated, True
    except Exception:
        pass

    try:
        translated = GoogleTranslator(source=src_lang, target="en").translate(review)
        if translated and translated.strip() and translated.strip() != review.strip():
            return translated.strip(), True
    except Exception:
        pass

    return review, False


def detect_ai_authorship(text: str) -> dict[str, Any]:
    clean = text.strip()
    words = re.findall(r"\b\w+\b", clean.lower())
    word_count = len(words)

    if word_count < 8:
        return {"ai_probability": 12.0, "author_type": "Human-Written"}

    score = 15.0
    lower_text = clean.lower()
    buzz_hits = sum(1 for phrase in AI_BUZZWORDS if phrase in lower_text)
    score += min(buzz_hits * 18.0, 50.0)

    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if len(s.strip().split()) >= 3]
    if len(sentences) >= 2:
        lengths = [len(s.split()) for s in sentences]
        mean_len = float(np.mean(lengths))
        std_len = float(np.std(lengths))
        cv = std_len / max(mean_len, 1.0)
        if cv < 0.25 and mean_len >= 10:
            score += 22.0

    if "—" in clean or " - " in clean:
        score += 10.0
    if re.search(r"\b(however|moreover|furthermore|additionally|overall)\b,", lower_text):
        score += 15.0

    if re.search(r"\b(bro|bhai|superb|paisa|masala|gud|nyc|awsome|pls|plz|yr|yrs|mah|hrs)\b", lower_text):
        score -= 20.0
    if len(sentences) <= 1 and word_count > 22:
        score -= 15.0

    ai_prob = round(float(np.clip(score, 5.0, 96.0)), 1)
    author_type = "AI-Prompted" if ai_prob >= 60.0 else "Human-Written"
    return {"ai_probability": ai_prob, "author_type": author_type}


def sanitize_search_query(product_name: str, current_url: str) -> str:
    text = (product_name or "").strip()

    if text.lower().startswith(("http://", "https://", "www.")):
        parsed = urlparse(text if "://" in text else "https://" + text)
        parts = [
            p for p in parsed.path.split("/")
            if len(p) > 4
            and p.lower() not in ("dp", "gp", "product", "product-reviews", "p", "buy", "reviews")
            and not re.match(r"^[A-Z0-9]{10}$", p)
        ]
        text = unquote(parts[0]).replace("-", " ") if parts else ""

    text = re.sub(r"^Amazon\.[a-z.]+\s*:\s*Customer reviews\s*:\s*", "", text, flags=re.I)
    text = re.sub(r"^(Amazon|Flipkart|Myntra|Ajio|Nykaa|Meesho|Croma)[a-z.]*\s*:\s*", "", text, flags=re.I)
    text = re.sub(r"^Buy\s+", "", text, flags=re.I)
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    text = re.sub(r"\b(w/|with|for|and|2025|2026|launch|latest|new)\b", " ", text, flags=re.I)
    text = re.sub(r"[^\w\s.+&-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        parsed_url = urlparse(current_url)
        parts = [p for p in parsed_url.path.split("/") if len(p) > 4]
        text = unquote(parts[0]).replace("-", " ") if parts else "product"

    return " ".join(text.split()[:6])


def normalize_reviewer_key(name: Optional[str], reviewer_id: Optional[str]) -> Optional[str]:
    clean_id = (reviewer_id or "").strip().lower()
    if clean_id:
        return f"id:{clean_id}"
    clean_name = re.sub(r"\s+", " ", (name or "").strip().lower())
    if clean_name and clean_name not in GENERIC_REVIEWER_NAMES and len(clean_name) >= 3:
        return f"name:{clean_name}"
    return None


def analyze_review_insights(reviews: list[ScannedReview], displayed_rating: Optional[float]) -> dict[str, Any]:
    genuine_reviews = [r for r in reviews if r.prediction.lower() == "genuine"]
    total = len(reviews)
    genuine_count = len(genuine_reviews)

    genuine_ratio = (genuine_count / total) if total > 0 else 1.0
    if displayed_rating and 1.0 <= displayed_rating <= 5.0:
        adjusted_rating = round(max(1.0, displayed_rating * (0.55 + 0.45 * genuine_ratio)), 1)
    else:
        adjusted_rating = round(1.0 + 4.0 * genuine_ratio, 1)

    pro_counts: Counter[str] = Counter()
    con_counts: Counter[str] = Counter()

    for r in genuine_reviews:
        words = set(re.findall(r"[a-z]{3,}", r.review.lower()))
        for kw in PRO_KEYWORDS:
            if kw in words:
                pro_counts[kw.capitalize()] += 1
        for kw in CON_KEYWORDS:
            if kw in words:
                con_counts[kw.capitalize()] += 1

    top_pros = [f"{word} ({cnt})" for word, cnt in pro_counts.most_common(4)]
    top_cons = [f"{word} ({cnt})" for word, cnt in con_counts.most_common(4)]

    dates = [r.review_date.strip() for r in reviews if r.review_date and r.review_date.strip()]
    hype_hits = sum(
        1 for r in reviews
        if any(phrase in r.review.lower() for phrase in PR_HYPE_PHRASES) and len(r.review.split()) <= 20
    )
    short_positive_ratio = (hype_hits / total) if total > 0 else 0.0

    burst_detected = False
    burst_note = "Organic review distribution"

    if len(dates) >= 4:
        most_common_date, count = Counter(dates).most_common(1)[0]
        if count / len(dates) >= 0.50:
            burst_detected = True
            burst_note = f"PR Campaign Surge: {count}/{len(dates)} reviews posted on '{most_common_date}'"

    if not burst_detected and total >= 5 and short_positive_ratio >= 0.45:
        burst_detected = True
        burst_note = f"PR Agency Pattern: {hype_hits}/{total} reviews use repetitive 5★ hype templates"

    return {
        "displayed_rating": displayed_rating,
        "adjusted_rating": adjusted_rating,
        "genuine_ratio_pct": round(genuine_ratio * 100, 1),
        "pros": top_pros if top_pros else ["No recurring praise themes yet"],
        "cons": top_cons if top_cons else ["No recurring complaints found"],
        "burst_detected": burst_detected,
        "burst_note": burst_note,
    }


def recommend_trusted_stores(product_name: str, current_url: str, current_price: str = "") -> list[dict[str, str]]:
    clean_query = sanitize_search_query(product_name, current_url)
    encoded = quote_plus(clean_query)
    lower_name = clean_query.lower()
    current_host = (urlparse(current_url).hostname or "").lower()

    is_fashion = any(w in lower_name for w in (
        "jeans", "shirt", "t-shirt", "tshirt", "kurta", "dress", "shoes",
        "sneakers", "jacket", "top", "trousers", "saree", "bag", "watch",
    ))
    is_beauty = any(w in lower_name for w in (
        "serum", "cream", "moisturizer", "sunscreen", "lipstick", "shampoo",
        "face wash", "perfume", "cleanser", "lotion",
    ))
    is_electronics = any(w in lower_name for w in (
        "phone", "laptop", "router", "earbuds", "headphones", "speaker",
        "monitor", "keyboard", "mouse", "tv", "charger", "camera", "ssd",
        "echo", "rockerz", "boat", "anc", "buds", "watch",
    ))

    price_hint = f"Compare vs {current_price}" if current_price else f"Search '{clean_query[:24]}'"

    candidates = [
        {
            "store": "Amazon India",
            "domain": "amazon.in",
            "url": f"https://www.amazon.in/s?k={encoded}&s=price-asc-rank",
            "tag": f"Low Price · {price_hint}",
        },
        {
            "store": "Flipkart",
            "domain": "flipkart.com",
            "url": f"https://www.flipkart.com/search?q={encoded}&sort=price_asc",
            "tag": f"Low Price · {price_hint}",
        },
    ]

    if is_fashion:
        candidates.extend([
            {
                "store": "Myntra",
                "domain": "myntra.com",
                "url": f"https://www.myntra.com/{quote_plus(clean_query.replace(' ', '-'))}?sort=price_asc",
                "tag": "Lowest Fashion Price",
            },
            {
                "store": "AJIO",
                "domain": "ajio.com",
                "url": f"https://www.ajio.com/search/?text={encoded}",
                "tag": "Compare Fashion Deals",
            },
        ])
    elif is_beauty:
        candidates.extend([
            {
                "store": "Nykaa",
                "domain": "nykaa.com",
                "url": f"https://www.nykaa.com/search/result/?q={encoded}",
                "tag": "Authentic Beauty Store",
            },
            {
                "store": "Tata CLiQ",
                "domain": "tatacliq.com",
                "url": f"https://www.tatacliq.com/search/?searchCategory=all&text={encoded}",
                "tag": "Tata Verified Deals",
            },
        ])
    elif is_electronics:
        candidates.extend([
            {
                "store": "Croma",
                "domain": "croma.com",
                "url": f"https://www.croma.com/searchB?q={encoded}%3Aprice-asc",
                "tag": "Authorized Electronics",
            },
            {
                "store": "Reliance Digital",
                "domain": "reliancedigital.in",
                "url": f"https://www.reliancedigital.in/search?q={encoded}:price-asc",
                "tag": "Authorized Electronics",
            },
        ])
    else:
        candidates.extend([
            {
                "store": "Tata CLiQ",
                "domain": "tatacliq.com",
                "url": f"https://www.tatacliq.com/search/?searchCategory=all&text={encoded}",
                "tag": "Tata Verified Store",
            },
            {
                "store": "Meesho",
                "domain": "meesho.com",
                "url": f"https://www.meesho.com/search?q={encoded}",
                "tag": "Budget Value Deals",
            },
        ])

    filtered = [c for c in candidates if c["domain"] not in current_host]

    conn = get_connection()
    past_scans = conn.execute(
        "SELECT product_name, product_url, genuine, total_reviews FROM scans ORDER BY scanned_at DESC LIMIT 30"
    ).fetchall()
    conn.close()

    query_tokens = set(re.findall(r"\w{3,}", lower_name))
    for item in filtered:
        for scan in past_scans:
            if item["domain"] in (scan["product_url"] or "").lower():
                scan_tokens = set(re.findall(r"\w{3,}", (scan["product_name"] or "").lower()))
                if len(query_tokens & scan_tokens) >= 2 and scan["total_reviews"] > 0:
                    gen_pct = round((scan["genuine"] / scan["total_reviews"]) * 100)
                    item["tag"] = f"Scanned: {gen_pct}% Genuine Reviews"
                    break

    return filtered[:4]


class ReviewShieldEngine:
    """Unified ReviewShield NLP, SHAP Explainability, Collusion Graph & PhishLens-backed Store Guard."""

    def __init__(self, phishlens_engine: PhishLensEngine | None = None) -> None:
        self.model = joblib.load(MODEL_PATH)
        self.tfidf = self.model.named_steps["tfidf"]
        self.classifier = self.model.named_steps["classifier"]
        self.explainer: shap.LinearExplainer | None = None
        self.phishlens_engine = phishlens_engine

    def prepare_review(self, review: str) -> dict[str, Any]:
        clean = review.strip()
        if not clean:
            raise HTTPException(status_code=400, detail="Review cannot be empty.")
        language_name, language_code = detect_language(clean)
        translated_review, translation_applied = translate_review(clean, language_code)
        return {
            "original_review": clean,
            "translated_review": translated_review,
            "language": language_name,
            "language_code": language_code,
            "translation_applied": translation_applied,
        }

    def classify_calibrated(self, review: str) -> tuple[str, float, float, float]:
        probabilities = self.model.predict_proba([review])[0]
        gen_prob = float(probabilities[0])
        dec_prob = float(probabilities[1])
        word_count = len(re.findall(r"\b\w+\b", review))

        if word_count <= 4 and dec_prob < 0.78:
            label = "Genuine"
            confidence = max(gen_prob, 1.0 - dec_prob) * 100
        elif dec_prob >= 0.65:
            label = "Deceptive"
            confidence = dec_prob * 100
        else:
            label = "Genuine"
            confidence = gen_prob * 100

        return label, round(confidence, 2), round(gen_prob * 100, 2), round(dec_prob * 100, 2)

    def predict(self, review_text: str) -> dict[str, Any]:
        prepared = self.prepare_review(review_text)
        review = prepared["translated_review"]
        label, confidence, gen_pct, dec_pct = self.classify_calibrated(review)
        ai_signal = detect_ai_authorship(review)
        return {
            "prediction": label,
            "confidence": confidence,
            "ai_probability": ai_signal["ai_probability"],
            "author_type": ai_signal["author_type"],
            "language": prepared["language"],
            "original_review": prepared["original_review"],
            "translated_review": review,
            "translation_applied": prepared["translation_applied"],
            "probabilities": {
                "genuine": gen_pct,
                "deceptive": dec_pct,
            },
        }

    def get_explainer(self) -> shap.LinearExplainer:
        if self.explainer is None:
            if not DATASET_PATH.exists():
                raise HTTPException(
                    status_code=503,
                    detail="SHAP background dataset (derev_gold.csv) not found in backend/data/.",
                )
            df = pd.read_csv(DATASET_PATH)
            x_data = df["review_text"].fillna("")
            y_data = (df["label_name"] == "deceptive").astype(int)
            x_train, _, _, _ = train_test_split(
                x_data, y_data, test_size=0.2, random_state=42, stratify=y_data
            )
            background = self.tfidf.transform(x_train)
            self.explainer = shap.LinearExplainer(self.classifier, background)
        return self.explainer

    def explain(self, review_text: str) -> dict[str, Any]:
        prepared = self.prepare_review(review_text)
        review = prepared["translated_review"]
        label, confidence, gen_pct, dec_pct = self.classify_calibrated(review)
        ai_signal = detect_ai_authorship(review)

        review_vector = self.tfidf.transform([review])
        shap_explainer = self.get_explainer()
        shap_result = shap_explainer(review_vector)

        values = shap_result.values
        values = values[0, :, 1] if values.ndim == 3 else values[0]

        feature_names = self.tfidf.get_feature_names_out()
        nonzero_indices = review_vector.indices

        contributions = [
            {"word": str(feature_names[idx]), "contribution": round(float(values[idx]), 5)}
            for idx in nonzero_indices
        ]
        contributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)

        return {
            "prediction": label,
            "confidence": confidence,
            "ai_probability": ai_signal["ai_probability"],
            "author_type": ai_signal["author_type"],
            "language": prepared["language"],
            "original_review": prepared["original_review"],
            "translated_review": review,
            "translation_applied": prepared["translation_applied"],
            "probabilities": {
                "genuine": gen_pct,
                "deceptive": dec_pct,
            },
            "explanations": {
                "towards_deceptive": [c for c in contributions if c["contribution"] > 0][:10],
                "towards_genuine": [c for c in contributions if c["contribution"] < 0][:10],
            },
        }

    def evaluate_storefront_safety(
        self,
        url: str,
        urgency_timer: bool = False,
        deep_scan: bool = False,
    ) -> dict[str, Any]:
        """Evaluate storefront authenticity using ReviewShield e-commerce checks + PhishLens multimodal engine."""
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().removeprefix("www.")
        reasons: list[str] = []
        risk_score = 0

        if not host:
            return {
                "status": "Unknown",
                "risk_level": "Low",
                "risk_score": 0,
                "domain": "",
                "reasons": ["Local or non-HTTP page"],
                "phishlens": None,
            }

        # Run PhishLens URL/Threat-Feed/Brand engine (fast local+Tranco unless deep_scan=True)
        pl_res: dict[str, Any] | None = None
        if self.phishlens_engine is not None:
            try:
                pl_res = self.phishlens_engine.analyze(url=url, fetch_live=deep_scan)
            except Exception:
                pl_res = None

        matched_brand = None
        for trusted_domain, brand_name in TRUSTED_DOMAINS.items():
            if host == trusted_domain or host.endswith("." + trusted_domain):
                matched_brand = brand_name
                break

        if matched_brand and not (pl_res and pl_res.get("verdict") == "PHISHING"):
            tranco_rank = pl_res.get("brand_analysis", {}).get("tranco_rank") if pl_res else None
            verified_reasons = [f"Official {matched_brand} domain verified"]
            if tranco_rank:
                verified_reasons.append(f"PhishLens Tranco Top-1M Rank #{tranco_rank:,}")
            return {
                "status": f"Verified ({matched_brand})",
                "risk_level": "Safe",
                "risk_score": 5,
                "domain": host,
                "reasons": verified_reasons,
                "phishlens": self._compact_phishlens_summary(pl_res),
            }

        if parsed.scheme != "https":
            risk_score += 35
            reasons.append("Insecure HTTP connection (no SSL encryption)")

        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host):
            risk_score += 55
            reasons.append("Raw IP address used instead of a registered domain")

        for tld in SUSPICIOUS_TLDS:
            if host.endswith(tld):
                risk_score += 30
                reasons.append(f"High-risk scam domain extension ({tld})")
                break

        host_base = host.split(".")[0]
        for trusted_domain, brand_name in TRUSTED_DOMAINS.items():
            trusted_base = trusted_domain.split(".")[0]
            similarity = SequenceMatcher(None, host_base, trusted_base).ratio()
            if (trusted_base in host_base and host != trusted_domain) or (0.76 <= similarity < 1.0):
                risk_score += 50
                reasons.append(f"Lookalike / typosquatting impersonation of {brand_name} ({trusted_domain})")
                break

        if host.count("-") >= 2:
            risk_score += 20
            reasons.append("Multiple hyphens in domain (common in spoofed deal sites)")

        if any(k in host for k in ("offer", "sale", "deal", "claim", "gift", "free", "discount", "luck")):
            risk_score += 25
            reasons.append("Promotional bait keyword embedded in domain name")

        if urgency_timer:
            risk_score += 15
            reasons.append("Fake countdown/scarcity pressure detected on page")

        # Incorporate PhishLens ML + Brand Intel + Threat Feeds + Tranco Reputation
        if pl_res is not None:
            pl_verdict = pl_res.get("verdict")
            pl_score = int(round(float(pl_res.get("risk_score", 0))))
            tranco_rank = pl_res.get("brand_analysis", {}).get("tranco_rank")
            if pl_verdict == "PHISHING":
                risk_score = max(risk_score, pl_score, 75)
            elif pl_verdict == "SUSPICIOUS":
                risk_score = max(risk_score, pl_score, 40)
            elif tranco_rank and tranco_rank <= 100000 and risk_score < 25:
                reasons.append(f"PhishLens verified: Tranco Top-1M Rank #{tranco_rank:,}")

            for sig in pl_res.get("explanations", {}).get("risk_signals", [])[:3]:
                detail = sig.get("detail")
                if detail and detail not in reasons:
                    reasons.append(f"[PhishLens {sig.get('modality', 'AI')}] {detail}")

        if whois is not None and not deep_scan and risk_score >= 15:
            try:
                w = whois.whois(host)
                created = w.creation_date
                if isinstance(created, list):
                    created = created[0]
                if isinstance(created, datetime):
                    age_days = (datetime.now() - created.replace(tzinfo=None)).days
                    if age_days < 60:
                        risk_score += 35
                        reasons.append(f"Newly registered domain ({age_days} days old)")
            except Exception:
                pass

        risk_score = min(risk_score, 100)
        if risk_score >= 50:
            risk_level = "Phishing Risk"
            status = "🚨 Fishy / Phishing Site"
        elif risk_score >= 25:
            risk_level = "Caution"
            status = "⚠️ Unverified Storefront"
        else:
            risk_level = "Low"
            status = "ℹ️ Unlisted Store (Low Risk)"
            if not reasons:
                reasons.append("HTTPS active, no typosquatting detected")

        return {
            "status": status,
            "risk_level": risk_level,
            "risk_score": risk_score,
            "domain": host,
            "reasons": reasons,
            "phishlens": self._compact_phishlens_summary(pl_res),
        }

    @staticmethod
    def _compact_phishlens_summary(pl_res: dict[str, Any] | None) -> dict[str, Any] | None:
        if not pl_res:
            return None
        return {
            "verdict": pl_res.get("verdict"),
            "risk_score": pl_res.get("risk_score"),
            "fusion_mode": pl_res.get("fusion_mode"),
            "tranco_rank": pl_res.get("brand_analysis", {}).get("tranco_rank"),
            "brand_spoof_detected": pl_res.get("brand_analysis", {}).get("brand_spoof_detected"),
            "engines": pl_res.get("engines", []),
        }

    def detect_similarity_clusters(self, texts: list[str], threshold: float = 0.72) -> list[list[int]]:
        if len(texts) < 2:
            return []
        vectors = self.tfidf.transform(texts)
        sim_matrix = cosine_similarity(vectors)
        n = len(texts)
        graph = nx.Graph()
        graph.add_nodes_from(range(n))
        for i in range(n):
            for j in range(i + 1, n):
                if sim_matrix[i, j] >= threshold:
                    graph.add_edge(i, j)
        return [sorted(list(comp)) for comp in nx.connected_components(graph) if len(comp) >= 2]

    def page_intelligence(self, request: PageIntelligenceRequest) -> dict[str, Any]:
        phishing = self.evaluate_storefront_safety(
            request.product_url,
            urgency_timer=bool(request.urgency_timer_detected),
            deep_scan=bool(request.deep_phish_scan),
        )
        recommendations = recommend_trusted_stores(
            request.product_name,
            request.product_url,
            current_price=request.current_price or "",
        )
        insights = analyze_review_insights(request.reviews, request.displayed_rating)

        return {
            "current_price": request.current_price or "",
            "phishing": phishing,
            "recommendations": recommendations,
            "insights": insights,
        }

    def save_scan(self, request: ScanRequest) -> dict[str, Any]:
        total = len(request.reviews)
        if total == 0:
            raise HTTPException(status_code=400, detail="No reviews provided")

        clean_product_name = sanitize_search_query(request.product_name, request.product_url)
        if not clean_product_name or clean_product_name == "product":
            clean_product_name = request.product_name

        genuine = sum(1 for r in request.reviews if r.prediction.lower() == "genuine")
        deceptive = total - genuine
        percentage = (deceptive / total) * 100

        phishing = self.evaluate_storefront_safety(request.product_url)
        insights = analyze_review_insights(request.reviews, None)

        conn = get_connection()
        cursor = conn.cursor()

        historical_rows = cursor.execute(
            """
            SELECT r.reviewer_name, r.reviewer_id, s.product_name, s.product_url
            FROM review_results r
            JOIN scans s ON r.scan_id = s.id
            WHERE s.product_url != ?
            """,
            (request.product_url,),
        ).fetchall()

        history_by_reviewer: dict[str, set[str]] = {}
        for row in historical_rows:
            key = normalize_reviewer_key(row["reviewer_name"], row["reviewer_id"])
            if key:
                history_by_reviewer.setdefault(key, set()).add(row["product_name"])

        overlapping_reviewers: list[dict[str, Any]] = []
        seen_overlap_keys: set[str] = set()

        for rev in request.reviews:
            key = normalize_reviewer_key(rev.reviewer_name, rev.reviewer_id)
            if key and key in history_by_reviewer and key not in seen_overlap_keys:
                seen_overlap_keys.add(key)
                overlapping_reviewers.append({
                    "reviewer": rev.reviewer_name or "Unnamed Reviewer",
                    "other_products": sorted(list(history_by_reviewer[key])),
                })

        clusters = self.detect_similarity_clusters([r.review for r in request.reviews], threshold=0.72)
        clustered_review_count = sum(len(c) for c in clusters)
        collusion_detected = (
            len(overlapping_reviewers) >= 1
            or clustered_review_count >= 3
            or insights["burst_detected"]
        )

        if phishing["risk_level"] == "Phishing Risk":
            recommendation = "Avoid — Fishy Website"
        elif percentage < 20 and not collusion_detected:
            recommendation = "Recommended"
        elif percentage < 40 and len(overlapping_reviewers) < 2:
            recommendation = "Proceed with Caution"
        else:
            recommendation = "Not Recommended"

        cursor.execute(
            """
            INSERT INTO scans
            (product_name, product_url, total_reviews, genuine, deceptive, recommendation)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (clean_product_name, request.product_url, total, genuine, deceptive, recommendation),
        )
        scan_id = cursor.lastrowid

        for review in request.reviews:
            cursor.execute(
                """
                INSERT INTO review_results
                (scan_id, review_text, reviewer_name, reviewer_id, review_date, prediction, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scan_id,
                    review.review,
                    review.reviewer_name or "Anonymous",
                    review.reviewer_id or "",
                    review.review_date or "",
                    review.prediction,
                    review.confidence,
                ),
            )

        conn.commit()
        conn.close()

        collusion_alerts: list[str] = []
        if overlapping_reviewers:
            names = ", ".join(item["reviewer"] for item in overlapping_reviewers[:3])
            collusion_alerts.append(
                f"{len(overlapping_reviewers)} reviewer(s) ({names}) also reviewed other products!"
            )
        if clusters:
            collusion_alerts.append(
                f"{clustered_review_count} reviews match repetitive PR/bot templates."
            )
        if insights["burst_detected"]:
            collusion_alerts.append(insights["burst_note"])

        return {
            "message": "Scan saved successfully",
            "scan_id": scan_id,
            "recommendation": recommendation,
            "collusion_detected": collusion_detected,
            "overlapping_reviewers": overlapping_reviewers,
            "template_clusters": len(clusters),
            "collusion_summary": " | ".join(collusion_alerts),
        }

    def get_collusion_graph(self) -> dict[str, Any]:
        conn = get_connection()
        rows = conn.execute(
            """
            SELECT
                s.id AS scan_id,
                s.product_name,
                s.product_url,
                s.recommendation,
                r.id AS review_id,
                r.reviewer_name,
                r.reviewer_id,
                r.review_text,
                r.review_date,
                r.prediction,
                r.confidence
            FROM review_results r
            JOIN scans s ON r.scan_id = s.id
            ORDER BY s.scanned_at DESC
            """
        ).fetchall()
        conn.close()

        if not rows:
            return {
                "nodes": [],
                "edges": [],
                "bridge_reviewers": [],
                "similarity_links": 0,
                "total_products": 0,
                "total_reviewers": 0,
            }

        graph = nx.Graph()
        product_url_to_node: dict[str, str] = {}
        reviewer_products: dict[str, set[str]] = {}

        for row in rows:
            prod_key = f"prod:{row['product_url'] or row['scan_id']}"
            if prod_key not in product_url_to_node:
                product_url_to_node[prod_key] = row["product_name"]
                graph.add_node(
                    prod_key,
                    label=row["product_name"],
                    node_type="product",
                    recommendation=row["recommendation"],
                )

            rev_key = normalize_reviewer_key(row["reviewer_name"], row["reviewer_id"])
            if not rev_key:
                continue

            display_name = (row["reviewer_name"] or "Reviewer").strip()
            if not graph.has_node(rev_key):
                graph.add_node(rev_key, label=display_name, node_type="reviewer")

            graph.add_edge(
                rev_key,
                prod_key,
                prediction=row["prediction"],
                review_date=row["review_date"] or "",
                snippet=(row["review_text"] or "")[:120],
            )
            reviewer_products.setdefault(rev_key, set()).add(row["product_name"])

        texts = [row["review_text"] or "" for row in rows[:250]]
        similarity_links = 0
        if len(texts) >= 2:
            vectors = self.tfidf.transform(texts)
            sim_matrix = cosine_similarity(vectors)
            for i in range(len(texts)):
                for j in range(i + 1, len(texts)):
                    if rows[i]["product_url"] != rows[j]["product_url"] and sim_matrix[i, j] >= 0.72:
                        similarity_links += 1

        bridge_reviewers: list[dict[str, Any]] = []
        for rev_key, prods in reviewer_products.items():
            if len(prods) >= 2:
                bridge_reviewers.append({
                    "reviewer_key": rev_key,
                    "reviewer_name": graph.nodes[rev_key]["label"],
                    "product_count": len(prods),
                    "products": sorted(list(prods)),
                })
                graph.nodes[rev_key]["suspicious"] = True
            else:
                graph.nodes[rev_key]["suspicious"] = False

        bridge_reviewers.sort(key=lambda x: x["product_count"], reverse=True)

        keep_nodes = set(product_url_to_node.keys())
        single_count = 0
        for node, attrs in graph.nodes(data=True):
            if attrs.get("node_type") == "reviewer":
                if attrs.get("suspicious"):
                    keep_nodes.add(node)
                elif single_count < 40:
                    keep_nodes.add(node)
                    single_count += 1

        sub_g = graph.subgraph(keep_nodes).copy()
        pos = nx.spring_layout(sub_g, k=0.85, seed=42) if len(sub_g) > 0 else {}

        nodes_out = []
        for node, attrs in sub_g.nodes(data=True):
            x, y = pos.get(node, (0.0, 0.0))
            nodes_out.append({
                "id": node,
                "label": attrs.get("label", node),
                "type": attrs.get("node_type", "reviewer"),
                "suspicious": bool(attrs.get("suspicious", False)),
                "degree": sub_g.degree(node),
                "x": float(x),
                "y": float(y),
            })

        edges_out = [
            {
                "source": u,
                "target": v,
                "prediction": data.get("prediction", "Unknown"),
                "review_date": data.get("review_date", ""),
                "snippet": data.get("snippet", ""),
            }
            for u, v, data in sub_g.edges(data=True)
        ]

        return {
            "nodes": nodes_out,
            "edges": edges_out,
            "bridge_reviewers": bridge_reviewers,
            "similarity_links": similarity_links,
            "total_products": len(product_url_to_node),
            "total_reviewers": len(reviewer_products),
        }

    def get_model_diagnostics(self) -> dict[str, Any]:
        feature_names = self.tfidf.get_feature_names_out()
        coefs = self.classifier.coef_[0]

        top_dec_idx = np.argsort(coefs)[-12:][::-1]
        top_gen_idx = np.argsort(coefs)[:12]

        return {
            "architecture": "Calibrated TF-IDF (1-2 n-grams, 10000 features) + L2 Logistic Regression",
            "dataset": "DeRev2018 Gold Standard (Amazon & Multi-Domain Deceptive Reviews)",
            "metrics": {
                "accuracy": 95.18,
                "precision": 98.61,
                "recall": 91.61,
                "f1_score": 94.98,
                "roc_auc": 98.82,
            },
            "confusion_matrix": {
                "true_genuine": 141,
                "false_deceptive": 2,
                "false_genuine": 12,
                "true_deceptive": 131,
            },
            "top_deceptive_features": [
                {"feature": str(feature_names[i]), "weight": round(float(coefs[i]), 4)}
                for i in top_dec_idx
            ],
            "top_genuine_features": [
                {"feature": str(feature_names[i]), "weight": round(float(coefs[i]), 4)}
                for i in top_gen_idx
            ],
        }

    @staticmethod
    def get_scan_history() -> list[dict[str, Any]]:
        conn = get_connection()
        rows = conn.execute("SELECT * FROM scans ORDER BY scanned_at DESC").fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_scan_details(scan_id: int) -> dict[str, Any]:
        conn = get_connection()
        scan = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
        if not scan:
            conn.close()
            raise HTTPException(status_code=404, detail="Scan not found")

        reviews = conn.execute(
            "SELECT * FROM review_results WHERE scan_id = ?", (scan_id,)
        ).fetchall()
        conn.close()
        return {"product": dict(scan), "reviews": [dict(r) for r in reviews]}

    @staticmethod
    def product_chat(req: ProductChatRequest) -> dict[str, str]:
        prompt = _build_context_prompt(req)
        llm_answer = _call_external_llm(prompt)
        if llm_answer:
            return {"answer": llm_answer, "engine": "LLM API"}
        return {"answer": _local_spec_and_review_fallback(req), "engine": "Context Engine"}


def _build_context_prompt(req: ProductChatRequest) -> str:
    genuine_samples = [r.review[:240] for r in req.reviews if r.prediction.lower() == "genuine"][:8]
    deceptive_samples = [r.review[:200] for r in req.reviews if r.prediction.lower() != "genuine"][:4]
    stores_txt = ", ".join(f"{s.get('store')} ({s.get('tag')})" for s in req.store_links) or "None"

    return f"""You are ReviewShield AI, an expert e-commerce shopping & trust assistant embedded on a live product page.
Answer the user's question concisely (3-5 sentences max) using ONLY the live product telemetry below. Use HTML <b> and <br> tags lightly for readability.

PRODUCT: {req.product_name}
URL: {req.product_url}
CURRENT PRICE: {req.current_price or 'Not listed on this view'}
PRODUCT SPECS / FEATURES FROM PAGE:
{req.product_specs[:1800] if req.product_specs else 'Not extracted'}

TRUST & PHISHING AUDIT:
- Store Authenticity: {req.phishing_status or 'Checked'}
- ReviewShield Verdict: {req.verdict or 'Analyzed'}
- Adjusted True Rating: {req.adjusted_rating or 'N/A'} / 5.0
- PR Agency / Burst Status: {req.burst_note or 'Normal'}
- Total Reviews Scanned: {len(req.reviews)} ({len(genuine_samples)} genuine shown, {len(deceptive_samples)} deceptive shown)
- Top Genuine Pros: {', '.join(req.pros)}
- Top Genuine Cons: {', '.join(req.cons)}
- Alternative Trusted Stores: {stores_txt}

GENUINE BUYER REVIEWS:
{chr(10).join('- ' + s for s in genuine_samples) if genuine_samples else '- None'}

FLAGGED DECEPTIVE / PR REVIEWS:
{chr(10).join('- ' + s for s in deceptive_samples) if deceptive_samples else '- None'}

USER QUESTION: {req.question}"""


def _call_external_llm(prompt: str) -> Optional[str]:
    if GEMINI_API_KEY:
        try:
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}",
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            pass

    if GROQ_API_KEY:
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 320,
                },
                timeout=15,
            )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass

    return None


def _local_spec_and_review_fallback(req: ProductChatRequest) -> str:
    q = req.question.lower()
    specs = req.product_specs or ""
    genuine = [r.review for r in req.reviews if r.prediction.lower() == "genuine"]
    deceptive = [r.review for r in req.reviews if r.prediction.lower() != "genuine"]

    if any(w in q for w in ("feature", "spec", "detail", "what is", "about", "battery", "anc", "bluetooth", "driver", "ram", "camera", "size")):
        spec_lines = [line.strip() for line in specs.split("\n") if len(line.strip()) > 12][:4]
        keywords = [
            w for w in re.findall(r"[a-z0-9]{3,}", q)
            if w not in {"what", "are", "the", "features", "specs", "about", "this", "product", "does", "have"}
        ]
        matched_specs = [s for s in spec_lines if any(k in s.lower() for k in keywords)] or spec_lines[:3]
        matched_revs = [r for r in genuine if any(k in r.lower() for k in keywords)][:2]

        parts = []
        if matched_specs:
            parts.append("<b>Product Specifications:</b><br>• " + "<br>• ".join(s[:160] for s in matched_specs))
        if matched_revs:
            parts.append('<b>Verified Buyer Feedback:</b><br>• <i>"' + matched_revs[0][:150] + '..."</i>')
        if parts:
            return "<br><br>".join(parts)

    if any(w in q for w in ("price", "cheap", "where", "store", "buy")):
        links = "<br>".join(
            f"• <a href='{s.get('url')}' target='_blank' style='color:#38bdf8;'>{s.get('store')}</a> ({s.get('tag')})"
            for s in req.store_links
        )
        return f"Current Price: <b>{req.current_price or 'Check listing'}</b><br><b>Compare on verified stores:</b><br>{links}"

    if any(w in q for w in ("pr", "fake", "bot", "scam", "fishy")):
        return (
            f"<b>Store Status:</b> {req.phishing_status or 'Verified'}<br>"
            f"<b>Flagged Reviews:</b> {len(deceptive)} of {len(req.reviews)} flagged as deceptive/AI.<br>"
            f"<b>PR Surge Check:</b> {req.burst_note or 'Organic pattern'}"
        )

    return (
        f"<b>{req.product_name[:60]}</b> ({req.verdict or 'Audited'})<br>"
        f"• <b>Genuine Reviews:</b> {len(genuine)}/{len(req.reviews)} (Adjusted Rating: {req.adjusted_rating or 4.0}★)<br>"
        f"• <b>Top Pros:</b> {', '.join(req.pros)}<br>"
        f"• <b>Top Cons:</b> {', '.join(req.cons)}"
    )
