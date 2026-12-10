"""Generate PhishLens PowerPoint presentation directly from APP_PPT_Template.pptx."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
REPORTS_DIR = BACKEND_DIR / "reports"
DOCS_DIR = ROOT_DIR / "docs"
ASSETS_DIR = DOCS_DIR / "assets"
TEMPLATE_PATH = Path(r"c:\Users\Preetham SJ\Desktop\APP_PPT_Template.pptx")

METRICS = json.loads((REPORTS_DIR / "evaluation_metrics.json").read_text(encoding="utf-8"))

NAVY = RGBColor(30, 58, 138)
DARK = RGBColor(15, 23, 42)
MUTED = RGBColor(71, 85, 105)
WHITE = RGBColor(255, 255, 255)
LIGHT_BG = RGBColor(241, 245, 249)


def _style_run(run, size_pt: float, bold: bool = False, color: RGBColor = DARK, font_name: str = "Times New Roman"):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color


def _set_title(slide, title_text: str):
    # Remove any empty template placeholder so header stays clean
    for sh in list(slide.shapes):
        if sh.is_placeholder:
            sp = sh._element
            sp.getparent().remove(sp)
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(12.2), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    _style_run(r, 26, bold=True, color=NAVY)


def _add_bullets(slide, left: float, top: float, width: float, height: float, items: list[tuple[str, str]], font_size: float = 15):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        if lead:
            rl = p.add_run()
            rl.text = f"• {lead}: "
            _style_run(rl, font_size, bold=True, color=NAVY)
            rb = p.add_run()
            rb.text = body
            _style_run(rb, font_size, bold=False, color=DARK)
        else:
            rb = p.add_run()
            rb.text = f"• {body}"
            _style_run(rb, font_size, bold=False, color=DARK)


def _add_table(slide, left: float, top: float, width: float, height: float, headers: list[str], rows: list[list[str]], col_widths: list[float], font_pt: float = 11):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = tbl_shape.table
    for j, w in enumerate(col_widths):
        table.columns[j].width = Inches(w)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        _style_run(r, font_pt, bold=True, color=WHITE)

    for i, row_data in enumerate(rows):
        bg = LIGHT_BG if i % 2 == 1 else WHITE
        for j, val in enumerate(row_data):
            cell = table.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            _style_run(r, font_pt - 0.5, bold=(j == 0 and i == len(rows) - 1 and "PhishLens" in val), color=DARK)


def _add_picture_fit(slide, img_path: Path, left: float, top: float, max_width: float, max_height: float, caption: str | None = None):
    """Add an image proportionally fitted and centered inside (max_width, max_height)."""
    if not img_path.exists():
        return
    with PILImage.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / max(w_px, 1)
    cap_reserve = 0.45 if caption else 0.0
    avail_h = max(0.5, max_height - cap_reserve)
    w_in = max_width
    h_in = w_in * aspect
    if h_in > avail_h:
        h_in = avail_h
        w_in = h_in / aspect
    actual_left = left + (max_width - w_in) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(actual_left), Inches(top), width=Inches(w_in), height=Inches(h_in))
    if caption:
        tb = slide.shapes.add_textbox(Inches(left), Inches(top + h_in + 0.06), Inches(max_width), Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = caption
        _style_run(r, 11, bold=False, color=MUTED)


def main() -> None:
    prs = Presentation(str(TEMPLATE_PATH))
    object_layout = prs.slide_layouts[1]

    # ---------------- SLIDE 1: TITLE SLIDE ----------------
    s1 = prs.slides[0]
    for sh in s1.shapes:
        if not sh.has_text_frame:
            continue
        if sh.name == "Google Shape;86;p1":
            tf = sh.text_frame
            tf.paragraphs[0].runs[0].text = "Course: Application Development (APP) Mini Project"
            tf.paragraphs[1].runs[0].text = "Course Code: [Course Code]"
            tf.paragraphs[2].runs[0].text = "PhishLens: Multimodal Phishing & Visual Brand-Spoofing Detection Platform"
            _style_run(tf.paragraphs[2].runs[0], 20, bold=True, color=NAVY)
        elif sh.name == "Google Shape;87;p1":
            tf = sh.text_frame
            tf.paragraphs[0].runs[0].text = "[Faculty Guide Name]"
            tf.paragraphs[1].runs[0].text = "[Designation]"
            tf.paragraphs[2].runs[0].text = "Department of Machine Learning"
            tf.paragraphs[3].runs[0].text = "B.M.S. College of Engineering"
        elif sh.name == "Google Shape;88;p1":
            tf = sh.text_frame
            tf.paragraphs[0].runs[0].text = "Presented By,"
            tf.paragraphs[1].runs[0].text = "Preetham S J                    1BM26AI441-T"
            tf.paragraphs[2].runs[0].text = "Kaushal BM                      1BF25AI061"
            tf.paragraphs[3].runs[0].text = ""
            tf.paragraphs[5].runs[0].text = "Semester & Section: 3rd Sem, Section A (AIML)"
            tf.paragraphs[6].runs[0].text = "Date: December 2026"

    # ---------------- SLIDE 2: AGENDA ----------------
    s2 = prs.slides[1]
    for sh in s2.shapes:
        if sh.name == "Google Shape;96;p2" and sh.has_text_frame:
            agenda_items = [
                "Introduction & Comparison with Existing Systems",
                "Literature Survey (10+ Papers) & Research Gaps",
                "Problem Statement & Project Objectives",
                "Detailed System Design & Flowchart",
                "Implementation (Python Concepts & Multi-Engine Pipeline)",
                "Testing & Leak-Free Benchmark Results",
                "Results and Snapshots of the Output",
                "Conclusion & Future Enhancements",
                "References",
            ]
            tf = sh.text_frame
            for idx, p in enumerate(tf.paragraphs):
                if idx < len(agenda_items):
                    if p.runs:
                        p.runs[0].text = agenda_items[idx]
                    else:
                        r = p.add_run()
                        r.text = agenda_items[idx]
                        _style_run(r, 24)
                else:
                    for r in p.runs:
                        r.text = ""

    # Helper to create content slides cleanly using Slide 3 for the first content slide and object_layout for the rest
    content_slides = []

    def new_content_slide(title_txt: str):
        if not content_slides:
            sl = prs.slides[2]
        else:
            sl = prs.slides.add_slide(object_layout)
        content_slides.append(sl)
        _set_title(sl, title_txt)
        return sl

    # ---------------- SLIDE 3: INTRODUCTION ----------------
    sl = new_content_slide("1. Introduction")
    _add_bullets(sl, 0.7, 1.35, 11.9, 5.5, [
        ("Rising Phishing Sophistication", "Attackers bypass legacy blocklists by launching short-lived zero-day domains and hosting cloned login pages on trusted cloud infrastructure (workers.dev, vercel.app, pages.dev, blogspot.com)."),
        ("Multi-Vector Evasion", "Modern campaigns combine clean HTTPS URLs, embedded QR codes ('quishing'), CAPTCHA/WAF scraper blockers, and pixel-cloned banking/SaaS login UIs."),
        ("PhishLens Overview", "A VirusTotal-style, full-stack web application (FastAPI + Next.js) that evaluates suspicious URLs, live HTML/DOM code, domain provenance, and uploaded screenshots in real time."),
        ("Multi-Engine Consensus", "Executes 8–9 independent checks concurrently (4 live feeds/DNSBLs, 2 custom ML models, live Wikidata/DuckDuckGo brand checks, SSL/RDAP, and headless Edge visual diffing)."),
    ], font_size=16)

    # ---------------- SLIDE 4: EXISTING SYSTEMS & NOVELTY ----------------
    sl = new_content_slide("2. Existing Systems, Limitations & PhishLens Novelty")
    _add_table(
        sl, 0.55, 1.25, 12.2, 5.6,
        ["Existing System", "Key Limitations", "PhishLens Novelty & Improvement"],
        [
            ["Static Blocklists\n(Google Safe Browsing, PhishTank)", "Reactive only; new zero-day phishing links stay undetected for hours or days.", "Combines 4 live feeds with ML, RDAP age & web brand verification for instant zero-day detection."],
            ["URL-Only ML Models\n(URLNet, PhishHaven)", "Blind to page content on abused SaaS hosts; over-flag legitimate /login paths.", "Fuses multi-source URL AI (90.49% Acc) with live DOM AI, Tranco 1M & official SSL/RDAP."],
            ["HTML/DOM Scanners\n(HTMLPhish)", "Break on HTTP 202/403 anti-bot WAF pages & client-rendered JS SPAs.", "Detects WAF/CAPTCHA & JS SPA shells cleanly and degrades gracefully without false alarms."],
            ["Fixed-Brand Visual Detectors\n(VisualPhishNet, Phishpedia)", "Tied to static logo/screenshot galleries; miss regional banks & .bank.in.", "Dynamic Wikidata P856 + DuckDuckGo official domain lookup + Spatial OCR & Headless Edge diffing."],
            ["Black-Box Scanners", "Return a single opaque score with zero per-layer explainability.", "VirusTotal-style vendor grid (8–9 engines), ranked signals, network details & JSON audit export."],
        ],
        [2.7, 4.4, 5.1], font_pt=11.5,
    )

    # ---------------- SLIDE 5: LITERATURE SURVEY ----------------
    sl = new_content_slide("3. Literature Survey (10+ Peer-Reviewed Studies) & Gaps")
    _add_table(
        sl, 0.45, 1.18, 12.4, 5.8,
        ["Ref", "Authors & Year", "Method / Focus", "Identified Research Gap"],
        [
            ["[1][2]", "Zhang et al. (2007); Almomani et al. (2013)", "CANTINA TF-IDF heuristics & phishing email survey", "Fails on image/non-text kits; static signatures decay rapidly."],
            ["[3]", "Mohammad et al. (2014)", "UCI Phishing Websites Dataset (30 URL/SSL/DOM features)", "Small legacy dataset; lacks modern SaaS abuse & visual spoofs."],
            ["[4][5]", "Le et al. (2018); Sahingoz et al. (2019)", "URLNet CNN & NLP lexical URL Random Forest", "URL-only models misclassify real /login paths & ignore HTML."],
            ["[6]", "Le Pochat et al. (2019)", "Tranco hardened Top-1M domain ranking (NDSS)", "Naively trusting Top-1M passes abused multi-tenant hosts."],
            ["[7][8]", "Sameen et al. (2020); Opara et al. (2020)", "PhishHaven ensemble & HTMLPhish HTML CNN", "Single-modality models break on WAF/CAPTCHA & JS SPAs."],
            ["[9]-[11]", "Abdelnabi (2020); Lin (2021); Liu (2022)", "VisualPhishNet, Phishpedia & PhishIntention", "Locked to static pre-saved brand galleries; heavy CNN latency."],
            ["[12]", "Prasad & Chandra (2024)", "PhiUSIIL 235,795-URL multimodal dataset", "Dataset artifacts (URLSimilarityIndex, www.* root-only) inflate models."],
        ],
        [0.85, 2.75, 4.1, 4.7], font_pt=11,
    )

    # ---------------- SLIDE 6: PROBLEM STATEMENT & OBJECTIVES ----------------
    sl = new_content_slide("4. Problem Statement & Framed Objectives")
    _add_bullets(sl, 0.65, 1.2, 12.0, 1.8, [
        ("Problem Statement", "Existing tools rely on reactive blacklists, leak-prone single-modality ML models that over-flag real login pages, DOM scrapers that fail on WAF/SPA pages, or static brand galleries that miss regional institutions."),
    ], font_size=15)
    _add_bullets(sl, 0.65, 2.65, 12.0, 4.4, [
        ("Objective 1 — Leak-Free Multi-Source URL AI", "Train a 34-feature lexical/entropy + Char 3–5 N-gram TF-IDF classifier across phishing_site_urls.csv & PhiUSIIL using domain-grouped GroupShuffleSplit."),
        ("Objective 2 — Scale-Invariant DOM & WAF Handling", "Build a 29-feature structural DOM classifier excluding minified-HTML biases with automatic HTTP 202/403 WAF and JS SPA shell detection."),
        ("Objective 3 — Zero-Hardcoding Internet Intelligence", "Fuse Tranco Top-1M (excluding free hosts), RDAP age, certifi SSL, 4 live feeds/DNSBLs, and live Wikidata P856 / DuckDuckGo brand verification."),
        ("Objective 4 — OCR, QR & Headless Edge Visual Diffing", "Detect address-bar URLs, QR phishing, social-engineering cues, and visual/content mismatches via live headless Edge captures."),
    ], font_size=14.5)

    # ---------------- SLIDE 7: DETAILED DESIGN & FLOWCHART ----------------
    sl = new_content_slide("5. Detailed Design & System Architecture")
    _add_picture_fit(
        sl, ASSETS_DIR / "system_architecture.png",
        0.5, 1.12, 12.33, 6.05,
        "Fig. 1: PhishLens Concurrent Multi-Engine Architecture & Adaptive Risk Fusion Pipeline",
    )

    # ---------------- SLIDE 8: IMPLEMENTATION ----------------
    sl = new_content_slide("6. Implementation (Python Concepts & Architecture)")
    _add_table(
        sl, 0.55, 1.25, 12.2, 5.6,
        ["Python Concept / Library", "Implementation Role in PhishLens Backend"],
        [
            ["ThreadPoolExecutor (concurrent.futures)", "Runs live HTML fetch, RDAP, OpenPhish, Spamhaus DBL, SURBL & PhishStats concurrently (~1.5–3s latency)."],
            ["@lru_cache & In-Memory Caching", "Memoizes live Wikidata P856 / DuckDuckGo resolutions and caches 30-min OpenPhish feeds & 1M Tranco ranks."],
            ["SSRF Guard & TLS (socket, ipaddress, ssl, certifi)", "Blocks private/loopback/link-local IPs before outbound requests; validates modern CDN certificates via certifi."],
            ["Scikit-learn Pipelines & Ensembles", "HistGradientBoosting, Char 3–5 N-gram TfidfVectorizer + LogisticRegression, RandomForest & GroupShuffleSplit."],
            ["HTML Parsing & Regex (BeautifulSoup, lxml, re)", "Extracts 29 DOM structural features, scheme-free URLs, and detects RBI .bank.in / .fin.in suffixes via tldextract."],
            ["Computer Vision & Headless Edge (cv2, RapidOCR, ImageHash)", "Decodes QR codes, reads spatial address bars, computes 64-bit pHash/dHash & runs headless Edge in sandboxed temp dirs."],
            ["FastAPI Async API & Type Hints", "Multipart form/file endpoints (/api/scan, /api/benchmarks) connected to Next.js 16 TypeScript UI."],
        ],
        [4.1, 8.1], font_pt=12,
    )

    # ---------------- SLIDE 9: TESTING & TRACK A BENCHMARKS ----------------
    sl = new_content_slide("7. Testing & Multi-Source Unseen-Domain Benchmarks")
    ta = METRICS["track_a_results"]
    _add_table(
        sl, 0.55, 1.2, 6.2, 3.6,
        ["Track A Model (30,834 Unseen Domains)", "Acc", "F1", "AUC", "FPR"],
        [[k, f"{v['accuracy']*100:.1f}%", f"{v['f1']*100:.1f}%", f"{v['roc_auc']:.3f}", f"{v['fpr']*100:.1f}%"] for k, v in ta.items()],
        [3.2, 0.75, 0.75, 0.75, 0.75], font_pt=10.5,
    )
    _add_bullets(sl, 0.55, 5.05, 6.2, 2.0, [
        ("Zero Domain Leakage", "Evaluated with GroupShuffleSplit on eTLD+1 domain."),
        ("Live 0-Day OpenPhish", "88.16% URL-only recall (vs 23.03% heuristic); 20/20 (100%) in full multi-engine mode."),
        ("Real-World Live Audit", "27/27 diverse sites (banks, SaaS, college, SPAs) verified LEGITIMATE (0% FPR)."),
    ], font_size=12.5)
    _add_picture_fit(sl, REPORTS_DIR / "track_a_url_comparison.png", 6.95, 1.2, 5.85, 5.85)

    # ---------------- SLIDE 10: TRACK B ABLATION & ROC ----------------
    sl = new_content_slide("8. Leak-Free Modality Ablation & ROC Analysis")
    tb = METRICS["track_b_results"]
    _add_table(
        sl, 0.55, 1.15, 12.2, 2.15,
        ["Track B Ablation (PhiUSIIL — 46,721 Unseen Domains, Leakage Removed)", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "FPR"],
        [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in tb.items()],
        [5.0, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2], font_pt=11,
    )
    _add_picture_fit(sl, REPORTS_DIR / "track_b_ablation.png", 0.55, 3.45, 6.1, 3.65)
    _add_picture_fit(sl, REPORTS_DIR / "roc_curve.png", 6.9, 3.45, 5.9, 3.65)

    # ---------------- SLIDE 11: OUTPUT SCREENSHOTS (SCANNER) ----------------
    sl = new_content_slide("9. Results & Output Snapshots — Live Multi-Engine Scanner")
    _add_picture_fit(sl, ASSETS_DIR / "ss_github_legit.png", 0.45, 1.25, 6.15, 5.4, "Legitimate Site Verification: GitHub Login (0/8 Flagged, Risk 1/100)")
    _add_picture_fit(sl, ASSETS_DIR / "ss_phishing.png", 6.75, 1.25, 6.15, 5.4, "Active Phishing Detection: OpenPhish Target (5/8 Flagged, Risk 96/100)")

    # ---------------- SLIDE 12: OUTPUT SCREENSHOTS (BENCHMARKS & ARCHITECTURE) ----------------
    sl = new_content_slide("10. Results & Output Snapshots — Benchmarks & Comparison")
    _add_picture_fit(sl, ASSETS_DIR / "ss_benchmarks.png", 0.45, 1.25, 6.15, 5.4, "Built-in Leak-Free Evaluation & Ablation Dashboard")
    _add_picture_fit(sl, ASSETS_DIR / "ss_how_it_works.png", 6.75, 1.25, 6.15, 5.4, "System Pipeline & Existing-Systems Novelty Matrix")

    # ---------------- SLIDE 13: CONCLUSION, FUTURE WORK & REFERENCES ----------------
    sl = new_content_slide("11. Conclusion, Future Enhancements & References")
    _add_bullets(sl, 0.55, 1.2, 5.9, 5.8, [
        ("Conclusion", "PhishLens unifies multi-source ML (90.49% unseen URL Acc, 99.69% multimodal Acc), 4 live feeds/DNSBLs, Tranco + RDAP + SSL, live Wikidata brand resolution, and headless Edge visual diffing with 0/27 false positives and 20/20 live OpenPhish detection."),
        ("Future Enhancements", "Manifest V3 pre-navigation browser extension; fine-tuned Siamese UI vision model; raw .eml email SPF/DKIM/DMARC attachment scanner."),
    ], font_size=13.5)
    _add_bullets(sl, 6.7, 1.2, 6.05, 5.8, [
        ("[1] Zhang et al.", "CANTINA, WWW '07."),
        ("[2] Almomani et al.", "Phishing Email Survey, IEEE COMST, 2013."),
        ("[3] Mohammad et al.", "UCI Phishing Dataset, Neural Comput. Appl., 2014."),
        ("[4][5] Le et al. (2018); Sahingoz et al. (2019)", "URLNet & URL NLP ML (ESWA)."),
        ("[6] Le Pochat et al.", "Tranco Top Sites Ranking, NDSS '19."),
        ("[7][8] Sameen et al.; Opara et al. (2020)", "PhishHaven (IEEE Access) & HTMLPhish (IJCNN)."),
        ("[9]-[11] Abdelnabi (2020); Lin (2021); Liu (2022)", "VisualPhishNet, Phishpedia & PhishIntention."),
        ("[12] Prasad & Chandra (2024)", "PhiUSIIL, Computers & Security, vol. 136."),
    ], font_size=11.5)

    # Reorder slides so template's Slide 4 ("Suggestions / Questions") & Slide 5 ("Thank you !") move to the very end
    sldIdLst = prs.slides._sldIdLst
    ids = list(sldIdLst)
    # Original order: [0:Title, 1:Agenda, 2:Content1, 3:Questions, 4:ThankYou, 5..N:Content2..K]
    q_el = ids[3]
    t_el = ids[4]
    sldIdLst.remove(q_el)
    sldIdLst.remove(t_el)
    sldIdLst.append(q_el)
    sldIdLst.append(t_el)

    out_pptx = DOCS_DIR / "PhishLens_Presentation.pptx"
    prs.save(str(out_pptx))
    print("Generated PPTX:", out_pptx, "Total slides:", len(prs.slides))


if __name__ == "__main__":
    main()
