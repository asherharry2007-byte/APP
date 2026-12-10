"""Safe live URL, HTML, DNS, TLS certificate, and RDAP domain-age fetcher with SSRF protection."""

from __future__ import annotations

import datetime as dt
import ipaddress
import re
import socket
import ssl
from typing import Any
from urllib.parse import urljoin, urlparse

import certifi
import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
MAX_HTML_BYTES = 2 * 1024 * 1024
MAX_ICON_BYTES = 512 * 1024


def _resolve_public_ips(hostname: str) -> tuple[bool, list[str], str]:
    """Reject localhost, private LAN, loopback, and link-local targets (SSRF guard)."""
    if not hostname:
        return False, [], "Empty hostname"
    lower = hostname.lower().strip(".")
    if lower in {"localhost", "localhost.localdomain"} or lower.endswith(".local"):
        return False, [], "Localhost/mDNS host blocked"
    try:
        infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        return False, [], f"DNS resolution failed: {exc}"

    if not infos:
        return False, [], "No DNS records found"

    ips: list[str] = []
    for info in infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False, [], f"Non-public IP {ip_str} blocked"
            if ip_str not in ips:
                ips.append(ip_str)
        except ValueError:
            return False, [], f"Invalid resolved IP {ip_str}"
    return True, ips[:5], "ok"


def _is_safe_public_host(hostname: str) -> tuple[bool, str]:
    ok, _ips, reason = _resolve_public_ips(hostname)
    return ok, reason


def inspect_tls_certificate(hostname: str, port: int = 443) -> dict[str, Any]:
    """Inspect live TLS handshake & certificate metadata using Mozilla CA bundle (certifi)."""
    ok, _ips, reason = _resolve_public_ips(hostname)
    if not ok:
        return {"tls_available": False, "tls_valid": False, "error": reason}

    ctx = ssl.create_default_context(cafile=certifi.where())
    try:
        with socket.create_connection((hostname, port), timeout=4.5) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                issuer_parts = dict(x[0] for x in cert.get("issuer", ()))
                subject_parts = dict(x[0] for x in cert.get("subject", ()))
                not_after = cert.get("notAfter")
                days_remaining = None
                if not_after:
                    exp_dt = dt.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=dt.timezone.utc)
                    days_remaining = (exp_dt - dt.datetime.now(dt.timezone.utc)).days
                san = cert.get("subjectAltName", ())
                return {
                    "tls_available": True,
                    "tls_valid": True,
                    "issuer": issuer_parts.get("organizationName") or issuer_parts.get("commonName"),
                    "subject_cn": subject_parts.get("commonName"),
                    "days_remaining": days_remaining,
                    "san_count": len(san),
                    "protocol": ssock.version(),
                    "error": None,
                }
    except ssl.SSLCertVerificationError as exc:
        return {"tls_available": True, "tls_valid": False, "error": f"Certificate verification failed: {exc.reason}"}
    except Exception as exc:
        return {"tls_available": False, "tls_valid": False, "error": str(exc)}


def inspect_domain_rdap(reg_domain: str) -> dict[str, Any]:
    """Query official public RDAP registry for real domain registration age & registrar."""
    if not reg_domain or "." not in reg_domain:
        return {"rdap_available": False, "domain_age_days": None, "registrar": None}
    try:
        with httpx.Client(follow_redirects=True, timeout=4.0, headers={"User-Agent": USER_AGENT}) as client:
            r = client.get(f"https://rdap.org/domain/{reg_domain}")
            if r.status_code != 200:
                return {"rdap_available": False, "domain_age_days": None, "registrar": None}
            data = r.json()
            reg_date_str = None
            for ev in data.get("events", []):
                if ev.get("eventAction") == "registration" and ev.get("eventDate"):
                    reg_date_str = ev["eventDate"]
                    break

            age_days = None
            if reg_date_str:
                clean_iso = reg_date_str.replace("Z", "+00:00")
                reg_dt = dt.datetime.fromisoformat(clean_iso)
                if reg_dt.tzinfo is None:
                    reg_dt = reg_dt.replace(tzinfo=dt.timezone.utc)
                age_days = max(0, (dt.datetime.now(dt.timezone.utc) - reg_dt).days)

            registrar = None
            for ent in data.get("entities", []):
                if "registrar" in (ent.get("roles") or []):
                    vcard = ent.get("vcardArray", [])
                    if len(vcard) >= 2 and isinstance(vcard[1], list):
                        for row in vcard[1]:
                            if isinstance(row, list) and len(row) >= 4 and row[0] == "fn":
                                registrar = str(row[3])
                                break
                    if registrar:
                        break

            return {
                "rdap_available": True,
                "registration_date": reg_date_str,
                "domain_age_days": age_days,
                "registrar": registrar,
            }
    except Exception:
        return {"rdap_available": False, "domain_age_days": None, "registrar": None}


