"""VirusTotal-style multi-engine PhishLens orchestrator combining Threat Feeds, DNSBLs, ML, RDAP, TLS & Visual Diff."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import re
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from app.features.dom_features import DOM_FEATURE_NAMES, extract_dom_features
from app.features.screenshot_ui import analyze_screenshot_ui
from app.features.url_features import (
    URL_FEATURE_NAMES,
    extract_url_features,
    heuristic_baseline_score,
    registered_domain,
)
from app.services.internet_intel import (
    check_live_openphish,
    check_phishstats_api,
    check_spamhaus_dbl,
    check_surbl,
    verify_domain_and_brand_live,
)
from app.services.live_fetcher import fetch_live_page, inspect_domain_rdap
from app.services.visual_verifier import compare_screenshot_to_live_page

BACKEND_DIR = Path(__file__).resolve().parents[2]
MODELS_DIR = BACKEND_DIR / "models"
REPORTS_DIR = BACKEND_DIR / "reports"


class PhishLensEngine:
    """Runs independent security engines concurrently and aggregates a VirusTotal-style verdict."""

    def __init__(self) -> None:
        self.url_bundle = joblib.load(MODELS_DIR / "url_model.joblib")
        self.dom_bundle = joblib.load(MODELS_DIR / "dom_model.joblib")
        self.multi_bundle = joblib.load(MODELS_DIR / "multimodal_model.joblib")

    def get_benchmarks(self) -> dict[str, Any]:
        metrics_path = REPORTS_DIR / "evaluation_metrics.json"
        if metrics_path.exists():
            return json.loads(metrics_path.read_text(encoding="utf-8"))
        return {}

    def _predict_url(self, url_feats: dict[str, Any], raw_url: str) -> float:
        x = np.asarray([[float(url_feats[k]) for k in URL_FEATURE_NAMES]], dtype=np.float32)
        if "lexical_model" in self.url_bundle and "char_model" in self.url_bundle:
            w_lex, w_char = self.url_bundle.get("weights", (0.45, 0.55))
            schemeless = re.sub(r"^https?://", "", raw_url.strip(), flags=re.IGNORECASE).lower()
            p_lex = float(self.url_bundle["lexical_model"].predict_proba(x)[0, 1])
            p_char = float(self.url_bundle["char_model"].predict_proba([schemeless])[0, 1])
            return w_lex * p_lex + w_char * p_char
        return float(self.url_bundle["model"].predict_proba(x)[0, 1])

    def _predict_dom(self, dom_feats: dict[str, Any]) -> float:
        x = np.asarray([[float(dom_feats[k]) for k in DOM_FEATURE_NAMES]], dtype=np.float32)
        return float(self.dom_bundle["model"].predict_proba(x)[0, 1])

    def _predict_multimodal(self, url_prob: float, dom_prob: float) -> float:
        if "meta_model" in self.multi_bundle:
            x = np.asarray([[float(url_prob), float(dom_prob)]], dtype=np.float32)
            return float(self.multi_bundle["meta_model"].predict_proba(x)[0, 1])
        return 0.45 * url_prob + 0.55 * dom_prob

    def _build_explanations(
        self,
        effective_is_https: bool,
        dom_feats: dict[str, Any] | None,
        intel_res: dict[str, Any],
        in_openphish: bool,
        spamhaus_res: dict[str, Any],
        surbl_res: dict[str, Any],
        phishstats_res: dict[str, Any],
        ui_res: dict[str, Any] | None,
        tls_info: dict[str, Any],
        rdap_info: dict[str, Any],
        heur_reasons: list[str],
    ) -> tuple[list[dict[str, Any]], list[str]]:
        risk_signals: list[dict[str, Any]] = []
        safety_signals: list[str] = []

        if in_openphish:
            risk_signals.append({
                "modality": "OpenPhish",
                "severity": "high",
                "detail": "URL is actively listed on the live OpenPhish phishing feed",
            })
        if spamhaus_res.get("status") == "malicious":
            risk_signals.append({"modality": "Spamhaus DBL", "severity": "high", "detail": spamhaus_res["detail"]})
        if surbl_res.get("status") == "malicious":
            risk_signals.append({"modality": "SURBL", "severity": "high", "detail": surbl_res["detail"]})
        if phishstats_res.get("status") == "malicious":
            risk_signals.append({"modality": "PhishStats", "severity": "high", "detail": phishstats_res["detail"]})

        for r in heur_reasons:
            risk_signals.append({"modality": "URL", "severity": "medium", "detail": r})

        tranco_rank = intel_res.get("tranco_rank")
        if tranco_rank is not None:
            safety_signals.append(f"Global domain reputation: Tranco Top-1M Rank #{tranco_rank:,}")

        if rdap_info.get("rdap_available") and rdap_info.get("domain_age_days") is not None:
            age = rdap_info["domain_age_days"]
            if age < 30:
                risk_signals.append({
                    "modality": "RDAP",
                    "severity": "high",
                    "detail": f"Newly registered domain ({age} days old) — common zero-day phishing trait",
                })
            elif age < 90:
                risk_signals.append({
                    "modality": "RDAP",
                    "severity": "medium",
                    "detail": f"Young domain registration ({age} days old)",
                })
            elif age >= 365:
                years = age / 365.25
                safety_signals.append(f"Established domain age: {years:.1f} years (RDAP verified)")

        if effective_is_https:
            if tls_info.get("tls_valid"):
                issuer = tls_info.get("issuer") or "Trusted CA"
                safety_signals.append(f"Valid HTTPS certificate ({issuer})")
            elif tls_info.get("tls_available") and not tls_info.get("tls_valid"):
                risk_signals.append({
                    "modality": "TLS",
                    "severity": "high",
                    "detail": tls_info.get("error") or "Invalid TLS certificate",
                })
        elif dom_feats is not None or tls_info.get("error") == "Plain HTTP (no TLS)":
            if dom_feats and dom_feats.get("HasPasswordField"):
                risk_signals.append({
                    "modality": "TLS+DOM",
                    "severity": "high",
                    "detail": "Password field served over unencrypted HTTP!",
                })
            else:
                risk_signals.append({
                    "modality": "TLS",
                    "severity": "low",
                    "detail": "Plain HTTP connection without TLS encryption",
                })

        if dom_feats:
            if dom_feats["HasExternalFormSubmit"]:
                risk_signals.append({
                    "modality": "DOM",
                    "severity": "high",
                    "detail": "Form submits credentials/data to an external third-party domain",
                })
            if dom_feats["HasPasswordField"] and dom_feats["DomainTitleMatchScore"] == 0 and tranco_rank is None:
                risk_signals.append({
                    "modality": "DOM",
                    "severity": "high",
                    "detail": "Password login form present while page title does not match domain",
                })
            if dom_feats["EmptyRefRatio"] > 0.60 and dom_feats["NoOfSelfRef"] < 5:
                risk_signals.append({
                    "modality": "DOM",
                    "severity": "medium",
                    "detail": f"High ratio of dead/placeholder links ({dom_feats['EmptyRefRatio']:.0%})",
                })
            if dom_feats["NoOfiFrame"] >= 3:
                risk_signals.append({
                    "modality": "DOM",
                    "severity": "medium",
                    "detail": f"Multiple embedded iframes detected ({int(dom_feats['NoOfiFrame'])})",
                })
            if dom_feats["NoOfSelfRef"] >= 10 and dom_feats["HasCopyrightInfo"] and dom_feats["HasFavicon"]:
                safety_signals.append("Rich internal navigation, favicon, and copyright metadata present")
            if dom_feats["DomainTitleMatchScore"] >= 50:
                safety_signals.append(
                    f"Page title aligns with domain identity ({dom_feats['DomainTitleMatchScore']:.0f}%)"
                )

        if intel_res.get("reason"):
            if intel_res.get("brand_verified_official"):
                safety_signals.append(intel_res["reason"])
            elif intel_res.get("brand_spoof_detected"):
                risk_signals.append({"modality": "Brand Intel", "severity": "high", "detail": intel_res["reason"]})

        if ui_res and ui_res.get("screenshot_valid"):
            for reason in ui_res.get("reasons", []):
                sev = "high" if ui_res.get("urgency_hits") else "medium"
                risk_signals.append({"modality": "Screenshot UI", "severity": sev, "detail": reason})
            if ui_res.get("has_copyright_footer") and not intel_res.get("brand_spoof_detected"):
                safety_signals.append("Screenshot includes footer copyright/legal structure")

        return risk_signals, safety_signals

    def analyze(
        self,
        url: str | None = None,
        html_override: str | None = None,
        screenshot_bytes: bytes | None = None,
        fetch_live: bool = True,
    ) -> dict[str, Any]:
        """Run multi-engine VirusTotal-style analysis and adaptive multimodal fusion."""
        clean_url = (url or "").strip()

        # 1. Screenshot UI + Spatial OCR + QR Extraction
        ui_res: dict[str, Any] | None = None
        auto_url_source: str | None = None
        if screenshot_bytes:
            ui_res = analyze_screenshot_ui(screenshot_bytes)
            if not clean_url and ui_res.get("screenshot_valid"):
                if ui_res["address_bar_urls"]:
                    clean_url = ui_res["address_bar_urls"][0]
                    auto_url_source = "screenshot_address_bar"
                elif ui_res["qr_urls"]:
                    clean_url = ui_res["qr_urls"][0]
                    auto_url_source = "qr_code_in_screenshot"
                elif ui_res["body_urls"]:
                    clean_url = ui_res["body_urls"][0]
                    auto_url_source = "ocr_text_in_screenshot"

        url_feats: dict[str, Any] | None = None
        url_prob: float | None = None
        heur_score: float = 0.0
        heur_reasons: list[str] = []

        if clean_url:
            url_feats = extract_url_features(clean_url)
            url_prob = self._predict_url(url_feats, clean_url)
            heur_score, heur_reasons = heuristic_baseline_score(url_feats)

        # 2. Concurrent Live Threat Feeds, DNSBLs, RDAP & Page Fetch
        live_info: dict[str, Any] = {
            "dom_available": False,
            "final_url": url_feats["_meta"]["normalized_url"] if url_feats else "",
            "redirect_chain": [],
            "redirect_count": 0,
            "dns_ips": [],
            "html": "",
            "tls": {"tls_available": False, "tls_valid": False, "error": "Not checked"},
            "error": None,
        }
        rdap_info: dict[str, Any] = {"rdap_available": False, "domain_age_days": None, "registrar": None}
        in_openphish = False
        spamhaus_res = {"status": "unrated", "detail": "Live check disabled"}
        surbl_res = {"status": "unrated", "detail": "Live check disabled"}
        phishstats_res = {"status": "unrated", "detail": "Live check disabled"}

        html_source = (html_override or "").strip()
        if clean_url and url_feats:
            norm_url = url_feats["_meta"]["normalized_url"]
            reg_dom_init = url_feats["_meta"]["registered_domain"]

            if fetch_live:
                with ThreadPoolExecutor(max_workers=6) as pool:
                    fut_page = None if html_source else pool.submit(fetch_live_page, norm_url)
                    fut_rdap = pool.submit(inspect_domain_rdap, reg_dom_init)
                    fut_op = pool.submit(check_live_openphish, norm_url)
                    fut_spamhaus = pool.submit(check_spamhaus_dbl, reg_dom_init)
                    fut_surbl = pool.submit(check_surbl, reg_dom_init)
                    fut_pstats = pool.submit(check_phishstats_api, reg_dom_init, norm_url)

                    if fut_page is not None:
                        live_info = fut_page.result()
                    rdap_info = fut_rdap.result()
                    in_openphish = fut_op.result()
                    spamhaus_res = fut_spamhaus.result()
                    surbl_res = fut_surbl.result()
                    phishstats_res = fut_pstats.result()

            if html_source:
                live_info["dom_available"] = True
                live_info["html"] = html_source
                live_info["final_url"] = norm_url

        # 2b. If a redirect (e.g. URL shortener) landed on a DIFFERENT domain, evaluate final target too!
        page_ref_url = live_info.get("final_url") or (url_feats["_meta"]["normalized_url"] if url_feats else "")
        if clean_url and url_feats and page_ref_url:
            final_reg_dom = registered_domain(page_ref_url)
            if final_reg_dom and final_reg_dom != url_feats["_meta"]["registered_domain"]:
                final_url_feats = extract_url_features(page_ref_url)
                final_url_prob = self._predict_url(final_url_feats, page_ref_url)
                final_heur, final_heur_reasons = heuristic_baseline_score(final_url_feats)
                if final_url_prob > (url_prob or 0.0):
                    url_prob = final_url_prob
                    url_feats = final_url_feats
                if final_heur > heur_score:
                    heur_score = final_heur
                    heur_reasons = final_heur_reasons
                if fetch_live:
                    with ThreadPoolExecutor(max_workers=5) as pool:
                        f_rdap = pool.submit(inspect_domain_rdap, final_reg_dom)
                        f_op = pool.submit(check_live_openphish, page_ref_url)
                        f_sh = pool.submit(check_spamhaus_dbl, final_reg_dom)
                        f_su = pool.submit(check_surbl, final_reg_dom)
                        f_ps = pool.submit(check_phishstats_api, final_reg_dom, page_ref_url)
                        rdap_info = f_rdap.result()
                        in_openphish = in_openphish or f_op.result()
                        if f_sh.result().get("status") == "malicious":
                            spamhaus_res = f_sh.result()
                        if f_su.result().get("status") == "malicious":
                            surbl_res = f_su.result()
                        if f_ps.result().get("status") == "malicious":
                            phishstats_res = f_ps.result()

        # 3. DOM modality
        dom_feats: dict[str, Any] | None = None
        dom_prob: float | None = None
        multi_prob: float | None = None

        if live_info.get("dom_available") and live_info.get("html"):
            dom_feats = extract_dom_features(live_info["html"], page_ref_url)
            dom_prob = self._predict_dom(dom_feats)
            if url_prob is not None:
                multi_prob = self._predict_multimodal(url_prob, dom_prob)

        # 4. Live Internet Reputation (Tranco Top-1M) + Dynamic Wikidata/Web Brand Verification
        reg_dom = registered_domain(page_ref_url) if page_ref_url else (url_feats["_meta"]["registered_domain"] if url_feats else "")
        host = url_feats["_meta"]["host"] if url_feats else ""
        title_text = dom_feats["_meta"]["title"] if dom_feats else ""
        effective_is_https = page_ref_url.lower().startswith("https://") or (
            bool(url_feats and url_feats["_meta"]["is_https"])
        )
        has_login_ui = bool(
            (dom_feats and dom_feats.get("HasPasswordField"))
            or (ui_res and (ui_res.get("credential_hits") or ui_res.get("banking_ui_detected")))
        )

        intel_res = verify_domain_and_brand_live(
            reg_domain=reg_dom,
            host=host,
            title_text=title_text,
            ocr_lines=ui_res.get("ocr_lines") if ui_res else None,
            copyright_text=ui_res.get("copyright_text", "") if ui_res else "",
            has_login_or_credential_ui=has_login_ui,
        )

        # 4b. Cross-check uploaded screenshot against entered URL
        screenshot_mismatch = False
        screenshot_mismatch_reasons: list[str] = []
        visual_diff: dict[str, Any] | None = None

        if screenshot_bytes and ui_res and ui_res.get("screenshot_valid") and reg_dom:
            addr_urls = ui_res.get("address_bar_urls", [])
            if addr_urls and auto_url_source is None:
                ss_dom = registered_domain(addr_urls[0])
                if ss_dom and ss_dom != reg_dom:
                    screenshot_mismatch = True
                    ss_feats = extract_url_features(addr_urls[0])
                    ss_url_prob = self._predict_url(ss_feats, addr_urls[0])
                    url_prob = max(url_prob or 0.0, ss_url_prob)
                    screenshot_mismatch_reasons.append(
                        f"Screenshot address bar shows '{ss_dom}', which does NOT match entered URL '{reg_dom}'"
                    )

            if fetch_live and not screenshot_mismatch:
                live_vis_text = (dom_feats["_meta"]["visible_text_snippet"] if dom_feats else "") + " " + title_text
                visual_diff = compare_screenshot_to_live_page(
                    uploaded_bytes=screenshot_bytes,
                    uploaded_ocr_body_text=ui_res.get("ocr_body_text", ui_res.get("ocr_text", "")),
                    has_browser_chrome=bool(addr_urls),
                    live_url=page_ref_url,
                    live_page_text=live_vis_text,
                )
                if visual_diff.get("mismatch_detected") and visual_diff.get("mismatch_reason"):
                    screenshot_mismatch = True
                    screenshot_mismatch_reasons.append(visual_diff["mismatch_reason"])

        # 5. Adaptive Late Fusion & Reputation Calibration
        tls_info = live_info.get("tls", {})
        tls_penalty = 0.0
        if tls_info.get("tls_available") and not tls_info.get("tls_valid"):
            tls_penalty = 0.15
        elif (not effective_is_https) and dom_feats and dom_feats.get("HasPasswordField"):
            tls_penalty = 0.22

        rdap_adj = 0.0
        if rdap_info.get("rdap_available") and rdap_info.get("domain_age_days") is not None:
            age = rdap_info["domain_age_days"]
            if age < 30:
                rdap_adj = 0.20
            elif age < 90:
                rdap_adj = 0.08
            elif age >= 730 and not screenshot_mismatch:
                rdap_adj = -0.06

        threat_feed_hit = (
            in_openphish
            or spamhaus_res.get("status") == "malicious"
            or surbl_res.get("status") == "malicious"
            or phishstats_res.get("status") == "malicious"
        )

        tranco_rank = intel_res.get("tranco_rank")
        tranco_factor = 1.0
        if (
            tranco_rank is not None
            and not intel_res["brand_spoof_detected"]
            and not screenshot_mismatch
            and not threat_feed_hit
        ):
            if not (dom_feats and dom_feats.get("HasExternalFormSubmit")):
                if tranco_rank <= 5000:
                    tranco_factor = 0.22
                elif tranco_rank <= 100000:
                    tranco_factor = 0.42
                else:
                    tranco_factor = 0.65

        calibrated_url_prob = min(0.99, url_prob * tranco_factor) if url_prob is not None else None

        active_modalities: list[str] = []
        if url_prob is not None:
            active_modalities.append("URL AI")
        if dom_prob is not None:
            active_modalities.append("DOM AI")
        if fetch_live and clean_url:
            active_modalities.append("Threat Feeds & DNSBL")
        if tranco_rank is not None or intel_res.get("resolution_source"):
            active_modalities.append("Brand Intel")
        if rdap_info.get("rdap_available"):
            active_modalities.append("RDAP")
        if ui_res and ui_res.get("screenshot_valid"):
            active_modalities.append("Screenshot UI/OCR")
        if visual_diff and visual_diff.get("live_capture_available"):
            active_modalities.append("Visual Diff")

        if calibrated_url_prob is not None and dom_prob is not None and multi_prob is not None:
            effective_dom_prob = (
                dom_prob * 0.45
                if (
                    tranco_rank is not None
                    and tranco_rank <= 10000
                    and not dom_feats.get("HasPasswordField")
                    and not dom_feats.get("HasExternalFormSubmit")
                    and not threat_feed_hit
                )
                else dom_prob
            )
            base_score = 0.35 * calibrated_url_prob + 0.40 * effective_dom_prob + 0.25 * (multi_prob * tranco_factor)
            mode = "full_multimodal"
        elif calibrated_url_prob is not None:
            base_score = 0.85 * calibrated_url_prob + 0.15 * (heur_score * tranco_factor)
            mode = "url_fallback"
        elif dom_prob is not None:
            base_score = dom_prob
            mode = "dom_only"
        else:
            base_score = ui_res["ui_risk_score"] if ui_res else 0.0
            mode = "screenshot_only"

        ui_score = ui_res["ui_risk_score"] if (ui_res and ui_res.get("screenshot_valid")) else None
        if screenshot_mismatch:
            ui_score = max(ui_score or 0.0, 0.85)
        if ui_score is not None and mode != "screenshot_only" and ui_score > 0:
            base_score = 0.65 * base_score + 0.35 * ui_score

        if threat_feed_hit:
            final_score = 0.96
        elif intel_res["brand_spoof_detected"] or screenshot_mismatch:
            final_score = max(base_score, 0.82 if intel_res["brand_spoof_detected"] else 0.76)
        elif (
            intel_res["brand_verified_official"]
            and not tls_penalty
            and not (ui_res and ui_res.get("urgency_hits"))
        ):
            final_score = max(0.03, base_score * 0.55)
        else:
            final_score = base_score

        if not threat_feed_hit:
            final_score = float(min(max(final_score + tls_penalty + rdap_adj, 0.01 if tranco_rank else 0.0), 0.995))

        # 6. Build VirusTotal-style Independent Security Engine Verdicts
        engines: list[dict[str, str]] = []

        if clean_url:
            engines.append({
                "name": "OpenPhish Live Feed",
                "category": "Threat Feed",
                "status": "malicious" if in_openphish else ("clean" if fetch_live else "unrated"),
                "detail": "Active phishing URL match" if in_openphish else ("Not listed on OpenPhish" if fetch_live else "Live check disabled"),
            })
            engines.append({
                "name": "Spamhaus DBL",
                "category": "DNS Blocklist",
                "status": spamhaus_res["status"],
                "detail": spamhaus_res["detail"],
            })
            engines.append({
                "name": "SURBL Multi",
                "category": "DNS Blocklist",
                "status": surbl_res["status"],
                "detail": surbl_res["detail"],
            })
            engines.append({
                "name": "PhishStats Community",
                "category": "Threat Intel",
                "status": phishstats_res["status"],
                "detail": phishstats_res["detail"],
            })

        if calibrated_url_prob is not None:
            u_status = (
                "malicious" if calibrated_url_prob >= 0.65
                else "suspicious" if calibrated_url_prob >= 0.38
                else "clean"
            )
            engines.append({
                "name": "PhishLens URL AI",
                "category": "Machine Learning",
                "status": u_status,
                "detail": f"{calibrated_url_prob * 100:.1f}% risk (Lexical + Char-Ngram + Reputation)",
            })

        if dom_prob is not None:
            d_status = (
                "malicious" if dom_prob >= 0.65
                else "suspicious" if dom_prob >= 0.38
                else "clean"
            )
            engines.append({
                "name": "PhishLens DOM AI",
                "category": "HTML Structure",
                "status": d_status,
                "detail": f"{dom_prob * 100:.1f}% risk (Forms, scripts & link integrity)",
            })
        elif clean_url:
            engines.append({
                "name": "PhishLens DOM AI",
                "category": "HTML Structure",
                "status": "unrated",
                "detail": live_info.get("error") or "Live HTML unavailable",
            })

        if intel_res.get("brand_spoof_detected"):
            engines.append({
                "name": "Wikidata Brand Intel",
                "category": "Identity Guard",
                "status": "malicious",
                "detail": intel_res.get("reason") or "Brand-domain impersonation detected",
            })
        elif intel_res.get("brand_verified_official"):
            engines.append({
                "name": "Wikidata Brand Intel",
                "category": "Identity Guard",
                "status": "clean",
                "detail": f"Official '{intel_res['claimed_organization']}' domain verified",
            })
        elif clean_url:
            engines.append({
                "name": "Wikidata Brand Intel",
                "category": "Identity Guard",
                "status": "clean" if tranco_rank else "unrated",
                "detail": f"Tranco Top-1M Rank #{tranco_rank:,}" if tranco_rank else "No brand impersonation found",
            })

        if clean_url:
            if tls_info.get("tls_available") and not tls_info.get("tls_valid"):
                infra_status = "malicious"
                infra_detail = tls_info.get("error") or "Invalid SSL certificate"
            elif rdap_info.get("domain_age_days") is not None and rdap_info["domain_age_days"] < 30:
                infra_status = "suspicious"
                infra_detail = f"Very new domain ({rdap_info['domain_age_days']} days old)"
            elif effective_is_https and tls_info.get("tls_valid"):
                infra_status = "clean"
                age_txt = (
                    f", {rdap_info['domain_age_days'] / 365.25:.1f} yrs old"
                    if rdap_info.get("domain_age_days") and rdap_info["domain_age_days"] >= 365
                    else (f", {rdap_info['domain_age_days']} days old" if rdap_info.get("domain_age_days") is not None else "")
                )
                infra_detail = f"Valid SSL ({tls_info.get('issuer') or 'Trusted CA'}){age_txt}"
            elif not effective_is_https:
                infra_status = "suspicious" if (dom_feats and dom_feats.get("HasPasswordField")) else "unrated"
                infra_detail = "Plain HTTP (no TLS encryption)"
            else:
                infra_status = "unrated"
                infra_detail = tls_info.get("error") or "Infrastructure metadata unavailable"

            engines.append({
                "name": "SSL & RDAP Inspector",
                "category": "Infrastructure",
                "status": infra_status,
                "detail": infra_detail,
            })

        if ui_res and ui_res.get("screenshot_valid"):
            if screenshot_mismatch:
                vis_status = "malicious"
                vis_detail = screenshot_mismatch_reasons[0]
            elif ui_score is not None and ui_score >= 0.65:
                vis_status = "malicious"
                vis_detail = "High-risk phishing/coercion cues detected in screenshot"
            elif ui_score is not None and ui_score >= 0.35:
                vis_status = "suspicious"
                vis_detail = "Credential or urgency cues visible in screenshot"
            else:
                vis_status = "clean"
                vis_detail = "Screenshot OCR & visual check align cleanly"
            engines.append({
                "name": "Visual & OCR Diff",
                "category": "Computer Vision",
                "status": vis_status,
                "detail": vis_detail,
            })

        malicious_count = sum(1 for e in engines if e["status"] == "malicious")
        suspicious_count = sum(1 for e in engines if e["status"] == "suspicious")
        clean_count = sum(1 for e in engines if e["status"] == "clean")
        flagged_total = malicious_count + suspicious_count

        if mode == "screenshot_only" and final_score < 0.38 and not (ui_res and ui_res.get("credential_hits")):
            verdict = "NEEDS_URL"
        elif threat_feed_hit or intel_res["brand_spoof_detected"] or screenshot_mismatch or malicious_count >= 2 or final_score >= 0.65:
            verdict = "PHISHING"
        elif flagged_total >= 2 or final_score >= 0.38:
            verdict = "SUSPICIOUS"
        else:
            verdict = "LEGITIMATE"

        risk_signals, safety_signals = self._build_explanations(
            effective_is_https=effective_is_https,
            dom_feats=dom_feats,
            intel_res=intel_res,
            in_openphish=in_openphish,
            spamhaus_res=spamhaus_res,
            surbl_res=surbl_res,
            phishstats_res=phishstats_res,
            ui_res=ui_res,
            tls_info=tls_info,
            rdap_info=rdap_info,
            heur_reasons=heur_reasons,
        )
        for mr in screenshot_mismatch_reasons:
            risk_signals.insert(0, {"modality": "Visual Diff", "severity": "high", "detail": mr})

        url_summary = (
            {k: round(float(url_feats[k]), 4) if isinstance(url_feats[k], float) else url_feats[k] for k in URL_FEATURE_NAMES}
            if url_feats
            else None
        )
        dom_summary = (
            {k: round(float(dom_feats[k]), 4) if isinstance(dom_feats[k], float) else dom_feats[k] for k in DOM_FEATURE_NAMES}
            if dom_feats
            else None
        )

        return {
            "verdict": verdict,
            "risk_score": round(final_score * 100.0, 2),
            "risk_probability": round(final_score, 4),
            "fusion_mode": mode,
            "auto_url_source": auto_url_source,
            "active_modalities": active_modalities,
            "detection_summary": {
                "flagged_malicious": malicious_count,
                "flagged_suspicious": suspicious_count,
                "flagged_total": flagged_total,
                "clean_count": clean_count,
                "total_engines": len(engines),
            },
            "engines": engines,
            "modality_scores": {
                "heuristic_baseline": round(heur_score * 100.0, 2) if url_feats else None,
                "url_model": round(calibrated_url_prob * 100.0, 2) if calibrated_url_prob is not None else None,
                "dom_model": round(dom_prob * 100.0, 2) if dom_prob is not None else None,
                "multimodal_joint": round(multi_prob * tranco_factor * 100.0, 2) if multi_prob is not None else None,
                "screenshot_ui": round(ui_score * 100.0, 2) if ui_score is not None else None,
            },
            "brand_analysis": {
                "claimed_organization": intel_res["claimed_organization"],
                "official_domains": intel_res["official_domains"],
                "resolution_source": intel_res["resolution_source"],
                "tranco_rank": tranco_rank,
                "brand_verified_official": intel_res["brand_verified_official"],
                "brand_spoof_detected": intel_res["brand_spoof_detected"],
            },
            "screenshot_analysis": ui_res,
            "visual_diff": visual_diff,
            "live_fetch": {
                "dom_available": live_info.get("dom_available", False),
                "final_url": page_ref_url or live_info.get("final_url"),
                "status_code": live_info.get("status_code"),
                "redirect_count": live_info.get("redirect_count", 0),
                "redirect_chain": live_info.get("redirect_chain", []),
                "dns_ips": live_info.get("dns_ips", []),
                "tls": tls_info,
                "rdap": rdap_info,
                "error": live_info.get("error"),
                "page_title": title_text or None,
            },
            "explanations": {
                "risk_signals": risk_signals,
                "safety_signals": safety_signals,
            },
            "features": {
                "url": url_summary,
                "dom": dom_summary,
            },
        }
