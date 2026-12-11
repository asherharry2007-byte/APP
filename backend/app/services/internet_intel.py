"""Live internet-powered reputation & brand verification (Tranco Top-1M, Wikidata P856, Web Search & OpenPhish)."""

from __future__ import annotations

import csv
import re
import socket
import time
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import httpx

from app.features.url_features import (
    FREE_HOSTING_SUFFIXES,
    SHORTENER_DOMAINS,
    registered_domain,
)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
TRANCO_PATH = DATA_DIR / "tranco_top1m.csv"
OPENPHISH_PATH = DATA_DIR / "openphish_feed.txt"

USER_AGENT = "PhishLensResearch/1.0 (+https://localhost)"

_TRANCO_RANKS: dict[str, int] | None = None
_OPENPHISH_CACHE: tuple[float, set[str]] | None = None

GENERIC_TITLE_STOPWORDS = frozenset({
    "login", "log in", "signin", "sign in", "sign-in", "sign up", "signup",
    "home", "homepage", "welcome", "welcome to", "official", "official website",
    "website", "portal", "online", "netbanking", "internet banking", "mobile banking",
    "banking", "india", "global", "usa", "uk", "account", "accounts", "verify",
    "verification", "security", "update", "support", "help", "customer", "dashboard",
    "watch tv shows online", "watch movies online", "watch shows online",
    "attention required", "just a moment", "access denied", "404", "403", "error",
})


