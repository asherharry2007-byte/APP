"""Deterministic lexical, structural, and entropy URL feature extractor."""

from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from typing import Any
from urllib.parse import parse_qs, urlparse

import tldextract

# Offline-safe extractor using bundled Public Suffix List snapshot + RBI .bank.in / .fin.in TLDs
_TLD_EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), extra_suffixes=("bank.in", "fin.in"))

SHORTENER_DOMAINS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "adf.ly", "cutt.ly", "rb.gy", "rebrand.ly", "shorturl.at", "tiny.cc",
    "trib.al", "lnkd.in", "soo.gd", "v.gd", "clck.ru",
})

FREE_HOSTING_SUFFIXES = (
    "firebaseapp.com", "web.app", "sites.google.com", "weeblysite.com",
    "weebly.com", "blogspot.com", "wordpress.com", "wixsite.com",
    "framer.app", "vercel.app", "netlify.app", "pages.dev", "workers.dev",
    "herokuapp.com", "github.io", "gitlab.io", "000webhostapp.com",
    "glitch.me", "replit.app", "duckdns.org", "ngrok-free.app",
    "wasmer.app", "godaddysites.com", "gitbook.io", "craftum.io",
)

SUSPICIOUS_TLDS = frozenset({
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "club", "work", "click",
    "link", "buzz", "rest", "cam", "icu", "monster", "cfd", "sbs", "cyou",
    "ru", "su", "pw", "cc", "ws", "info", "biz",
})

SENSITIVE_KEYWORDS = (
    "login", "signin", "sign-in", "verify", "verification", "secure",
    "security", "account", "update", "confirm", "banking", "wallet",
    "password", "passwd", "credential", "sso", "oauth", "auth", "unlock",
    "suspended", "billing", "invoice", "recover", "webscr",
)

BRAND_KEYWORDS = (
    "paypal", "microsoft", "office365", "outlook", "google", "gmail",
    "apple", "icloud", "amazon", "netflix", "facebook", "instagram",
    "whatsapp", "github", "linkedin", "dropbox", "adobe", "dhl", "fedex",
    "usps", "ups", "chase", "wellsfargo", "bankofamerica", "citibank",
    "hdfc", "icici", "sbi", "binance", "coinbase", "metamask",
)

URL_FEATURE_NAMES: list[str] = [
    "url_length",
    "host_length",
    "path_length",
    "query_length",
    "tld_length",
    "subdomain_count",
    "path_depth",
    "query_param_count",
    "is_ip_address",
    "has_port",
    "has_at_symbol",
    "has_double_slash_in_path",
    "is_punycode",
    "has_shortener_domain",
    "has_free_hosting",
    "digit_count",
    "digit_ratio",
    "letter_count",
    "letter_ratio",
    "hyphen_count",
    "dot_count",
    "equals_count",
    "qmark_count",
    "ampersand_count",
    "other_special_chars_count",
    "special_char_ratio",
    "char_continuation_rate",
    "url_shannon_entropy",
    "host_shannon_entropy",
    "obfuscated_char_count",
    "obfuscation_ratio",
    "suspicious_tld",
    "sensitive_keyword_count",
    "brand_in_non_root",
]


def shannon_entropy(text: str) -> float:
    """Compute Shannon entropy in bits per character."""
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def char_continuation_rate(text: str) -> float:
    """Compute PhiUSIIL-compatible longest consecutive alpha/digit/symbol ratio."""
    if not text:
        return 0.0
    max_alpha = max((len(m.group(0)) for m in re.finditer(r"[a-zA-Z]+", text)), default=0)
    max_digit = max((len(m.group(0)) for m in re.finditer(r"\d+", text)), default=0)
    max_sym = max((len(m.group(0)) for m in re.finditer(r"[^a-zA-Z0-9]+", text)), default=0)
    return (max_alpha + max_digit + max_sym) / len(text)


