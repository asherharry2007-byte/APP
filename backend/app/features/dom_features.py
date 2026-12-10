"""HTML/DOM structural feature extractor aligned 1-to-1 with PhiUSIIL schema."""

from __future__ import annotations

import math
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from app.features.url_features import registered_domain

DOM_RAW_COLS: list[str] = [
    "HasTitle",
    "DomainTitleMatchScore",
    "URLTitleMatchScore",
    "HasFavicon",
    "Robots",
    "IsResponsive",
    "HasDescription",
    "NoOfPopup",
    "NoOfiFrame",
    "HasExternalFormSubmit",
    "HasSocialNet",
    "HasSubmitButton",
    "HasHiddenFields",
    "HasPasswordField",
    "Bank",
    "Pay",
    "Crypto",
    "HasCopyrightInfo",
    "NoOfImage",
    "NoOfCSS",
    "NoOfJS",
    "NoOfSelfRef",
    "NoOfEmptyRef",
    "NoOfExternalRef",
]

DOM_ENGINEERED_COLS: list[str] = [
    "ExternalRefRatio",
    "EmptyRefRatio",
    "SelfRefRatio",
    "AssetRichness",
    "ScriptToImageRatio",
]

DOM_FEATURE_NAMES: list[str] = DOM_RAW_COLS + DOM_ENGINEERED_COLS

SOCIAL_DOMAINS = (
    "facebook.com", "twitter.com", "x.com", "instagram.com", "linkedin.com",
    "youtube.com", "tiktok.com", "github.com", "pinterest.com",
)


def add_dom_engineered_features(record: dict[str, float]) -> dict[str, float]:
    """Compute scale-invariant DOM reference and asset ratios from raw counts."""
    self_ref = float(record.get("NoOfSelfRef", 0.0))
    empty_ref = float(record.get("NoOfEmptyRef", 0.0))
    ext_ref = float(record.get("NoOfExternalRef", 0.0))
    total_refs = self_ref + empty_ref + ext_ref + 1.0

    n_img = float(record.get("NoOfImage", 0.0))
    n_css = float(record.get("NoOfCSS", 0.0))
    n_js = float(record.get("NoOfJS", 0.0))

    enriched = dict(record)
    enriched["ExternalRefRatio"] = ext_ref / total_refs
    enriched["EmptyRefRatio"] = empty_ref / total_refs
    enriched["SelfRefRatio"] = self_ref / total_refs
    enriched["AssetRichness"] = math.log1p(max(0.0, n_img + n_css + n_js))
    enriched["ScriptToImageRatio"] = (n_js + 1.0) / (n_img + 1.0)
    return enriched


def _token_match_score(source_tokens: set[str], title_text: str) -> float:
    if not source_tokens or not title_text:
        return 0.0
    title_tokens = set(re.findall(r"[a-z0-9]{2,}", title_text.lower()))
    if not title_tokens:
        return 0.0
    overlap = source_tokens & title_tokens
    return min(100.0, (len(overlap) / len(source_tokens)) * 100.0)