def _is_bot_challenge_or_empty_spa(html_text: str, status_code: int) -> str | None:
    """Detect WAF error pages, HTTP-202 AWS WAF challenges, CAPTCHA walls, or script-only SPA shells."""
    lower_head = html_text[:6000].lower()

    if status_code == 202 and len(html_text) < 15000:
        return "HTTP 202 AWS WAF / bot-challenge page — skipped DOM scoring"

    if status_code in (401, 403, 404, 429, 503) and (
        len(html_text) < 25000
        or any(
            k in lower_head
            for k in (
                "access denied", "attention required", "cloudflare", "just a moment",
                "page not found", "404", "enable javascript and cookies",
            )
        )
    ):
        return f"HTTP {status_code} block/error page — skipped DOM scoring"

    # HTTP-200 CAPTCHA / Robot check pages (e.g. Amazon robot check)
    if any(
        k in lower_head
        for k in (
            "type the characters you see in this image",
            "sorry, we just need to make sure you're not a robot",
            "enter the characters you see below",
            "g-recaptcha",
            "cf-challenge",
            "verify you are human",
        )
    ) and "<form" in lower_head and "password" not in lower_head:
        return "Bot/CAPTCHA challenge page — real DOM blocked"

    # Empty client-side SPA / Swagger UI shell (no rendered static HTML content & no forms)
    stripped_text = re.sub(r"<script[^>]*>.*?</script>", " ", html_text, flags=re.I | re.S)
    stripped_text = re.sub(r"<style[^>]*>.*?</style>", " ", stripped_text, flags=re.I | re.S)
    stripped_text = re.sub(r"<[^>]+>", " ", stripped_text)
    stripped_text = re.sub(r"\s+", " ", stripped_text).strip()
    if len(stripped_text) < 400 and "<form" not in lower_head and "<input" not in lower_head and html_text.lower().count("<script") >= 2:
        return "Client-rendered JS shell (no static HTML DOM to score)"

    return None


def fetch_live_page(url: str) -> dict[str, Any]:
    """Fetch HTML, redirect hops, DNS IPs, and TLS metadata safely."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return {
            "dom_available": False,
            "dns_ips": [],
            "error": "Unsupported URL scheme",
            "tls": {"tls_available": False, "tls_valid": False, "error": "Unsupported scheme"},
        }

    host = parsed.hostname or ""
    ok, dns_ips, reason = _resolve_public_ips(host)
    if not ok:
        return {
            "dom_available": False,
            "dns_ips": [],
            "error": reason,
            "tls": {"tls_available": False, "tls_valid": False, "error": reason},
        }

    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"}
    try:
        with httpx.Client(follow_redirects=True, max_redirects=6, timeout=8.0, headers=headers) as client:
            resp = client.get(url)
            final_url = str(resp.url)
            final_parsed = urlparse(final_url)
            final_host = final_parsed.hostname or ""
            ok_final, final_ips, final_reason = _resolve_public_ips(final_host)
            if not ok_final:
                return {
                    "dom_available": False,
                    "dns_ips": dns_ips,
                    "error": f"Redirect target blocked: {final_reason}",
                    "tls": {"tls_available": False, "tls_valid": False, "error": final_reason},
                }

            tls_info = (
                inspect_tls_certificate(final_host, final_parsed.port or 443)
                if final_parsed.scheme == "https"
                else {"tls_available": False, "tls_valid": False, "error": "Plain HTTP (no TLS)"}
            )

            content_type = (resp.headers.get("content-type") or "").lower()
            raw_bytes = resp.content[:MAX_HTML_BYTES]
            html_text = (
                raw_bytes.decode(resp.encoding or "utf-8", errors="replace")
                if ("html" in content_type or "<html" in raw_bytes[:512].decode("ascii", errors="ignore").lower())
                else ""
            )
            redirects = [str(r.url) for r in resp.history] + [final_url]

            if not html_text.strip():
                return {
                    "dom_available": False,
                    "status_code": resp.status_code,
                    "final_url": final_url,
                    "redirect_chain": redirects,
                    "redirect_count": len(resp.history),
                    "dns_ips": final_ips or dns_ips,
                    "html": "",
                    "tls": tls_info,
                    "error": f"Non-HTML or empty response ({content_type or 'unknown'})",
                }

            skip_reason = _is_bot_challenge_or_empty_spa(html_text, resp.status_code)
            if skip_reason:
                return {
                    "dom_available": False,
                    "status_code": resp.status_code,
                    "final_url": final_url,
                    "redirect_chain": redirects,
                    "redirect_count": len(resp.history),
                    "dns_ips": final_ips or dns_ips,
                    "html": "",
                    "tls": tls_info,
                    "error": skip_reason,
                }

            return {
                "dom_available": True,
                "status_code": resp.status_code,
                "final_url": final_url,
                "redirect_chain": redirects,
                "redirect_count": len(resp.history),
                "dns_ips": final_ips or dns_ips,
                "html": html_text,
                "tls": tls_info,
                "error": None,
            }
    except Exception as exc:
        tls_info = (
            inspect_tls_certificate(host, parsed.port or 443)
            if parsed.scheme == "https"
            else {"tls_available": False, "tls_valid": False, "error": "Plain HTTP (no TLS)"}
        )
        return {
            "dom_available": False,
            "final_url": url,
            "redirect_chain": [url],
            "redirect_count": 0,
            "dns_ips": dns_ips,
            "html": "",
            "tls": tls_info,
            "error": str(exc),
        }


def fetch_favicon_bytes(favicon_url: str | None, page_url: str) -> bytes | None:
    """Safely download favicon bytes."""
    candidates = [favicon_url] if favicon_url else []
    parsed = urlparse(page_url)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        candidates.append(urljoin(f"{parsed.scheme}://{parsed.netloc}", "/favicon.ico"))

    for cand in candidates:
        if not cand:
            continue
        p = urlparse(cand)
        if p.scheme not in {"http", "https"} or not p.hostname:
            continue
        ok, _ = _is_safe_public_host(p.hostname)
        if not ok:
            continue
        try:
            with httpx.Client(follow_redirects=True, max_redirects=3, timeout=4.0, headers={"User-Agent": USER_AGENT}) as client:
                r = client.get(cand)
                if r.status_code == 200 and 32 <= len(r.content) <= MAX_ICON_BYTES:
                    return r.content
        except Exception:
            continue
    return None