def _load_tranco() -> dict[str, int]:
    global _TRANCO_RANKS
    if _TRANCO_RANKS is not None:
        return _TRANCO_RANKS
    ranks: dict[str, int] = {}
    if TRANCO_PATH.exists():
        with TRANCO_PATH.open("r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 2:
                    try:
                        ranks[row[1].strip().lower()] = int(row[0])
                    except ValueError:
                        continue
    _TRANCO_RANKS = ranks
    return _TRANCO_RANKS


def lookup_tranco_rank(reg_domain: str, host: str = "") -> int | None:
    """Return Tranco Top-1M rank for a domain, excluding multi-tenant free hosts & shorteners."""
    if not reg_domain:
        return None
    dom = reg_domain.lower().strip()
    h = (host or dom).lower().strip()
    if dom in SHORTENER_DOMAINS:
        return None
    if any(h == s or h.endswith(f".{s}") or dom == s for s in FREE_HOSTING_SUFFIXES):
        return None
    ranks = _load_tranco()
    return ranks.get(dom)


def check_live_openphish(url: str) -> bool:
    """Check against live OpenPhish community feed (cached every 30 minutes)."""
    global _OPENPHISH_CACHE
    now = time.time()
    if _OPENPHISH_CACHE is None or (now - _OPENPHISH_CACHE[0]) > 1800:
        urls_set: set[str] = set()
        try:
            with httpx.Client(timeout=5.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
                r = client.get("https://openphish.com/feed.txt")
                if r.status_code == 200 and r.text:
                    urls_set = {ln.strip().rstrip("/") for ln in r.text.splitlines() if ln.strip()}
                    OPENPHISH_PATH.write_text(r.text, encoding="utf-8")
        except Exception:
            if OPENPHISH_PATH.exists():
                urls_set = {
                    ln.strip().rstrip("/")
                    for ln in OPENPHISH_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if ln.strip()
                }
        _OPENPHISH_CACHE = (now, urls_set)

    norm = url.strip().rstrip("/")
    return norm in _OPENPHISH_CACHE[1]


def check_spamhaus_dbl(reg_domain: str) -> dict[str, Any]:
    """Query Spamhaus DBL DNSBL live (returns clean, malicious, or unrated on resolver block)."""
    if not reg_domain or "." not in reg_domain:
        return {"status": "unrated", "detail": "Invalid domain"}
    try:
        res = socket.gethostbyname_ex(f"{reg_domain.lower()}.dbl.spamhaus.org")
        ips = res[2]
        # 127.255.255.* indicates query from a shared/blocked public DNS resolver (not a domain hit)
        if any(ip.startswith("127.255.") for ip in ips):
            return {"status": "unrated", "detail": "DNS resolver rate-limited by Spamhaus"}
        phish_codes = {"127.0.1.2", "127.0.1.4", "127.0.1.5", "127.0.1.6", "127.0.1.102", "127.0.1.103", "127.0.1.104", "127.0.1.105", "127.0.1.106"}
        if any(ip in phish_codes for ip in ips):
            return {"status": "malicious", "detail": f"Listed on Spamhaus DBL ({', '.join(ips)})"}
        return {"status": "unrated", "detail": f"Response: {', '.join(ips)}"}
    except socket.gaierror:
        return {"status": "clean", "detail": "Not listed in Spamhaus DBL"}
    except Exception:
        return {"status": "unrated", "detail": "Lookup timeout"}


def check_surbl(reg_domain: str) -> dict[str, Any]:
    """Query SURBL multi-list DNSBL live."""
    if not reg_domain or "." not in reg_domain:
        return {"status": "unrated", "detail": "Invalid domain"}
    try:
        res = socket.gethostbyname_ex(f"{reg_domain.lower()}.multi.surbl.org")
        ips = res[2]
        if any(ip.startswith("127.0.0.") and ip != "127.0.0.1" for ip in ips):
            return {"status": "malicious", "detail": f"Listed on SURBL ({', '.join(ips)})"}
        return {"status": "unrated", "detail": f"Response: {', '.join(ips)}"}
    except socket.gaierror:
        return {"status": "clean", "detail": "Not listed in SURBL"}
    except Exception:
        return {"status": "unrated", "detail": "Lookup timeout"}


def check_phishstats_api(reg_domain: str, url: str) -> dict[str, Any]:
    """Query live PhishStats community phishing database by exact URL (avoids multi-tenant false hits)."""
    if not url:
        return {"status": "unrated", "detail": "No URL"}
    norm = url.strip().rstrip("/")
    variants = [norm, f"{norm}/"]
    try:
        with httpx.Client(timeout=4.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
            for candidate in variants:
                r = client.get(
                    "https://api.phishstats.info/api/phishing",
                    params={"_where": f"(url,eq,{candidate})", "_size": "2"},
                )
                if r.status_code != 200:
                    return {"status": "unrated", "detail": f"HTTP {r.status_code}"}
                items = r.json()
                if isinstance(items, list) and len(items) > 0:
                    score = items[0].get("score")
                    return {
                        "status": "malicious",
                        "detail": f"Exact URL reported in PhishStats (score {score})",
                    }
            return {"status": "clean", "detail": "URL not listed in PhishStats"}
    except Exception:
        return {"status": "unrated", "detail": "PhishStats unavailable"}


def extract_candidate_org(
    title_text: str = "",
    ocr_lines: list[str] | None = None,
    copyright_text: str = "",
) -> str | None:
    """
    Dynamically extract the primary claimed organization/brand from page <title>,
    copyright footer, or prominent OCR lines — with zero hardcoded brand list.
    """
    # 1. Try copyright string first if clean (e.g. "© 2026 Zerodha Broking Ltd")
    if copyright_text:
        m = re.search(
            r"(?:©|copyright)\s*(?:\d{4}(?:\s*-\s*\d{4})?\s*)?([A-Za-z0-9][A-Za-z0-9 &'.-]{2,36})",
            copyright_text,
            flags=re.IGNORECASE,
        )
        if m:
            cand = re.sub(r"\b(all rights reserved|ltd|limited|inc|corp|llc|pvt)\b\.?", "", m.group(1), flags=re.I).strip(" -.,")
            if len(cand) >= 3 and cand.lower() not in GENERIC_TITLE_STOPWORDS:
                return cand

    # 2. Parse segments of HTML <title> split by -, |, —, :, ·, •
    candidates: list[str] = []
    if title_text:
        parts = re.split(r"\s*[\|\-—–:·•]\s*", title_text.strip())
        for p in parts:
            cleaned = p.strip()
            # Strip multi-word auth/greeting prefixes first, then single generic words
            cleaned_no_noise = re.sub(
                r"\b(sign\s+in\s+to|log\s+in\s+to|welcome\s+to|official\s+website\s+of|internet\s+banking)\b",
                "",
                cleaned,
                flags=re.IGNORECASE,
            )
            cleaned_no_noise = re.sub(
                r"\b(login|log\s+in|signin|sign\s+in|netbanking|official|portal|website|india)\b",
                "",
                cleaned_no_noise,
                flags=re.IGNORECASE,
            ).strip(" -.,:·•")
            if 2 <= len(cleaned_no_noise) <= 45 and cleaned_no_noise.lower() not in GENERIC_TITLE_STOPWORDS:
                candidates.append(cleaned_no_noise)

    if candidates:
        return min(candidates, key=len)

    # 3. Fallback to OCR lines (prefer header/logo-sized clean short brand lines)
    if ocr_lines:
        for ln in ocr_lines:
            txt = ln.strip()
            if not (3 <= len(txt) <= 35):
                continue
            if "http" in txt.lower() or "/" in txt or "@" in txt or "%" in txt:
                continue
            cleaned = re.sub(
                r"\b(sign\s+in\s+to|log\s+in\s+to|welcome\s+to|login|log\s+in|netbanking|internet\s+banking|official|india)\b",
                "",
                txt,
                flags=re.IGNORECASE,
            ).strip(" -.,:")
            if 3 <= len(cleaned) <= 30 and cleaned.lower() not in GENERIC_TITLE_STOPWORDS and any(c.isalpha() for c in cleaned):
                return cleaned
    return None


@lru_cache(maxsize=512)
def resolve_official_domains_live(org_name: str) -> dict[str, Any]:
    """
    Query Wikidata official website (P856) + DuckDuckGo web search live over the internet
    to find the real official domain(s) for ANY organization name.
    """
    query = org_name.strip()
    if len(query) < 2:
        return {"resolved": False, "org_label": query, "official_domains": [], "source": None}

    official_domains: list[str] = []
    matched_label: str = query
    source: str | None = None

    # 1. Wikidata API (structured official website property P856)
    search_terms = [query]
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", query)
    if spaced != query:
        search_terms.append(spaced)
    first_word = spaced.split()[0] if " " in spaced else ""
    if first_word and len(first_word) >= 3 and first_word not in search_terms:
        search_terms.append(first_word)

    try:
        with httpx.Client(timeout=4.5, headers={"User-Agent": USER_AGENT}) as client:
            for term in search_terms:
                search_r = client.get(
                    "https://www.wikidata.org/w/api.php",
                    params={
                        "action": "wbsearchentities",
                        "search": term,
                        "language": "en",
                        "format": "json",
                        "limit": 4,
                    },
                )
                if search_r.status_code != 200:
                    continue
                hits = search_r.json().get("search", [])
                ids = [h["id"] for h in hits if h.get("id")]
                if hits and hits[0].get("label"):
                    matched_label = hits[0]["label"]
                if ids:
                    ent_r = client.get(
                        "https://www.wikidata.org/w/api.php",
                        params={
                            "action": "wbgetentities",
                            "ids": "|".join(ids),
                            "props": "claims",
                            "format": "json",
                        },
                    )
                    if ent_r.status_code == 200:
                        entities = ent_r.json().get("entities", {})
                        for eid in ids:
                            claims = entities.get(eid, {}).get("claims", {})
                            for p856 in claims.get("P856", []):
                                val = (
                                    p856.get("mainsnak", {})
                                    .get("datavalue", {})
                                    .get("value", "")
                                )
                                if isinstance(val, str) and val.startswith(("http://", "https://")):
                                    rd = registered_domain(val)
                                    if rd and rd not in official_domains:
                                        official_domains.append(rd)
                        if official_domains:
                            source = "wikidata_p856"
                            break
    except Exception:
        pass

    # 2. Fallback: Live DuckDuckGo HTML web search for "<org_name> official website"
    if not official_domains:
        try:
            with httpx.Client(timeout=4.5, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
                ddg = client.get(
                    "https://html.duckduckgo.com/html/",
                    params={"q": f"{query} official website"},
                )
                if ddg.status_code == 200:
                    # Extract uddg redirect targets from DuckDuckGo results
                    targets = re.findall(r"uddg=([^&\"']+)", ddg.text)
                    for enc in targets[:6]:
                        target_url = unquote(enc)
                        rd = registered_domain(target_url)
                        if rd and rd not in {"wikipedia.org", "wikidata.org", "linkedin.com", "facebook.com", "youtube.com", "instagram.com", "x.com", "twitter.com"}:
                            if rd not in official_domains:
                                official_domains.append(rd)
                    if official_domains:
                        source = "live_web_search"
        except Exception:
            pass

    return {
        "resolved": len(official_domains) > 0,
        "org_label": matched_label,
        "official_domains": official_domains[:6],
        "source": source,
    }


def verify_domain_and_brand_live(
    reg_domain: str,
    host: str,
    title_text: str = "",
    ocr_lines: list[str] | None = None,
    copyright_text: str = "",
    has_login_or_credential_ui: bool = False,
) -> dict[str, Any]:
    """
    Combine Tranco Top-1M reputation + dynamic Wikidata/Web Search official domain verification.
    """
    tranco_rank = lookup_tranco_rank(reg_domain, host)
    claimed_org = extract_candidate_org(title_text=title_text, ocr_lines=ocr_lines, copyright_text=copyright_text)

    official_info = {"resolved": False, "org_label": claimed_org, "official_domains": [], "source": None}
    if claimed_org:
        official_info = resolve_official_domains_live(claimed_org)

    official_domains: list[str] = official_info.get("official_domains", [])
    brand_verified = False
    brand_spoof = False
    reason: str | None = None

    if reg_domain and official_domains:
        if reg_domain in official_domains:
            brand_verified = True
            reason = (
                f"Live verification ({official_info['source']}): '{reg_domain}' matches "
                f"official '{official_info['org_label']}' website"
            )
        else:
            # Guard against false spoofs on reputable unrelated domains (e.g. a news article mentioning Netflix on bbc.com)
            # Flag spoof if domain is NOT in Tranco Top 100k OR page hosts login/credential collection
            is_top_reputable = tranco_rank is not None and tranco_rank <= 100000
            if (not is_top_reputable) or has_login_or_credential_ui:
                brand_spoof = True
                reason = (
                    f"Brand-domain mismatch ({official_info['source']}): UI claims '{official_info['org_label']}' "
                    f"(official: {', '.join(official_domains[:2])}) but domain is '{reg_domain}'"
                )

    return {
        "tranco_rank": tranco_rank,
        "claimed_organization": claimed_org,
        "official_domains": official_domains,
        "resolution_source": official_info.get("source"),
        "brand_verified_official": brand_verified,
        "brand_spoof_detected": brand_spoof,
        "reason": reason,
    }