def extract_dom_features(html: str, page_url: str = "") -> dict[str, Any]:
    """Parse HTML/DOM into the unified PhishLens structural feature dictionary."""
    lines = html.splitlines() if html else []
    line_of_code = len(lines)
    largest_line = max((len(line) for line in lines), default=0)

    soup = BeautifulSoup(html or "", "lxml")
    title_tag = soup.find("title")
    title_text = title_tag.get_text(" ", strip=True) if title_tag else ""
    has_title = int(bool(title_text))

    page_reg_domain = registered_domain(page_url) if page_url else ""
    domain_tokens = set(re.findall(r"[a-z0-9]{2,}", page_reg_domain.split(".")[0])) if page_reg_domain else set()
    url_tokens = set(re.findall(r"[a-z0-9]{2,}", page_url.lower())) if page_url else set()

    domain_title_match = _token_match_score(domain_tokens, title_text)
    url_title_match = _token_match_score(url_tokens, title_text)

    # Favicon detection
    favicon_href = None
    for link in soup.find_all("link", href=True):
        rel = " ".join(link.get("rel", [])).lower()
        if "icon" in rel:
            favicon_href = urljoin(page_url, link["href"]) if page_url else link["href"]
            break
    has_favicon = int(favicon_href is not None)

    has_robots = int(bool(soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})))
    is_responsive = int(bool(soup.find("meta", attrs={"name": re.compile(r"^viewport$", re.I)})))
    has_description = int(bool(soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})))

    scripts_text = " ".join(s.get_text(" ", strip=True) for s in soup.find_all("script"))
    popup_count = len(re.findall(r"window\.open\s*\(|alert\s*\(", scripts_text, flags=re.I))
    iframe_count = len(soup.find_all("iframe"))

    # Forms & credentials
    forms = soup.find_all("form")
    has_external_form_submit = 0
    for form in forms:
        action = (form.get("action") or "").strip()
        if action and not action.startswith(("#", "javascript:")):
            target = urljoin(page_url, action) if page_url else action
            if target.startswith(("http://", "https://")) and page_reg_domain:
                if registered_domain(target) != page_reg_domain:
                    has_external_form_submit = 1
                    break

    has_password = int(bool(soup.find("input", attrs={"type": re.compile(r"^password$", re.I)})))
    has_hidden = int(bool(soup.find("input", attrs={"type": re.compile(r"^hidden$", re.I)})))
    has_submit = int(
        bool(
            soup.find("input", attrs={"type": re.compile(r"^submit$", re.I)})
            or soup.find("button", attrs={"type": re.compile(r"^submit$", re.I)})
            or (forms and soup.find("button"))
        )
    )

    # Links classification
    self_ref = 0
    empty_ref = 0
    external_ref = 0
    has_social = 0

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        lower_href = href.lower()
        if not href or href.startswith("#") or lower_href.startswith("javascript:"):
            empty_ref += 1
            continue
        resolved = urljoin(page_url, href) if page_url else href
        if resolved.startswith(("http://", "https://")):
            link_reg = registered_domain(resolved)
            if any(sd == link_reg or link_reg.endswith(f".{sd}") for sd in SOCIAL_DOMAINS):
                has_social = 1
            if page_reg_domain and link_reg == page_reg_domain:
                self_ref += 1
            else:
                external_ref += 1
        else:
            self_ref += 1

    visible_text = soup.get_text(" ", strip=True).lower()
    combined_text = f"{title_text.lower()} {visible_text[:8000]}"

    has_bank = int(any(w in combined_text for w in ("bank", "banking", "iban", "swift", "routing")))
    has_pay = int(any(w in combined_text for w in ("pay", "payment", "billing", "card", "checkout", "invoice")))
    has_crypto = int(any(w in combined_text for w in ("crypto", "wallet", "bitcoin", "ethereum", "seed phrase")))
    has_copyright = int("©" in combined_text or "copyright" in combined_text or "&copy;" in (html or "").lower())

    no_of_image = len(soup.find_all("img"))
    no_of_css = len(
        [
            link for link in soup.find_all("link", rel=True)
            if "stylesheet" in " ".join(link.get("rel", [])).lower()
        ]
    ) + len(soup.find_all("style"))
    no_of_js = len(soup.find_all("script"))

    raw = {
        "LineOfCode": line_of_code,
        "LargestLineLength": largest_line,
        "HasTitle": has_title,
        "DomainTitleMatchScore": domain_title_match,
        "URLTitleMatchScore": url_title_match,
        "HasFavicon": has_favicon,
        "Robots": has_robots,
        "IsResponsive": is_responsive,
        "HasDescription": has_description,
        "NoOfPopup": popup_count,
        "NoOfiFrame": iframe_count,
        "HasExternalFormSubmit": has_external_form_submit,
        "HasSocialNet": has_social,
        "HasSubmitButton": has_submit,
        "HasHiddenFields": has_hidden,
        "HasPasswordField": has_password,
        "Bank": has_bank,
        "Pay": has_pay,
        "Crypto": has_crypto,
        "HasCopyrightInfo": has_copyright,
        "NoOfImage": no_of_image,
        "NoOfCSS": no_of_css,
        "NoOfJS": no_of_js,
        "NoOfSelfRef": self_ref,
        "NoOfEmptyRef": empty_ref,
        "NoOfExternalRef": external_ref,
    }
    features = add_dom_engineered_features(raw)
    features["_meta"] = {
        "title": title_text,
        "visible_text_snippet": visible_text[:1500],
        "favicon_url": favicon_href,
        "form_count": len(forms),
    }
    return features