def normalize_url(raw_url: str) -> tuple[str, bool, bool]:
    """Normalize a URL string for parsing while tracking explicit scheme and HTTPS."""
    cleaned = raw_url.strip()
    lower = cleaned.lower()
    has_scheme = lower.startswith("http://") or lower.startswith("https://")
    is_https = lower.startswith("https://")
    parse_target = cleaned if has_scheme else f"http://{cleaned}"
    return parse_target, has_scheme, is_https


def _safe_urlparse(parse_target: str):
    """Parse URL safely even when attackers include malformed bracketed netlocs."""
    try:
        return urlparse(parse_target)
    except ValueError:
        sanitized = parse_target.replace("[", "").replace("]", "")
        try:
            return urlparse(sanitized)
        except ValueError:
            return urlparse("http://invalid.local")


def registered_domain(raw_url: str) -> str:
    """Return eTLD+1 registered domain (e.g., 'google.com') for grouping & brand checks."""
    parse_target, _, _ = normalize_url(raw_url)
    parsed = _safe_urlparse(parse_target)
    try:
        host = (parsed.hostname or "").lower()
    except ValueError:
        host = ""
    ext = _TLD_EXTRACT(host)
    if ext.domain and ext.suffix:
        return f"{ext.domain}.{ext.suffix}"
    return host or raw_url.strip().lower()[:64]


def _is_ip(host: str) -> bool:
    if not host:
        return False
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def extract_url_features(raw_url: str) -> dict[str, Any]:
    """Extract leak-free lexical, structural, and entropy features from a URL."""
    parse_target, has_scheme, is_https = normalize_url(raw_url)
    parsed = _safe_urlparse(parse_target)

    try:
        host = (parsed.hostname or "").lower()
    except ValueError:
        host = ""
    path = parsed.path or ""
    query = parsed.query or ""

    # Strip scheme so training on datasets with mixed scheme presence has zero shortcut bias
    schemeless = re.sub(r"^https?://", "", parse_target, flags=re.IGNORECASE)
    url_len = max(len(schemeless), 1)

    ext = _TLD_EXTRACT(host)
    tld = ext.suffix.lower()
    reg_dom = f"{ext.domain}.{ext.suffix}".lower() if ext.domain and ext.suffix else host
    subdomain_tokens = [s for s in ext.subdomain.split(".") if s and s != "www"]
    subdomain_count = len(subdomain_tokens)

    is_ip = int(_is_ip(host))
    try:
        has_port = int(parsed.port is not None)
    except ValueError:
        has_port = 1
    has_at = int("@" in schemeless)
    has_double_slash_path = int("//" in path)
    is_punycode = int("xn--" in host)
    has_shortener = int(reg_dom in SHORTENER_DOMAINS)
    has_free_hosting = int(
        any(host == s or host.endswith(f".{s}") for s in FREE_HOSTING_SUFFIXES)
    )

    digit_count = sum(c.isdigit() for c in schemeless)
    letter_count = sum(c.isalpha() for c in schemeless)
    hyphen_count = schemeless.count("-")
    dot_count = schemeless.count(".")
    equals_count = schemeless.count("=")
    qmark_count = schemeless.count("?")
    amp_count = schemeless.count("&")
    other_special = sum(
        1 for c in schemeless if not c.isalnum() and c not in "=?&"
    )
    total_special = sum(1 for c in schemeless if not c.isalnum())

    pct_encoded = re.findall(r"%[0-9a-fA-F]{2}", schemeless)
    obf_chars = len(pct_encoded) * 3 + schemeless.count("@")

    path_segments = [seg for seg in path.split("/") if seg]
    query_params = parse_qs(query, keep_blank_values=True)

    lower_url = schemeless.lower()
    sens_count = sum(1 for kw in SENSITIVE_KEYWORDS if kw in lower_url)

    non_root_text = f"{ext.subdomain} {path} {query}".lower()
    brand_in_non_root = 0
    matched_brand_in_url = None
    for brand in BRAND_KEYWORDS:
        if brand in non_root_text and brand not in (ext.domain or "").lower():
            brand_in_non_root = 1
            matched_brand_in_url = brand
            break

    last_tld_part = tld.split(".")[-1] if tld else ""
    suspicious_tld = int(last_tld_part in SUSPICIOUS_TLDS)

    features: dict[str, Any] = {
        "url_length": len(schemeless),
        "host_length": len(host),
        "path_length": len(path),
        "query_length": len(query),
        "tld_length": len(last_tld_part),
        "subdomain_count": subdomain_count,
        "path_depth": len(path_segments),
        "query_param_count": len(query_params),
        "is_ip_address": is_ip,
        "has_port": has_port,
        "has_at_symbol": has_at,
        "has_double_slash_in_path": has_double_slash_path,
        "is_punycode": is_punycode,
        "has_shortener_domain": has_shortener,
        "has_free_hosting": has_free_hosting,
        "digit_count": digit_count,
        "digit_ratio": digit_count / url_len,
        "letter_count": letter_count,
        "letter_ratio": letter_count / url_len,
        "hyphen_count": hyphen_count,
        "dot_count": dot_count,
        "equals_count": equals_count,
        "qmark_count": qmark_count,
        "ampersand_count": amp_count,
        "other_special_chars_count": other_special,
        "special_char_ratio": total_special / url_len,
        "char_continuation_rate": char_continuation_rate(host or schemeless),
        "url_shannon_entropy": shannon_entropy(schemeless),
        "host_shannon_entropy": shannon_entropy(host),
        "obfuscated_char_count": obf_chars,
        "obfuscation_ratio": obf_chars / url_len,
        "suspicious_tld": suspicious_tld,
        "sensitive_keyword_count": sens_count,
        "brand_in_non_root": brand_in_non_root,
        # Metadata (not fed to the URL ML model directly to avoid scheme-bias)
        "_meta": {
            "normalized_url": parse_target,
            "host": host,
            "registered_domain": reg_dom,
            "tld": tld,
            "has_explicit_scheme": has_scheme,
            "is_https": is_https,
            "matched_brand_in_url": matched_brand_in_url,
        },
    }
    return features


