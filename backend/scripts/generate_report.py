"""Generate complete academic Project Report / White Paper in both DOCX and PDF formats."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors as rl_colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
REPORTS_DIR = BACKEND_DIR / "reports"
DOCS_DIR = ROOT_DIR / "docs"
ASSETS_DIR = DOCS_DIR / "assets"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

METRICS = json.loads((REPORTS_DIR / "evaluation_metrics.json").read_text(encoding="utf-8"))

PROJECT_TITLE = "PhishLens: Multimodal Phishing & Visual Brand-Spoofing Detection Platform"
COURSE_LINE = "Application Development (APP) Mini Project Report"
COLLEGE = "B.M.S. College of Engineering"
SUB_INST = "(An Autonomous Institute, Affiliated to VTU, Belagavi)"
DEPT = "Department of Machine Learning (AI & ML)"
SEM_SEC = "3rd Semester, Section A"
STUDENTS = [
    ("Preetham S J", "1BM26AI441-T"),
    ("Kaushal BM", "1BF25AI061"),
]

# 10 verified peer-reviewed papers + dataset/reputation papers
LIT_PAPERS = [
    (
        "[1]",
        "Zhang, Hong & Cranor (2007)",
        "CANTINA: Content-Based Phishing Detection (WWW '07)",
        "TF-IDF keyword extraction + search-engine domain lookup.",
        "Fails on non-text/image-heavy phishing kits and suffers latency from external search dependency.",
    ),
    (
        "[2]",
        "Almomani et al. (2013)",
        "Survey of Phishing Email Filtering Techniques (IEEE COMST)",
        "Taxonomizes lexical, header, and ML filtering methods across phishing stages.",
        "Highlights rapid decay of static signatures against zero-day obfuscated campaigns.",
    ),
    (
        "[3]",
        "Mohammad, Thabtah & McCluskey (2014)",
        "UCI Phishing Websites / Self-Structuring NN",
        "Defined 30 hand-crafted URL, SSL, and DOM features for phishing classification.",
        "Small legacy dataset (~11k rows) lacks modern SaaS hosting abuse and visual brand spoofing.",
    ),
    (
        "[4]",
        "Le et al. (2018)",
        "URLNet: Deep Learning URL Representation (arXiv)",
        "Character- and word-level CNNs for raw URL classification without manual engineering.",
        "URL-only paradigm cannot inspect page HTML forms or cloned login appearance.",
    ),
    (
        "[5]",
        "Sahingoz et al. (2019)",
        "ML-Based Phishing Detection from URLs (ESWA)",
        "Compared NLP lexical features across Random Forest and traditional ML classifiers.",
        "Over-flags legitimate deep authentication paths (/login, /oauth) absent from training crawls.",
    ),
    (
        "[6]",
        "Le Pochat et al. (2019)",
        "Tranco: Hardened Top Sites Ranking (NDSS '19)",
        "Introduced manipulation-resistant Top-1M domain ranking combining Alexa/Majestic/Umbrella.",
        "Top-1M rank alone trusts multi-tenant cloud domains (firebaseapp.com, workers.dev) abused by phishers.",
    ),
    (
        "[7]",
        "Sameen, Han & Hwang (2020)",
        "PhishHaven: Real-Time AI Phishing URL Detector (IEEE Access)",
        "Ensemble URL model detecting human-crafted and DeepPhish AI-generated URLs.",
        "Operates purely on URL strings; blind when phishing kits sit on clean compromised domains.",
    ),
    (
        "[8]",
        "Opara, Wei & Chen (2020)",
        "HTMLPhish: Deep Learning on HTML Analysis (IJCNN '20)",
        "Character/word CNNs over raw HTML content for language-independent page classification.",
        "Fails when target websites block automated scrapers via WAF/CAPTCHA or ship client-only JS SPAs.",
    ),
    (
        "[9]",
        "Abdelnabi, Krombholz & Fritz (2020)",
        "VisualPhishNet: Visual Similarity Detection (ACM CCS '20)",
        "Triplet-network visual similarity comparing page screenshots against known brand layouts.",
        "Requires large static curated brand screenshot galleries and misses novel non-target brands.",
    ),
    (
        "[10]",
        "Lin et al. (2021) & Liu et al. (2022)",
        "Phishpedia & PhishIntention (USENIX Security '21/'22)",
        "Logo detection + Siamese brand matching + interactive credential-intention verification.",
        "Computationally heavy CNN pipelines tied to fixed target brand lists rather than live web resolution.",
    ),
    (
        "[11]",
        "Prasad & Chandra (2023/2024)",
        "PhiUSIIL Framework & Dataset (Computers & Security)",
        "235,795-URL multimodal dataset combining URL similarity indexing and HTML/DOM features.",
        "Contains dataset artifacts (URLSimilarityIndex, root-only www.* legitimate URLs) that inflate naive models.",
    ),
]

EXISTING_VS_PHISHLENS = [
    (
        "Static Blocklists (Google Safe Browsing, PhishTank)",
        "Reactive-only; newly registered zero-day phishing domains remain undetected for hours or days until reported.",
        "Combines 4 live feeds (OpenPhish, Spamhaus DBL, SURBL, PhishStats) with ML, RDAP age, and live web verification for zero-day coverage.",
    ),
    (
        "URL-Only ML Classifiers (URLNet, PhishHaven)",
        "Blind to page content on abused cloud hosts (workers.dev, vercel.app, blogspot.com) and over-flag legitimate /login URLs.",
        "Fuses multi-source URL ML (Lexical + Char-Ngram, 90.49% AUC 0.9609) with live DOM ML, Tranco Top-1M reputation (excluding free hosts), and official SSL/RDAP.",
    ),
    (
        "HTML/DOM-Only Scanners (HTMLPhish)",
        "Break on HTTP 202/403 anti-bot WAF/CAPTCHA pages and empty client-rendered JS SPAs (e.g., Amazon, Spotify, Reddit).",
        "Detects WAF/CAPTCHA and JS SPA shells cleanly, skipping static DOM scoring and falling back gracefully to URL + DNSBL + RDAP + Reputation.",
    ),
    (
        "Fixed-Brand Visual Tools (VisualPhishNet, Phishpedia)",
        "Locked to pre-stored brand logo/screenshot galleries; miss regional banks/services (e.g., Zerodha, Canara Bank, .bank.in).",
        "Queries Wikidata (P856) and DuckDuckGo live over the internet for any organization, plus Spatial OCR, QR decoding, and Headless Edge visual diffing.",
    ),
    (
        "Black-Box Scanners",
        "Return a single opaque verdict without explaining which layer flagged the site or why.",
        "VirusTotal-style vendor grid (8-9 independent engines), ranked risk/trust signals, network/TLS/RDAP telemetry, and JSON audit export.",
    ),
]

IEEE_REFS = [
    "[1] Y. Zhang, J. I. Hong, and L. F. Cranor, \"CANTINA: A Content-Based Approach to Detecting Phishing Web Sites,\" Proc. 16th Int. Conf. World Wide Web (WWW), 2007.",
    "[2] A. Almomani et al., \"A Survey of Phishing Email Filtering Techniques,\" IEEE Communications Surveys & Tutorials, vol. 15, no. 4, pp. 2070-2090, 2013.",
    "[3] R. M. Mohammad, F. Thabtah, and L. McCluskey, \"Predicting Phishing Websites Based on Self-Structuring Neural Network,\" Neural Computing and Applications, vol. 25, pp. 443-458, 2014.",
    "[4] H. Le, Q. Pham, D. Sahoo, and S. C. H. Hoi, \"URLNet: Learning a URL Representation with Deep Learning for Malicious URL Detection,\" arXiv:1802.03162, 2018.",
    "[5] O. K. Sahingoz, E. Buber, O. Demir, and B. Diri, \"Machine Learning Based Phishing Detection from URLs,\" Expert Systems with Applications, vol. 117, pp. 345-357, 2019.",
    "[6] V. Le Pochat et al., \"Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation,\" NDSS Symposium, 2019.",
    "[7] M. Sameen, K. Han, and S. O. Hwang, \"PhishHaven—An Efficient Real-Time AI Phishing URLs Detection System,\" IEEE Access, vol. 8, pp. 83425-83443, 2020.",
    "[8] C. Opara, B. Wei, and Y. Chen, \"HTMLPhish: Enabling Phishing Web Page Detection by Applying Deep Learning Techniques on HTML Analysis,\" IJCNN, 2020.",
    "[9] S. Abdelnabi, K. Krombholz, and M. Fritz, \"VisualPhishNet: Zero-Day Phishing Website Detection by Visual Similarity,\" Proc. ACM CCS, pp. 1681-1698, 2020.",
    "[10] Y. Lin et al., \"Phishpedia: A Hybrid Deep Learning Based Approach to Visually Identify Phishing Webpages,\" 30th USENIX Security Symposium, pp. 3693-3710, 2021.",
    "[11] R. Liu et al., \"Inferring Phishing Intention via Webpage Appearance and Dynamics: A Deep Vision Based Approach,\" 31st USENIX Security Symposium, pp. 3011-3028, 2022.",
    "[12] A. Prasad and S. Chandra, \"PhiUSIIL: A Diverse Security Profile Empowered Phishing URL Detection Framework Based on Similarity Index and Incremental Learning,\" Computers & Security, vol. 136, 103545, 2024.",
]


def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def _add_docx_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = h
        _set_cell_shading(hdr_cells[j], "1E3A8A")
        for p in hdr_cells[j].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(255, 255, 255)
                r.font.name = "Times New Roman"

    for i, row_data in enumerate(rows):
        cells = table.rows[i + 1].cells
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            cells[j].text = val
            _set_cell_shading(cells[j], bg)
            for p in cells[j].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
                    r.font.name = "Times New Roman"

    if col_widths:
        for row in table.rows:
            for j, w in enumerate(col_widths):
                row.cells[j].width = Inches(w)
    doc.add_paragraph()


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.color.rgb = RGBColor(15, 23, 42) if level == 1 else RGBColor(30, 58, 138)


def _add_body(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(11)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)


def _add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if lead:
        rl = p.add_run(lead)
        rl.bold = True
        rl.font.name = "Times New Roman"
        rl.font.size = Pt(10.5)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)


def _add_img_docx(doc: Document, img_path: Path, width_in: float, caption: str) -> None:
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(9.5)
    rc.font.name = "Times New Roman"


def build_docx() -> Path:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.95)
        section.right_margin = Inches(0.95)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11)

    # ---------------- 1. COVER PAGE ----------------
    p_col = doc.add_paragraph()
    p_col.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p_col.add_run(COLLEGE.upper() + "\n")
    r1.bold = True
    r1.font.size = Pt(18)
    r1.font.color.rgb = RGBColor(30, 58, 138)
    r2 = p_col.add_run(SUB_INST + "\n")
    r2.italic = True
    r2.font.size = Pt(11)
    r3 = p_col.add_run(DEPT + "\n")
    r3.bold = True
    r3.font.size = Pt(13)
    r4 = p_col.add_run("(UG Program: B.E. in Artificial Intelligence and Machine Learning)")
    r4.font.size = Pt(10.5)

    logo_path = ASSETS_DIR / "bmsce_logo.png"
    if logo_path.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.add_run().add_picture(str(logo_path), width=Inches(1.25))

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = p_course.add_run(f"\n{COURSE_LINE}\n\n")
    rc.bold = True
    rc.font.size = Pt(13)
    rt = p_course.add_run(PROJECT_TITLE)
    rt.bold = True
    rt.font.size = Pt(17)
    rt.font.color.rgb = RGBColor(15, 23, 42)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.add_run("\nSubmitted in partial fulfillment of the requirements for the 3rd Semester B.E. APP Project\n\n").italic = True

    _add_docx_table(
        doc,
        ["Student Name", "USN", "Department", "Semester & Section"],
        [[name, usn, "AIML", SEM_SEC] for name, usn in STUDENTS],
        col_widths=[1.8, 1.5, 1.4, 1.8],
    )

    p_guide = doc.add_paragraph()
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide.add_run("\nUnder the Guidance of\n").italic = True
    rg = p_guide.add_run("[Faculty Guide Name]\n")
    rg.bold = True
    rg.font.size = Pt(12)
    p_guide.add_run("[Designation], Department of Machine Learning\nB.M.S. College of Engineering, Bengaluru\nDecember 2026")
    doc.add_page_break()

    # ---------------- 2. CERTIFICATE ----------------
    _add_heading(doc, "CERTIFICATE", level=1)
    if logo_path.exists():
        p_l2 = doc.add_paragraph()
        p_l2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_l2.add_run().add_picture(str(logo_path), width=Inches(0.95))
    _add_body(
        doc,
        f"This is to certify that the Application Development (APP) project work entitled "
        f"\"{PROJECT_TITLE}\" is a bonafide work carried out by Preetham S J (1BM26AI441-T) and "
        f"Kaushal BM (1BF25AI061), students of {SEM_SEC}, {DEPT}, {COLLEGE}, Bengaluru, "
        f"in partial fulfillment of the academic requirements for the B.E. program during the academic year 2026-27.",
    )
    doc.add_paragraph("\n\n")
    _add_docx_table(
        doc,
        ["Signature of Faculty Guide", "Signature of Head of Department", "Signature of Examiner"],
        [["\n\n[Faculty Guide Name]\nDept. of Machine Learning", "\n\n[HOD Name]\nDept. of Machine Learning", "\n\nExternal / Internal Examiner"]],
        col_widths=[2.1, 2.2, 2.2],
    )
    doc.add_page_break()

    # ---------------- 3. ACKNOWLEDGEMENT ----------------
    _add_heading(doc, "ACKNOWLEDGEMENT", level=1)
    _add_body(
        doc,
        f"We express our sincere gratitude to the Management and Principal of {COLLEGE}, Bengaluru, "
        f"and to the Head of the {DEPT}, for providing the academic environment and computing facilities "
        f"necessary to carry out this project.",
    )
    _add_body(
        doc,
        "We extend our heartfelt thanks to our project guide, [Faculty Guide Name], for continuous encouragement, "
        "constructive research guidance, and insistence on scientific rigor and genuine experimentation throughout "
        "the development of PhishLens. We also thank our peers, faculty reviewers, and the open-source research "
        "communities behind UCI PhiUSIIL, OpenPhish, Tranco, Spamhaus, SURBL, Wikidata, and Scikit-learn.",
    )
    doc.add_page_break()

    # ---------------- 4. ABSTRACT ----------------
    _add_heading(doc, "ABSTRACT", level=1)
    _add_body(
        doc,
        "Phishing attacks increasingly bypass traditional blocklists and unimodal URL filters by abusing trusted cloud "
        "hosting platforms (such as Cloudflare Workers, Vercel, GitHub Pages, and Framer), employing short-lived zero-day "
        "domains, and presenting visually deceptive login or banking interfaces. This project presents PhishLens, a "
        "VirusTotal-style multimodal phishing and visual brand-spoofing detection web application built with a FastAPI "
        "machine-learning backend and a Next.js TypeScript frontend.",
    )
    _add_body(
        doc,
        "To eliminate dataset leakage and train-serve skew common in existing academic studies, our evaluation strictly "
        "separates unseen domains via GroupShuffleSplit, excludes dataset-construction shortcuts in the 235,795-row UCI "
        "PhiUSIIL corpus (URLSimilarityIndex, TLDLegitimateProb, URLCharProb, IsHTTPS, and minified-HTML line counts), "
        "and augments URL training with phishing_site_urls.csv to learn realistic deep paths. PhishLens executes eight "
        "to nine independent detection checks concurrently: four live threat feeds/DNSBLs (OpenPhish, Spamhaus DBL, "
        "SURBL, PhishStats), a dual-branch URL classifier (HistGradientBoosting + Character 3-5 N-gram TF-IDF achieving "
        "90.49% accuracy and 0.9609 ROC-AUC across 30,834 unseen domains), a leak-free DOM structural classifier (99.67% "
        "accuracy across 46,721 unseen domains), a two-stage multimodal meta-fusion classifier (99.69% accuracy), live "
        "Tranco Top-1M and RDAP domain-age verification, dynamic Wikidata P856/DuckDuckGo brand resolution (zero hardcoded "
        "brand lists), and a Spatial OCR + QR + headless Microsoft Edge visual diffing engine.",
    )
    _add_body(
        doc,
        "End-to-end live verification across 27 diverse real-world websites (global platforms, Indian RBI .bank.in portals, "
        "brokerages, and college domains) and 20 active OpenPhish URLs achieved 0/27 false positives and 20/20 (100%) "
        "multi-engine phishing detection.",
    )
    doc.add_page_break()

    # ---------------- 5. TABLE OF CONTENTS ----------------
    _add_heading(doc, "TABLE OF CONTENTS", level=1)
    toc_rows = [
        ["1", "Introduction & Comparison with Existing Systems", "05"],
        ["2", "Literature Survey (10 Peer-Reviewed Studies) & Research Gaps", "07"],
        ["3", "Problem Statement", "09"],
        ["4", "Objectives", "09"],
        ["5", "Software and Hardware Requirements", "10"],
        ["6", "System Design & Architecture Flowchart", "11"],
        ["7", "Implementation & Python Concepts Used", "13"],
        ["8", "Source Code, Output Screenshots, Results & Discussion", "15"],
        ["9", "Conclusion & Future Enhancements", "20"],
        ["10", "References", "21"],
    ]
    _add_docx_table(doc, ["Section", "Title", "Ref. Order"], toc_rows, col_widths=[0.9, 4.6, 1.0])
    doc.add_page_break()

    # ---------------- 6. INTRODUCTION ----------------
    _add_heading(doc, "1. INTRODUCTION", level=1)
    _add_body(
        doc,
        "Credential phishing remains the primary initial access vector for financial fraud, corporate account compromise, "
        "and identity theft. Modern attackers no longer rely solely on misspelled HTTP domains; instead, they deploy "
        "automated phishing kits behind free HTTPS certificates on reputable multi-tenant infrastructure (such as "
        "workers.dev, pages.dev, vercel.app, firebaseapp.com, and blogspot.com), embed malicious links inside QR codes "
        "('quishing'), and clone brand login pages pixel-for-pixel.",
    )
    _add_body(
        doc,
        "Conventional defenses suffer from structural blind spots. Static blocklists cannot intercept brand-new domains "
        "during the critical zero-day window immediately after launch. Unimodal URL classifiers misclassify legitimate "
        "authentication endpoints (/login, /signin, /oauth2) while missing clean URLs hosting malicious forms. Conversely, "
        "DOM-only scrapers fail when websites return HTTP 202/403 anti-bot WAF/CAPTCHA pages or render via client-side "
        "JavaScript single-page applications (SPAs).",
    )
    _add_body(
        doc,
        "PhishLens addresses these limitations through a unified, VirusTotal-inspired multi-engine architecture that "
        "combines independent threat intelligence, domain-grouped machine learning, live internet brand verification, "
        "and computer-vision screenshot inspection with transparent per-engine explainability.",
    )

    _add_heading(doc, "1.1 Comparison with Existing Systems, Limitations & Novelty", level=2)
    _add_docx_table(
        doc,
        ["Existing System / Category", "Key Limitations", "How PhishLens Addresses It (Novelty)"],
        [[a, b, c] for a, b, c in EXISTING_VS_PHISHLENS],
        col_widths=[1.8, 2.3, 2.4],
    )

    # ---------------- 7. LITERATURE SURVEY ----------------
    _add_heading(doc, "2. LITERATURE SURVEY & RESEARCH GAPS", level=1)
    _add_body(
        doc,
        "A comprehensive survey of 11 foundational peer-reviewed publications (covering 10 core anti-phishing architectures "
        "and benchmark corpora from 2007 to 2024) was conducted to identify recurring limitations and directly frame the "
        "objectives of PhishLens.",
    )
    _add_docx_table(
        doc,
        ["Ref", "Authors & Year", "Title / Venue", "Key Contribution", "Identified Gap / Limitation"],
        [[r, ay, t, k, g] for r, ay, t, k, g in LIT_PAPERS],
        col_widths=[0.45, 1.25, 1.55, 1.65, 1.6],
    )
    _add_heading(doc, "2.1 Research Gaps Synthesized from Literature", level=2)
    _add_bullet(doc, "Gap 1 — Dataset Bias & Leakage: ", "Benchmark datasets like PhiUSIIL [11] embed crawl-index shortcuts (URLSimilarityIndex) and contain 100% root-only www.* legitimate URLs, inflating naive URL accuracies while failing on real /login paths.")
    _add_bullet(doc, "Gap 2 — Scraper & SPA Fragility: ", "HTML-only models [8] assume static 200 OK HTML, breaking on modern HTTP 202 AWS WAF challenges, Cloudflare 403s, and React/Next.js JS SPAs.")
    _add_bullet(doc, "Gap 3 — Static Brand Lock-In: ", "Visual approaches [9][10] rely on fixed screenshot/logo galleries, failing on regional banks, brokerages, or newly introduced banking TLDs (.bank.in).")
    _add_bullet(doc, "Gap 4 — Lack of Multi-Engine Consensus: ", "Few academic prototypes unify live DNSBLs, threat feeds, RDAP age, ML classifiers, and visual diffing into an explainable VirusTotal-style verdict.")

    # ---------------- 8. PROBLEM STATEMENT & OBJECTIVES ----------------
    _add_heading(doc, "3. PROBLEM STATEMENT", level=1)
    _add_body(
        doc,
        "Existing phishing detection tools either rely on reactive blacklists that miss zero-day domains, operate on a "
        "single modality (URL-only or HTML-only) vulnerable to cloud-hosting abuse and WAF blocking, or tie visual "
        "impersonation checks to static brand galleries. Furthermore, academic ML models trained without domain-grouped "
        "splits or leakage removal suffer high false-positive rates on genuine login portals. There is a critical need "
        "for a genuine, explainable, multi-engine web application capable of inspecting arbitrary URLs, live webpage "
        "structures, domain provenance, and uploaded screenshots in real time.",
    )

    _add_heading(doc, "4. OBJECTIVES (FRAMED FROM LITERATURE SURVEY)", level=1)
    _add_bullet(doc, "Objective 1 (Leak-Free Multi-Source URL Modeling): ", "Design a 34-feature lexical/entropy + character 3-5 n-gram TF-IDF URL classifier trained across phishing_site_urls.csv and PhiUSIIL with domain-grouped GroupShuffleSplit validation (addressing [4][5][11]).")
    _add_bullet(doc, "Objective 2 (Scale-Invariant DOM Inspection & Graceful Fallback): ", "Construct a 29-feature HTML/DOM classifier excluding minified-line biases and implement automatic WAF/CAPTCHA/SPA shell filtering (addressing [8][11]).")
    _add_bullet(doc, "Objective 3 (Dynamic Internet Brand & Reputation Verification): ", "Integrate Tranco Top-1M rankings [6] (excluding free multi-tenant hosts), live RDAP age, SSL verification, 4 live threat feeds/DNSBLs, and live Wikidata P856 / DuckDuckGo brand verification without hardcoded brand dictionaries (addressing [6][9][10]).")
    _add_bullet(doc, "Objective 4 (Screenshot OCR, QR & Headless Visual Diffing): ", "Implement Spatial Neural OCR, OpenCV QR decoding, and live headless Edge screenshot comparison to catch mismatched or forged UI screenshots (addressing [9][10]).")
    _add_bullet(doc, "Objective 5 (VirusTotal-Style Full-Stack Web App): ", "Deliver a production-ready FastAPI + Next.js web application presenting per-engine consensus, transparent risk signals, and exportable JSON audit reports.")

    # ---------------- 9. SOFTWARE & HARDWARE REQUIREMENTS ----------------
    _add_heading(doc, "5. SOFTWARE AND HARDWARE REQUIREMENTS", level=1)
    _add_docx_table(
        doc,
        ["Category", "Component / Specification", "Purpose in PhishLens"],
        [
            ["Software (Backend)", "Python 3.14.10, FastAPI 0.166, Uvicorn 0.56", "Asynchronous REST API, concurrent engine execution, file upload handling"],
            ["Software (ML & Data)", "Scikit-learn 1.9.1, Pandas 3.1.2, NumPy 2.5.5, Joblib", "Feature engineering, HistGBM, TF-IDF + LR, GroupShuffleSplit benchmarking"],
            ["Software (Web & CV)", "BeautifulSoup4, lxml, httpx, certifi, tldextract, RapidOCR, OpenCV, ImageHash", "HTML DOM parsing, SSRF-guarded HTTP/TLS, OCR, QR decoding, pHash/dHash"],
            ["Software (Frontend)", "Next.js 16.5.1, React 19.3, TypeScript 5, Tailwind CSS 4", "VirusTotal-style multi-tab dashboard, drag-and-drop scanner, benchmark views"],
            ["Live Browser Engine", "Microsoft Edge (Headless --headless=new)", "On-demand 1280x720 live webpage capture for visual & OCR diffing"],
            ["Hardware (Dev/Runtime)", "64-bit x86 CPU (>= 4 cores), 8 GB+ RAM, SSD, Broadband Internet", "Model training (~2 min), concurrent live API/RDAP/DNSBL lookups (<3s/scan)"],
        ],
        col_widths=[1.5, 2.5, 2.5],
    )

    # ---------------- 10. SYSTEM DESIGN / FLOWCHART ----------------
    _add_heading(doc, "6. SYSTEM DESIGN & ARCHITECTURE FLOWCHART", level=1)
    _add_body(
        doc,
        "PhishLens follows a modular four-stage concurrent pipeline (Fig. 6.1). When a user submits a URL, webpage "
        "screenshot, or raw HTML, a ThreadPoolExecutor dispatches independent fetches and reputation lookups in parallel "
        "while an SSRF IP filter blocks private, loopback, and link-local addresses prior to any outbound socket call.",
    )
    _add_img_docx(
        doc,
        ASSETS_DIR / "system_architecture.png",
        6.3,
        "Fig. 6.1: PhishLens Concurrent Multi-Engine Architecture & Two-Stage Fusion Pipeline.",
    )
    _add_heading(doc, "6.1 Key Mathematical Formulations", level=2)
    _add_bullet(doc, "URL Shannon Entropy: ", "H(U) = -sum_i p(c_i) log2 p(c_i), measuring character randomness over the scheme-stripped URL string to expose DGA/random-token phishing URLs.")
    _add_bullet(doc, "Dual-Branch URL Score: ", "P_url(U) = 0.45 * P_HistGBM(x_lex) + 0.55 * P_CharNgram(u_str), combining 34 tabular lexical features with character 3-5 n-gram TF-IDF logistic regression.")
    _add_bullet(doc, "Two-Stage Multimodal Meta-Fusion: ", "P_multi(U, D) = sigma(w_0 + w_1 * P_url + w_2 * P_dom), trained on domain-grouped splits so multi-source URL probabilities combine cleanly with DOM structure without PhiUSIIL path-length bias.")
    _add_bullet(doc, "Perceptual Visual Similarity: ", "S_vis = 0.45*(1 - d_pHash/64) + 0.30*(1 - d_dHash/64) + 0.25*cos(h_RGB_up, h_RGB_live), paired with OCR token Jaccard overlap.")

    # ---------------- 11. IMPLEMENTATION (PYTHON CONCEPTS USED) ----------------
    _add_heading(doc, "7. IMPLEMENTATION (PYTHON CONCEPTS USED)", level=1)
    _add_body(
        doc,
        "The backend (d:\\APP\\backend) leverages modern Python engineering concepts across feature extraction, live "
        "network safety, machine learning, and API orchestration:",
    )
    py_concepts = [
        ["Concurrency (concurrent.futures.ThreadPoolExecutor)", "Executes live HTTP/DOM fetch, RDAP query, OpenPhish, Spamhaus DBL, SURBL, and PhishStats concurrently in fusion.py, cutting per-scan latency to ~1.5-3s."],
        ["Caching & Memoization (functools.lru_cache, TTL Cache)", "Caches live Wikidata P856 / DuckDuckGo resolutions (@lru_cache(maxsize=512)) and 30-minute OpenPhish feed snapshots in internet_intel.py."],
        ["Networking, SSL & Security (socket, ssl, ipaddress, certifi)", "Resolves DNS A-records and blocks SSRF private/loopback/link-local IPs via ipaddress.ip_address(); validates TLS certificates against certifi.where()."],
        ["Regular Expressions & Parsing (re, urllib.parse, BeautifulSoup)", "Extracts URL tokens, strips scheme bias, parses HTML forms/scripts/links via lxml BeautifulSoup, and detects WAF/CAPTCHA/SPA shells."],
        ["Scikit-Learn Pipelines & Ensembles", "Combines HistGradientBoostingClassifier, TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5)), LogisticRegression, RandomForestClassifier, and GroupShuffleSplit."],
        ["Computer Vision & OCR (cv2, RapidOCR, PIL, imagehash)", "Decodes QR codes (cv2.QRCodeDetector), computes Canny edge density, extracts spatial OCR address bars, and computes 64-bit pHash/dHash fingerprints."],
        ["Subprocess Automation & Temp Sandboxing", "Launches headless Microsoft Edge inside isolated tempfile.mkdtemp() user-data directories with guaranteed shutil.rmtree cleanup in visual_verifier.py."],
        ["FastAPI & Pydantic Type Annotations", "Async multipart form/file endpoints (UploadFile, Form, FileResponse) with strict type hints and from __future__ import annotations."],
    ]
    _add_docx_table(doc, ["Python Concept / Module", "Application in PhishLens"], py_concepts, col_widths=[2.4, 4.1])

    # ---------------- 12. SOURCE CODE, OUTPUT SCREENSHOTS, RESULTS & DISCUSSION ----------------
    _add_heading(doc, "8. SOURCE CODE, OUTPUT SCREENSHOTS, RESULTS AND DISCUSSION", level=1)
    _add_heading(doc, "8.1 Key Source Code Snippet (Adaptive Multi-Engine Analysis)", level=2)
    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.25)
    rc = p_code.add_run(
        "# Excerpt from backend/app/ml/fusion.py — Parallel Threat Intel + Adaptive Fusion\n"
        "with ThreadPoolExecutor(max_workers=6) as pool:\n"
        "    fut_page = None if html_source else pool.submit(fetch_live_page, norm_url)\n"
        "    fut_rdap = pool.submit(inspect_domain_rdap, reg_dom_init)\n"
        "    fut_op = pool.submit(check_live_openphish, norm_url)\n"
        "    fut_spamhaus = pool.submit(check_spamhaus_dbl, reg_dom_init)\n"
        "    fut_surbl = pool.submit(check_surbl, reg_dom_init)\n"
        "    fut_pstats = pool.submit(check_phishstats_api, reg_dom_init, norm_url)"
    )
    rc.font.name = "Consolas"
    rc.font.size = Pt(8.8)

    _add_heading(doc, "8.2 Quantitative Benchmark Results & Discussion", level=2)
    ta = METRICS["track_a_results"]
    tb = METRICS["track_b_results"]

    _add_body(
        doc,
        "All evaluations were conducted using domain-grouped 80/20 splits (GroupShuffleSplit on registered eTLD+1 "
        "domain) so zero domains overlap between training and testing sets. Table 8.1 shows Track A (172,512 deduplicated "
        "URLs from phishing_site_urls.csv + PhiUSIIL; 30,834 unseen test domains). Table 8.2 shows Track B modality "
        "ablation on PhiUSIIL (46,721 unseen domains) after removing dataset shortcuts (URLSimilarityIndex, TLDLegitimateProb, "
        "URLCharProb, IsHTTPS, LineOfCode, LargestLineLength).",
    )
    _add_docx_table(
        doc,
        ["Track A Model (Unseen Domains)", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "FPR"],
        [
            [k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"]
            for k, v in ta.items()
        ],
        col_widths=[2.3, 0.7, 0.7, 0.7, 0.7, 0.75, 0.65],
    )
    _add_docx_table(
        doc,
        ["Track B Modality Ablation", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "FPR"],
        [
            [k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"]
            for k, v in tb.items()
        ],
        col_widths=[2.3, 0.7, 0.7, 0.7, 0.7, 0.75, 0.65],
    )

    _add_body(
        doc,
        "On 152 strictly unseen live OpenPhish URLs evaluated in URL-only mode, PhishLens-URL achieved 88.16% recall "
        "versus 23.03% for static heuristic rules. During real-world live multi-engine testing across 27 diverse websites "
        "(including Amazon India, Flipkart, Reddit, Spotify, Onlinesbi.sbi, ICICI Bank, HDFC Bank, Zerodha, Paytm, IRCTC, "
        "BMSCE, GitHub, Google Accounts, and Netflix India) and 20 active OpenPhish URLs, the complete multi-engine "
        "pipeline achieved 27/27 (0% false positive rate) on legitimate sites and 20/20 (100%) phishing detection (3/8 to 6/8 "
        "engines flagging each phishing site).",
    )

    _add_img_docx(doc, REPORTS_DIR / "track_a_url_comparison.png", 5.4, "Fig. 8.1: Track A Multi-Source URL Classifier Comparison (30,834 unseen test URLs).")
    _add_img_docx(doc, REPORTS_DIR / "track_b_ablation.png", 5.4, "Fig. 8.2: Track B Leak-Free Modality Ablation (46,721 unseen domains).")
    _add_img_docx(doc, REPORTS_DIR / "roc_curve.png", 5.0, "Fig. 8.3: ROC Curve Comparison across Track A URL Classifiers.")
    _add_img_docx(doc, REPORTS_DIR / "feature_importance.png", 5.2, "Fig. 8.4: Top 12 Predictive Features in PhishLens Multimodal Classifier.")

    _add_heading(doc, "8.3 Application Output Screenshots", level=2)
    _add_img_docx(doc, ASSETS_DIR / "ss_github_legit.png", 6.0, "Fig. 8.5: Live Multi-Engine Verification of GitHub Login (0/8 Flagged, LEGITIMATE, Risk 1/100).")
    _add_img_docx(doc, ASSETS_DIR / "ss_phishing.png", 6.0, "Fig. 8.6: Live OpenPhish Phishing Detection (5/8 Flagged, PHISHING, Risk 96/100).")
    _add_img_docx(doc, ASSETS_DIR / "ss_benchmarks.png", 6.0, "Fig. 8.7: Built-in Research Benchmarks & Leak-Free Ablation Dashboard.")
    _add_img_docx(doc, ASSETS_DIR / "ss_how_it_works.png", 6.0, "Fig. 8.8: System Architecture & Existing-Systems Comparison Tab.")

    # ---------------- 13. CONCLUSION & FUTURE ENHANCEMENTS ----------------
    _add_heading(doc, "9. CONCLUSION & FUTURE ENHANCEMENTS", level=1)
    _add_heading(doc, "9.1 Conclusion", level=2)
    _add_body(
        doc,
        "PhishLens demonstrates that combining leak-free URL and DOM machine learning with live threat feeds, DNSBLs, "
        "Tranco Top-1M domain reputation, RDAP domain age, Wikidata live brand verification, and headless visual/OCR "
        "screenshot diffing overcomes the single-point failures of existing anti-phishing systems. Honest, domain-grouped "
        "testing exposed and eliminated real-world failure modes—such as dataset label noise, AWS WAF HTTP-202 challenges, "
        "client-only JS SPAs, and RBI .bank.in banking suffixes—producing a practical, transparent, VirusTotal-style "
        "application ready for everyday security verification.",
    )
    _add_heading(doc, "9.2 Future Enhancements", level=2)
    _add_bullet(doc, "Browser Extension (Manifest V3): ", "Integrate lightweight real-time pre-navigation warnings in Chrome/Edge/Brave backed by the PhishLens FastAPI engine.")
    _add_bullet(doc, "Multimodal Vision-Language Fine-Tuning: ", "Train a lightweight vision transformer or Siamese UI encoder directly on crawled phishing-kit screenshots for zero-URL visual clone detection.")
    _add_bullet(doc, "Email Header & SPF/DKIM/DMARC Analyzer: ", "Extend ingestion to raw .eml files to inspect sender authentication alongside embedded links and QR attachments.")

    # ---------------- 14. REFERENCES ----------------
    _add_heading(doc, "10. REFERENCES", level=1)
    for ref in IEEE_REFS:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(4)
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(10)

    out_docx = DOCS_DIR / "PhishLens_Project_Report.docx"
    doc.save(str(out_docx))
    print("Generated DOCX:", out_docx)
    return out_docx


def build_pdf() -> Path:
    """Generate clean, matching printable PDF report via ReportLab."""
    out_pdf = DOCS_DIR / "PhishLens_Project_Report.pdf"
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    s_center = ParagraphStyle("c", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Roman", fontSize=11, leading=15)
    s_title = ParagraphStyle("t", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Bold", fontSize=17, leading=22, textColor=rl_colors.HexColor("#0f172a"))
    s_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName="Times-Bold", fontSize=14, leading=18, textColor=rl_colors.HexColor("#1e3a8a"), spaceBefore=10, spaceAfter=6, keepWithNext=True)
    s_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Times-Bold", fontSize=11.5, leading=15, textColor=rl_colors.HexColor("#0f172a"), spaceBefore=8, spaceAfter=4, keepWithNext=True)
    s_body = ParagraphStyle("b", parent=styles["Normal"], alignment=TA_JUSTIFY, fontName="Times-Roman", fontSize=10.5, leading=14.5, spaceAfter=6)
    s_ref = ParagraphStyle("ref", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Roman", fontSize=9.3, leading=13, spaceAfter=4, leftIndent=18, firstLineIndent=-18)
    s_cell = ParagraphStyle("cell", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Roman", fontSize=8.3, leading=11)
    s_cell_hdr = ParagraphStyle("chdr", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Bold", fontSize=8.5, leading=11, textColor=rl_colors.white)
    s_code = ParagraphStyle("code", parent=styles["Normal"], fontName="Courier", fontSize=7.8, leading=10.5, backColor=rl_colors.HexColor("#f1f5f9"), leftIndent=10, rightIndent=10, spaceBefore=4, spaceAfter=8)
    s_cap = ParagraphStyle("cap", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Italic", fontSize=9, leading=12, spaceAfter=8)

    def make_table(headers, rows, col_widths):
        data = [[Paragraph(h, s_cell_hdr) for h in headers]]
        for r in rows:
            data.append([Paragraph(str(c), s_cell) for c in r])
        t = Table(data, colWidths=[w * inch for w in col_widths], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#1e3a8a")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def add_img(story, path: Path, width_in: float, cap: str):
        if path.exists():
            from PIL import Image as PILImage
            with PILImage.open(path) as im:
                w_px, h_px = im.size
            h_in = width_in * (h_px / max(w_px, 1))
            img = RLImage(str(path), width=width_in * inch, height=h_in * inch)
            img.hAlign = "CENTER"
            story.append(KeepTogether([img, Paragraph(cap, s_cap)]))

    story = []
    # Cover Page
    story.append(Paragraph(f"<b>{COLLEGE.upper()}</b><br/><i>{SUB_INST}</i><br/><b>{DEPT}</b><br/>(UG Program: B.E. in Artificial Intelligence and Machine Learning)", s_center))
    story.append(Spacer(1, 0.25 * inch))
    if (ASSETS_DIR / "bmsce_logo.png").exists():
        logo_img = RLImage(str(ASSETS_DIR / "bmsce_logo.png"), width=1.25 * inch, height=1.25 * inch)
        logo_img.hAlign = "CENTER"
        story.append(logo_img)
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph(f"<b>{COURSE_LINE}</b>", s_center))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(PROJECT_TITLE, s_title))
    story.append(Spacer(1, 0.3 * inch))
    story.append(make_table(["Student Name", "USN", "Department", "Semester & Section"], [[n, u, "AIML", SEM_SEC] for n, u in STUDENTS], [1.7, 1.5, 1.2, 1.8]))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("<i>Under the Guidance of</i><br/><b>[Faculty Guide Name]</b><br/>[Designation], Department of Machine Learning<br/>B.M.S. College of Engineering, Bengaluru — December 2026", s_center))
    story.append(PageBreak())

    # Certificate & Acknowledgement
    story.append(Paragraph("CERTIFICATE", s_h1))
    story.append(Paragraph(f"This is to certify that the Application Development (APP) project work entitled \"{PROJECT_TITLE}\" is a bonafide work carried out by Preetham S J (1BM26AI441-T) and Kaushal BM (1BF25AI061), students of {SEM_SEC}, {DEPT}, {COLLEGE}, Bengaluru, during 2026-27.", s_body))
    story.append(Spacer(1, 0.5 * inch))
    story.append(make_table(["Faculty Guide", "Head of Department", "Examiner"], ["[Faculty Guide Name]\nDept. of Machine Learning", "[HOD Name]\nDept. of Machine Learning", "Internal / External Examiner"] if False else [["[Faculty Guide Name]\nDept. of Machine Learning", "[HOD Name]\nDept. of Machine Learning", "Internal / External Examiner"]], [2.1, 2.1, 2.1]))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("ACKNOWLEDGEMENT", s_h1))
    story.append(Paragraph(f"We sincerely thank the Management, Principal, and Department of Machine Learning at {COLLEGE}, Bengaluru, as well as our project guide [Faculty Guide Name] for supporting this research and development.", s_body))
    story.append(PageBreak())

    # Abstract & TOC
    story.append(Paragraph("ABSTRACT", s_h1))
    story.append(Paragraph("Phishing attacks increasingly evade blocklists and single-modality detectors by abusing legitimate cloud platforms (workers.dev, vercel.app, blogspot.com) and cloning brand login UIs. PhishLens is a VirusTotal-style multimodal phishing and visual brand-spoofing detector built with FastAPI, Scikit-learn, RapidOCR, OpenCV, Headless Edge, and Next.js. Evaluated strictly on unseen domains via GroupShuffleSplit with dataset-leakage columns removed, PhishLens achieves 90.49% accuracy (0.9609 AUC) on multi-source unseen URLs, 99.69% accuracy on leak-free multimodal fusion, 0/27 false positives across diverse live websites, and 20/20 detection on live OpenPhish URLs.", s_body))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("TABLE OF CONTENTS", s_h1))
    story.append(make_table(["#", "Section"], [[str(i+1), t] for i, t in enumerate([
        "Introduction & Comparison with Existing Systems",
        "Literature Survey (10+ Papers) & Research Gaps",
        "Problem Statement & Objectives",
        "Software and Hardware Requirements",
        "System Design & Flowchart",
        "Implementation (Python Concepts Used)",
        "Source Code, Output Screenshots, Results & Discussion",
        "Conclusion & Future Enhancements",
        "References",
    ])], [0.6, 5.7]))
    story.append(PageBreak())

    # Intro & Comparison
    story.append(Paragraph("1. INTRODUCTION & EXISTING SYSTEMS COMPARISON", s_h1))
    story.append(Paragraph("Traditional anti-phishing systems fail either from zero-day blocklist latency, URL-only blindness on cloud-hosted phishing kits, HTML scraper crashes on WAF/SPA pages, or rigid pre-saved brand galleries. PhishLens integrates 8-9 independent security engines concurrently with explainable per-engine verdicts.", s_body))
    story.append(make_table(["Existing Approach", "Limitations", "PhishLens Novelty"], [[a, b, c] for a, b, c in EXISTING_VS_PHISHLENS], [1.6, 2.3, 2.4]))

    # Literature Survey
    story.append(Paragraph("2. LITERATURE SURVEY & RESEARCH GAPS", s_h1))
    story.append(make_table(["Ref", "Authors & Year", "Study / Venue", "Contribution", "Identified Gap"], [[r, ay, t, k, g] for r, ay, t, k, g in LIT_PAPERS], [0.4, 1.15, 1.45, 1.65, 1.65]))

    # Problem Statement & Objectives & Requirements
    story.append(Paragraph("3. PROBLEM STATEMENT & OBJECTIVES", s_h1))
    story.append(Paragraph("Problem Statement: Existing systems rely on reactive blocklists or leak-prone unimodal models that fail on zero-day cloud phishing, WAF/SPA pages, and novel regional brand spoofs. Our objectives framed from the survey are: (1) leak-free multi-source URL modeling (HistGBM + Char-Ngram TF-IDF); (2) scale-invariant DOM modeling with WAF/SPA fallback; (3) dynamic live Tranco + RDAP + SSL + Wikidata P856/DuckDuckGo verification without hardcoded brand lists; (4) Spatial OCR, QR, and Headless Edge visual diffing; and (5) an explainable VirusTotal-style web platform.", s_body))
    story.append(Paragraph("4. SOFTWARE AND HARDWARE REQUIREMENTS", s_h1))
    story.append(make_table(["Layer", "Tools & Specs"], [
        ["Backend & ML", "Python 3.14.10, FastAPI, Uvicorn, Scikit-learn 1.9.1, Pandas, NumPy, BeautifulSoup4, httpx, certifi, tldextract"],
        ["Vision & Browser", "RapidOCR (ONNX), OpenCV, Pillow, ImageHash, Headless Microsoft Edge"],
        ["Frontend", "Next.js 16.5.1, React 19.3, TypeScript 5, Tailwind CSS 4, Lucide Icons"],
        ["Hardware", "64-bit x86 CPU (>=4 cores), 8 GB+ RAM, SSD, Broadband Internet"],
    ], [1.4, 4.9]))

    # System Design
    story.append(Paragraph("5. SYSTEM DESIGN & FLOWCHART", s_h1))
    add_img(story, ASSETS_DIR / "system_architecture.png", 6.3, "Fig. 5.1: PhishLens Concurrent Multi-Engine Architecture & Adaptive Fusion.")

    # Python concepts
    story.append(Paragraph("6. IMPLEMENTATION (PYTHON CONCEPTS USED)", s_h1))
    story.append(make_table(["Python Concept", "Usage in PhishLens"], [
        ["ThreadPoolExecutor Concurrency", "Runs live HTTP fetch, RDAP, OpenPhish, Spamhaus, SURBL, and PhishStats concurrently."],
        ["lru_cache & TTL Caching", "Caches live Wikidata/DuckDuckGo lookups and 30-min OpenPhish feeds."],
        ["ipaddress & certifi SSL", "Enforces SSRF public-IP validation and verifies modern CDN SSL chains."],
        ["Scikit-learn Pipelines", "HistGBM, TfidfVectorizer Char 3-5 N-grams, LogisticRegression, GroupShuffleSplit."],
        ["OpenCV, RapidOCR & ImageHash", "Spatial OCR address-bar extraction, QR decoding, Canny edges, pHash/dHash visual diff."],
    ], [2.0, 4.3]))

    # Results & Screenshots
    story.append(Paragraph("7. SOURCE CODE, OUTPUT SCREENSHOTS, RESULTS & DISCUSSION", s_h1))
    story.append(Paragraph(
        "with ThreadPoolExecutor(max_workers=6) as pool:\n"
        "    fut_page = pool.submit(fetch_live_page, norm_url)\n"
        "    fut_rdap = pool.submit(inspect_domain_rdap, reg_dom)\n"
        "    fut_op = pool.submit(check_live_openphish, norm_url)\n"
        "    fut_sh = pool.submit(check_spamhaus_dbl, reg_dom)",
        s_code,
    ))
    ta = METRICS["track_a_results"]
    tb = METRICS["track_b_results"]
    story.append(make_table(["Track A Model", "Acc", "Prec", "Rec", "F1", "AUC", "FPR"], [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in ta.items()], [2.1, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]))
    story.append(Spacer(1, 0.1 * inch))
    story.append(make_table(["Track B Ablation", "Acc", "Prec", "Rec", "F1", "AUC", "FPR"], [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in tb.items()], [2.1, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]))
    story.append(Spacer(1, 0.15 * inch))
    add_img(story, REPORTS_DIR / "track_a_url_comparison.png", 5.5, "Fig. 7.1: Track A Multi-Source URL Benchmark.")
    add_img(story, REPORTS_DIR / "track_b_ablation.png", 5.5, "Fig. 7.2: Track B Leak-Free Modality Ablation.")
    add_img(story, REPORTS_DIR / "roc_curve.png", 4.8, "Fig. 7.3: ROC Curve Comparison.")
    add_img(story, ASSETS_DIR / "ss_github_legit.png", 6.0, "Fig. 7.4: Live Output — GitHub Login (0/8 Flagged, LEGITIMATE, Risk 1/100).")
    add_img(story, ASSETS_DIR / "ss_phishing.png", 6.0, "Fig. 7.5: Live Output — Active OpenPhish Target (5/8 Flagged, PHISHING, Risk 96/100).")
    add_img(story, ASSETS_DIR / "ss_benchmarks.png", 6.0, "Fig. 7.6: Live Research Data Dashboard.")
    add_img(story, ASSETS_DIR / "ss_how_it_works.png", 6.0, "Fig. 7.7: System Architecture & Existing-Systems Comparison Tab.")

    # Conclusion & References
    story.append(Paragraph("8. CONCLUSION & FUTURE ENHANCEMENTS", s_h1))
    story.append(Paragraph("PhishLens achieves 90.49% unseen-domain URL accuracy, 99.69% leak-free multimodal accuracy, 0/27 false positives on diverse live sites, and 20/20 detection on live OpenPhish phishing links. Future work includes a Manifest V3 browser extension, fine-tuned UI clone vision transformers, and raw .eml email SPF/DKIM/DMARC inspection.", s_body))
    story.append(Paragraph("9. REFERENCES", s_h1))
    for r in IEEE_REFS:
        story.append(Paragraph(r, s_ref))

    doc.build(story)
    print("Generated PDF:", out_pdf)
    return out_pdf


if __name__ == "__main__":
    build_docx()
    build_pdf()