def heuristic_baseline_score(features: dict[str, Any]) -> tuple[float, list[str]]:
    """Simple static rule-based baseline used for academic comparison & signals."""
    score = 0.0
    reasons: list[str] = []

    if features["is_ip_address"]:
        score += 0.35
        reasons.append("URL uses raw IP address instead of a domain name")
    if features["has_at_symbol"]:
        score += 0.25
        reasons.append("URL contains '@' obfuscation character")
    if features["is_punycode"]:
        score += 0.25
        reasons.append("Internationalized punycode ('xn--') domain detected")
    if features["brand_in_non_root"]:
        brand = features["_meta"]["matched_brand_in_url"]
        score += 0.30
        reasons.append(f"Brand keyword '{brand}' appears in subdomain/path outside root domain")
    if features["suspicious_tld"]:
        score += 0.15
        reasons.append(f"High-abuse TLD '.{features['_meta']['tld']}' detected")
    if features["has_free_hosting"] and features["sensitive_keyword_count"] > 0:
        score += 0.25
        reasons.append("Free hosting platform paired with authentication/account keywords")
    elif features["has_free_hosting"]:
        score += 0.10
        reasons.append("Hosted on free multi-tenant subdomain platform")
    if features["has_shortener_domain"]:
        score += 0.20
        reasons.append("URL shortener masks true destination")
    if features["url_length"] > 140:
        score += 0.10
        reasons.append(f"Unusually long URL ({features['url_length']} characters)")
    if features["subdomain_count"] >= 3:
        score += 0.15
        reasons.append(f"Deep subdomain nesting ({features['subdomain_count']} levels)")
    if features["url_shannon_entropy"] > 4.4:
        score += 0.10
        reasons.append(f"High URL character entropy ({features['url_shannon_entropy']:.2f} bits)")
    if features["sensitive_keyword_count"] >= 2:
        score += 0.12
        reasons.append(f"Multiple sensitive credential keywords ({features['sensitive_keyword_count']})")

    return min(score, 1.0), reasons
