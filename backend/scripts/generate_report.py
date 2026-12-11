"""Generate the Unified TrustLens (PhishLens + ReviewShield) Academic Project Report in DOCX and PDF."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image as PILImage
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

PROJECT_TITLE = "TrustLens: Unified Multimodal Phishing, Brand-Spoofing & Review Integrity Platform"
PROJECT_SUBTITLE = "Integrating PhishLens Web Security & ReviewShield AI Store Intelligence"
COURSE_LINE = "Application Development (APP) Unified Project Report"
COLLEGE = "B.M.S. College of Engineering"
SUB_INST = "(An Autonomous Institute, Affiliated to VTU, Belagavi)"
DEPT = "Department of Machine Learning (AI & ML)"
SEM_SEC = "3rd Semester, Section A"

STUDENTS = [
    ("Preetham S J", "1BM26AI441-T", "AIML", SEM_SEC),
    ("Kaushal BM", "1BF25AI061", "AIML", SEM_SEC),
    ("Aashutosh Kumar Sah", "1BF25AI003", "AIML", SEM_SEC),
    ("Alok Kumar Jaiswal", "1BF25AI017", "AIML", SEM_SEC),
]

ABBREVIATIONS = [
    ("AI / XAI", "Artificial Intelligence / Explainable Artificial Intelligence"),
    ("API", "Application Programming Interface (FastAPI / REST)"),
    ("CORS / PNA", "Cross-Origin Resource Sharing / Private Network Access"),
    ("DNSBL", "Domain Name System Blocklist (Spamhaus DBL, SURBL)"),
    ("DOM", "Document Object Model"),
    ("FPR / ROC-AUC", "False Positive Rate / Receiver Operating Characteristic Area Under Curve"),
    ("HistGBM", "Histogram-based Gradient Boosting Classifier"),
    ("LR / SVM / RF", "Logistic Regression / Support Vector Machine / Random Forest"),
    ("MV3", "Chrome Extension Manifest Version 3"),
    ("OCR / QR", "Optical Character Recognition (RapidOCR) / Quick Response Code"),
    ("pHash / dHash", "Perceptual Image Hash / Difference Image Hash"),
    ("RDAP / TLS", "Registration Data Access Protocol / Transport Layer Security"),
    ("SDG", "United Nations Sustainable Development Goals (SDG 9, SDG 12, SDG 16)"),
    ("SHAP", "SHapley Additive exPlanations"),
    ("SPA / WAF", "Single-Page Application / Web Application Firewall"),
    ("SSRF", "Server-Side Request Forgery"),
    ("TF-IDF", "Term Frequency–Inverse Document Frequency"),
]

SDG_PROFILE = [
    ["Project Name", "TrustLens (Unified PhishLens × ReviewShield Platform)"],
    ["Overview", "A unified multimodal cybersecurity and e-commerce trust platform that detects zero-day phishing websites, cloned login UIs, deceptive/PR-agency product reviews, AI-prompted review spam, and fraudulent storefronts in real time."],
    ["PhishLens Core Technologies", "34-feature URL lexical + char 3–5 n-gram ML, leak-free 29-feature DOM analysis with WAF/SPA fallback, live threat feeds (OpenPhish, Spamhaus DBL, SURBL, PhishStats), Tranco Top-1M & RDAP age lookup, live Wikidata P856 / DuckDuckGo brand verification, Spatial OCR + QR decoding, and headless Edge visual diffing."],
    ["ReviewShield Core Technologies", "Calibrated TF-IDF (1–2 n-grams) + L2 Logistic Regression (DeRev2018), AI-authorship stylometric scorer, SHAP LinearExplainer token attribution, NetworkX bipartite Product–Reviewer collusion graph & TF-IDF cosine similarity (>= 0.72), PR surge detector, multilingual Hindi/Kannada/English translation, PhishLens-backed storefront guard, price advisor, and Chrome MV3 extension with floating Shadow-DOM copilot."],
    ["SDG 9 Alignment", "Industry, Innovation and Infrastructure — Strengthens resilient digital infrastructure and online marketplaces through real-time, explainable AI-driven cybersecurity and trust verification."],
    ["SDG 12 Alignment", "Responsible Consumption and Production — Protects consumers from deceptive PR campaigns, manipulated product ratings, and counterfeit/scam storefronts while guiding shoppers to verified retailers."],
    ["SDG 16 Alignment", "Peace, Justice and Strong Institutions — Combats cybercrime, credential theft, brand impersonation, and online financial/e-commerce fraud without opaque blacklists."],
    ["Real-World Impact", "Eliminates blocklist latency and hardcoded brand lists while bridging web-level phishing security with product-level review & storefront verification inside one Next.js dashboard and MV3 browser extension."],
]

LIT_PAPERS = [
    ("[1]", "Zhang, Hong & Cranor (2007)", "CANTINA (WWW '07)", "TF-IDF keyword extraction + search-engine domain lookup.", "Fails on image-heavy phishing kits and external search latency."),
    ("[2]", "Almomani et al. (2013)", "Phishing Email Survey (IEEE COMST)", "Taxonomizes lexical, header, and ML filtering across stages.", "Highlights rapid decay of static signatures against zero-day obfuscation."),
    ("[3]", "Mohammad et al. (2014)", "UCI Phishing Websites", "30 hand-crafted URL, SSL, and DOM features.", "Small legacy dataset (~11k rows) misses SaaS hosting abuse and visual spoofing."),
    ("[4]", "Le et al. (2018)", "URLNet (arXiv)", "Character- and word-level CNNs on raw URLs.", "URL-only model cannot inspect HTML forms or cloned login UIs."),
    ("[5]", "Sahingoz et al. (2019)", "URL ML Phishing (ESWA)", "Compared NLP lexical features across RF & classical ML.", "Over-flags legitimate /login and /oauth endpoints absent from training crawls."),
    ("[6]", "Le Pochat et al. (2019)", "Tranco Top-1M (NDSS '19)", "Manipulation-resistant Top-1M ranking.", "Top-1M rank alone trusts multi-tenant cloud hosts abused by attackers."),
    ("[7]", "Sameen, Han & Hwang (2020)", "PhishHaven (IEEE Access)", "Ensemble URL detector for DeepPhish AI URLs.", "Blind when phishing kits sit on clean compromised domains."),
    ("[8]", "Opara, Wei & Chen (2020)", "HTMLPhish (IJCNN '20)", "Char/word CNNs over raw HTML content.", "Breaks on HTTP 202/403 anti-bot WAFs and client-rendered JS SPAs."),
    ("[9]", "Abdelnabi et al. (2020)", "VisualPhishNet (ACM CCS '20)", "Triplet-network visual similarity on screenshots.", "Requires static curated brand screenshot galleries."),
    ("[10]", "Lin et al. (2021) / Liu et al. (2022)", "Phishpedia & PhishIntention (USENIX)", "Logo detection + Siamese matching + credential intention.", "Heavy CNN pipelines tied to fixed target brand lists."),
    ("[11]", "Prasad & Chandra (2024)", "PhiUSIIL (Computers & Security)", "235,795-URL multimodal URL + DOM corpus.", "Embeds crawl-index leakage (URLSimilarityIndex, root-only legitimate URLs)."),
    ("[12]", "Lundberg & Lee (2017)", "SHAP (NeurIPS '17)", "Shapley Additive exPlanations for model interpretability.", "Provides local feature attribution rather than causal proof of fraud."),
    ("[13]", "Liu & Poesio (2025)", "Multilingual Fake Review Augmentation", "RoBERTa + synthetic augmentation on DeRev/Yelp (95.82–96.14%).", "Cross-domain transfer and generator leakage require strict controls."),
    ("[14]", "Ignat, Xu & Mihalcea (2025)", "MAiDE-up (NAACL '25)", "20,000 hotel reviews across 10 languages (94.8% XLM-RoBERTa).", "Targets AI-authored vs human text; excludes Indian/code-mixed deceptive labels."),
    ("[15]", "Bigdeli (2025)", "Cross-Platform Fake Reviews (IJITCS)", "Evaluated SVM (82.16%), LR (81.72%), RF (81.22%) on merged data.", "Shows simpler models beat deep nets; highlights cross-domain generalization risk."),
]

EXISTING_VS_TRUSTLENS = [
    ("Static Blocklists (Safe Browsing, PhishTank)", "Reactive-only; newly registered zero-day phishing domains remain undetected for hours or days.", "Combines 4 live feeds (OpenPhish, Spamhaus DBL, SURBL, PhishStats) with ML, RDAP age, and live verification."),
    ("Unimodal URL / HTML Phishing Detectors", "Blind to SaaS-hosted phishing (workers.dev, vercel.app), or crash on WAF/CAPTCHA/JS SPAs.", "Fuses leak-free URL ML + DOM ML with graceful WAF/SPA fallback, Tranco Top-1M, and TLS/RDAP checks."),
    ("Fixed-Brand Visual Phishing Tools", "Locked to static logo galleries; miss regional banks (.bank.in) and local e-commerce sites.", "Queries Wikidata (P856) & DuckDuckGo live for any brand, plus Spatial OCR, QR, and Headless Edge visual diff."),
    ("Isolated Text-Only Review Filters", "Black-box labels ignore reviewer networks, PR surge campaigns, AI-prompted fluff, and fake storefronts.", "Pairs calibrated TF-IDF+LR & SHAP with AI-authorship, PR surge detection, NetworkX collusion graphs, and PhishLens storefront verification."),
    ("Disconnected Browser Helpers", "Either check URLs without review context or scrape reviews with naive domain heuristics and HTTPS mixed-content blocks.", "Unifies Next.js dashboard + MV3 Chrome Extension with background service-worker proxy, floating Shadow-DOM copilot, and price-aware store advisor."),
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
    "[13] S. M. Lundberg and S.-I. Lee, \"A Unified Approach to Interpreting Model Predictions,\" Advances in Neural Information Processing Systems (NeurIPS), 2017.",
    "[14] M. Liu and M. Poesio, \"Data Augmentation for Fake Reviews Detection in Multiple Languages and Multiple Domains,\" arXiv:2504.06917, 2025.",
    "[15] O. Ignat, X. Xu, and R. Mihalcea, \"MAiDE-up: Multilingual Deception Detection of AI-generated Hotel Reviews,\" Findings of NAACL, pp. 1636-1653, 2025.",
    "[16] F. Bigdeli, \"Cross-platform Fake Review Detection: A Comparative Analysis of Supervised and Deep Learning Models,\" Int. J. Inf. Technol. Comput. Sci., vol. 17, no. 3, pp. 52-60, 2025.",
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
                r.font.size = Pt(9.2)
                r.font.color.rgb = RGBColor(255, 255, 255)
                r.font.name = "Times New Roman"

    for i, row_data in enumerate(rows):
        cells = table.rows[i + 1].cells
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            cells[j].text = str(val)
            _set_cell_shading(cells[j], bg)
            for p in cells[j].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8.8)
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
    p.paragraph_format.line_spacing = 1.22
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
    rc.font.size = Pt(9.2)
    rc.font.name = "Times New Roman"


def build_docx() -> Path:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11)

    # 1. COVER PAGE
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
        p_logo.add_run().add_picture(str(logo_path), width=Inches(1.15))

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = p_course.add_run(f"\n{COURSE_LINE}\n\n")
    rc.bold = True
    rc.font.size = Pt(12.5)
    rt = p_course.add_run(PROJECT_TITLE + "\n")
    rt.bold = True
    rt.font.size = Pt(16.5)
    rt.font.color.rgb = RGBColor(15, 23, 42)
    rs = p_course.add_run(PROJECT_SUBTITLE)
    rs.italic = True
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = RGBColor(51, 65, 85)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.add_run("\nSubmitted in partial fulfillment of the requirements for the B.E. Project Work (2026–27)\n").italic = True

    _add_docx_table(
        doc,
        ["Student Name", "USN", "Department", "Semester & Section"],
        [list(s) for s in STUDENTS],
        col_widths=[1.9, 1.5, 1.2, 1.9],
    )

    p_guide = doc.add_paragraph()
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide.add_run("Under the Guidance of\n").italic = True
    rg = p_guide.add_run("[Faculty Guide Name]\n")
    rg.bold = True
    rg.font.size = Pt(12)
    p_guide.add_run("[Designation], Department of Machine Learning\nB.M.S. College of Engineering, Bengaluru — December 2026")
    doc.add_page_break()

    # 2. CERTIFICATE & ACKNOWLEDGEMENT
    _add_heading(doc, "CERTIFICATE", level=1)
    if logo_path.exists():
        p_l2 = doc.add_paragraph()
        p_l2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_l2.add_run().add_picture(str(logo_path), width=Inches(0.9))
    _add_body(
        doc,
        f"This is to certify that the unified project work entitled \"{PROJECT_TITLE} ({PROJECT_SUBTITLE})\" "
        f"is a bonafide work carried out by Preetham S J (1BM26AI441-T), Kaushal BM (1BF25AI061), "
        f"Aashutosh Kumar Sah (1BF25AI003), and Alok Kumar Jaiswal (1BF25AI017), students of {DEPT}, "
        f"{COLLEGE}, Bengaluru, in partial fulfillment of the academic requirements for the B.E. program during 2026–27.",
    )
    doc.add_paragraph("\n")
    _add_docx_table(
        doc,
        ["Signature of Faculty Guide", "Signature of Head of Department", "Signature of Examiner"],
        [["\n\n[Faculty Guide Name]\nDept. of Machine Learning", "\n\n[HOD Name]\nDept. of Machine Learning", "\n\nExternal / Internal Examiner"]],
        col_widths=[2.1, 2.2, 2.2],
    )

    _add_heading(doc, "ACKNOWLEDGEMENT", level=1)
    _add_body(
        doc,
        f"We express our sincere gratitude to the Management, Principal, and Head of the {DEPT} at {COLLEGE}, Bengaluru, "
        f"for providing the academic environment and computational resources for this unified project.",
    )
    _add_body(
        doc,
        "We thank our project guide, [Faculty Guide Name], for continuous guidance and emphasis on leak-free evaluation "
        "and honest experimental reporting throughout the integration of PhishLens and ReviewShield into TrustLens. "
        "We also acknowledge the open-source communities behind UCI PhiUSIIL, DeRev2018, MAiDE-up, OpenPhish, Tranco, "
        "Spamhaus, SURBL, Wikidata, Scikit-learn, SHAP, NetworkX, FastAPI, and Next.js.",
    )
    doc.add_page_break()

    # 3. ABSTRACT & UNIFIED PROJECT PROFILE
    _add_heading(doc, "ABSTRACT", level=1)
    _add_body(
        doc,
        "Modern digital trust threats span two coupled attack surfaces: deceptive infrastructure (zero-day phishing websites, "
        "abused SaaS cloud hosts, QR-embedded 'quishing', and pixel-cloned login portals) and deceptive marketplace content "
        "(paid PR-agency review surges, AI-prompted fake reviews, coordinated multi-product reviewer rings, and lookalike "
        "e-commerce scam storefronts). Traditional tools address these in isolation—relying on reactive blocklists, single-modality "
        "heuristics, or unverified text filters.",
    )
    _add_body(
        doc,
        "This report presents TrustLens, a unified full-stack AI trust platform integrating PhishLens (Multimodal Phishing & "
        "Visual Brand-Spoofing Detection) and ReviewShield (Explainable Review Integrity, AI-Authorship, Collusion Graph & "
        "Storefront Intelligence) behind a single FastAPI backend, Next.js 16 TypeScript web workspace, SQLite scan ledger, "
        "and Chrome Manifest V3 browser extension with a background service-worker proxy and floating Shadow-DOM shopping copilot.",
    )
    _add_body(
        doc,
        "On the phishing pillar, domain-grouped GroupShuffleSplit evaluation (eliminating PhiUSIIL dataset shortcuts) yields "
        "90.49% accuracy (0.9609 ROC-AUC) on 30,834 unseen multi-source URLs, 99.69% accuracy on leak-free multimodal fusion "
        "(46,721 unseen domains), 0/27 false positives on live sites, and 20/20 detection on live OpenPhish URLs. On the review "
        "integrity pillar, a calibrated TF-IDF (1–2 n-grams) + Logistic Regression pipeline trained on DeRev2018 (1,552 reviews) "
        "achieves 95.18% accuracy (98.61% precision, 94.98% F1, 98.82% ROC-AUC) on stratified splits—while honestly documenting "
        "writer-grouped cross-validation drop to 73.26%—augmented with SHAP token attributions, AI-authorship scoring, NetworkX "
        "bipartite collusion graphs, cosine template clustering (>= 0.72), multilingual Hindi/Kannada translation, and PhishLens-powered "
        "storefront phishing audits.",
    )

    _add_heading(doc, "Unified Project Profile & SDG Alignment", level=2)
    _add_docx_table(doc, ["Dimension", "TrustLens Unified Specification"], SDG_PROFILE, col_widths=[1.8, 4.7])
    doc.add_page_break()

    # 4. TABLE OF CONTENTS & LIST OF ABBREVIATIONS
    _add_heading(doc, "TABLE OF CONTENTS", level=1)
    toc_rows = [
        ["1", "Introduction, SDG Alignment & Comparison with Existing Systems"],
        ["2", "Unified Literature Survey (15 Studies) & Research Gaps"],
        ["3", "Problem Statement, Objectives & Unified Scope"],
        ["4", "Software, Hardware & System Requirements"],
        ["5", "Unified System Architecture, Database Schema & Mathematical Models"],
        ["6", "Implementation (Backend, ML, CV, Graph, Next.js & MV3 Extension)"],
        ["7", "Benchmark Results, Ablations, Grouped Evaluation & Output Artifacts"],
        ["8", "Software Testing & Unified Verification Matrix"],
        ["9", "Conclusion, Responsible AI Limitations & Future Enhancements"],
        ["10", "References"],
    ]
    _add_docx_table(doc, ["Chapter", "Title"], toc_rows, col_widths=[0.9, 5.6])

    _add_heading(doc, "LIST OF ABBREVIATIONS", level=1)
    _add_docx_table(doc, ["Abbreviation", "Full Form"], [[a, b] for a, b in ABBREVIATIONS], col_widths=[1.6, 4.9])
    doc.add_page_break()

    # CHAPTER 1
    _add_heading(doc, "1. INTRODUCTION & EXISTING SYSTEMS COMPARISON", level=1)
    _add_body(
        doc,
        "Online users routinely confront two interconnected risks when clicking links or shopping online: (1) credential "
        "phishing sites hosted on free HTTPS SaaS platforms (workers.dev, vercel.app, firebaseapp.com), embedded in QR codes, "
        "or spoofing regional banking/commerce portals; and (2) deceptive e-commerce listings inflated by bulk PR-agency reviews, "
        "LLM-generated praise templates, coordinated multi-product reviewer networks, and lookalike discount storefronts.",
    )
    _add_body(
        doc,
        "TrustLens bridges both domains in a single architecture. When a user inspects a suspicious URL or screenshot in the "
        "Next.js dashboard or browses an Amazon, Flipkart, Myntra, Trustpilot, or Google Maps page via the Chrome extension, "
        "PhishLens verifies the domain's lexical entropy, live DOM structure, threat feeds, RDAP age, TLS chain, and Wikidata brand "
        "identity, while ReviewShield audits the reviews, computes SHAP explanations, detects AI-prompted text and PR surges, maps "
        "cross-product reviewer collusion in NetworkX, and recommends verified alternative storefronts.",
    )
    _add_heading(doc, "1.1 Comparison with Existing Systems & Unified Novelty", level=2)
    _add_docx_table(
        doc,
        ["Existing System / Category", "Key Limitations", "How TrustLens Addresses It (Novelty)"],
        [[a, b, c] for a, b, c in EXISTING_VS_TRUSTLENS],
        col_widths=[1.7, 2.3, 2.5],
    )

    # CHAPTER 2
    _add_heading(doc, "2. UNIFIED LITERATURE SURVEY & RESEARCH GAPS", level=1)
    _add_body(
        doc,
        "Fifteen foundational publications spanning 2007–2025 across anti-phishing detection, explainable AI, and deceptive "
        "review analysis were synthesized to guide TrustLens's leak-free methodology and multi-signal design.",
    )
    _add_docx_table(
        doc,
        ["Ref", "Authors & Year", "Study / Venue", "Key Contribution", "Identified Gap / Limitation"],
        [[r, ay, t, k, g] for r, ay, t, k, g in LIT_PAPERS],
        col_widths=[0.45, 1.25, 1.45, 1.65, 1.7],
    )
    _add_heading(doc, "2.1 Synthesized Research Gaps", level=2)
    _add_bullet(doc, "Gap 1 — Dataset Shortcuts & Leakage: ", "PhiUSIIL [11] leaks crawl-index artifacts (URLSimilarityIndex) and root-only www.* URLs, while random review splits leak author/writer style across train and test folds [15].")
    _add_bullet(doc, "Gap 2 — WAF/SPA & Marketplace Fragility: ", "HTML scrapers [8] fail on HTTP 202/403 anti-bot challenges and JS SPAs; review extractors break when marketplaces alter DOM selectors.")
    _add_bullet(doc, "Gap 3 — Static Brand & Language Lock-In: ", "Visual phishing tools [9][10] depend on pre-curated logo galleries, and English-only review classifiers fail on regional Indian languages (Hindi, Kannada).")
    _add_bullet(doc, "Gap 4 — Disconnected Trust Silos: ", "No unified prototype combines multi-engine phishing verification with explainable review NLP, AI-authorship scoring, and cross-product collusion graphs.")

    # CHAPTER 3
    _add_heading(doc, "3. PROBLEM STATEMENT, OBJECTIVES & SCOPE", level=1)
    _add_body(
        doc,
        "Problem Statement: Existing cybersecurity and consumer-trust tools operate in silos—either checking URLs/HTML with "
        "leak-prone single-modality classifiers or flagging review text without explainability, collusion topology, or storefront "
        "phishing awareness. Users need a unified, transparent platform that verifies both website authenticity and review "
        "integrity in real time while reporting model boundaries and generalization limits honestly.",
    )
    _add_heading(doc, "3.1 Core Objectives", level=2)
    _add_bullet(doc, "Objective 1 (Leak-Free Phishing Detection): ", "Train domain-grouped URL (34 lexical + char 3–5 n-gram) and scale-invariant DOM (29 structural features) models with automatic WAF/CAPTCHA/SPA fallback.")
    _add_bullet(doc, "Objective 2 (Live Threat Intel & Zero-Gallery Brand Guard): ", "Fuse OpenPhish, Spamhaus DBL, SURBL, PhishStats, Tranco Top-1M, RDAP, TLS, Wikidata P856 / DuckDuckGo, Spatial OCR, QR decoding, and Headless Edge visual diffing.")
    _add_bullet(doc, "Objective 3 (Explainable Review & Collusion Intelligence): ", "Deploy calibrated TF-IDF + Logistic Regression with SHAP LinearExplainer, AI-authorship stylometry, PR surge detection, multilingual Hindi/Kannada translation, and NetworkX bipartite collusion graphs (>= 0.72 cosine similarity).")
    _add_bullet(doc, "Objective 4 (Unified Full-Stack Delivery): ", "Unify both engines inside one FastAPI server, one 6-tab Next.js 16 dashboard, SQLite scan persistence, and one Chrome MV3 extension with a background service-worker proxy and floating Shadow-DOM copilot.")

    # CHAPTER 4
    _add_heading(doc, "4. SOFTWARE, HARDWARE & SYSTEM REQUIREMENTS", level=1)
    _add_docx_table(
        doc,
        ["Layer", "Component / Specification", "Role in TrustLens"],
        [
            ["Backend & API", "Python 3.12+, FastAPI 0.167, Uvicorn 0.56, Pydantic 2", "Unified async REST API (/api/scan, /api/reviews/*, extension aliases)"],
            ["Phishing ML & CV", "Scikit-learn 1.10, RapidOCR (ONNX), OpenCV, ImageHash, BeautifulSoup4, httpx, certifi, tldextract", "URL/DOM feature extraction, HistGBM + TF-IDF, OCR, QR, pHash/dHash, SSRF-safe TLS/RDAP"],
            ["Review NLP & Graph", "Scikit-learn TF-IDF + LR, SHAP, NetworkX, deep-translator, langdetect, python-whois, SQLite3", "Review classification, SHAP attribution, collusion graphs, translation, SQLite persistence"],
            ["Unified Frontend", "Next.js 16.5.1, React 19.3, TypeScript 5, Tailwind CSS 4, Lucide Icons", "6-tab web workspace (Site Checker, Review Analyzer, Product Audit, Collusion Graph, Research, Architecture)"],
            ["Browser Extension", "Chrome Manifest V3 (background.js, content.js Shadow-DOM, popup.js)", "On-page review/spec/price extraction, floating AI copilot, and deep PhishLens launch"],
            ["Hardware", "64-bit x86 CPU (>= 4 cores), 8 GB+ RAM, SSD, Broadband Internet", "Concurrent live threat/DNSBL lookups (<3s) and local ML/SHAP inference"],
        ],
        col_widths=[1.3, 2.7, 2.5],
    )

    # CHAPTER 5
    _add_heading(doc, "5. UNIFIED SYSTEM DESIGN & ARCHITECTURE", level=1)
    _add_body(
        doc,
        "TrustLens unifies two concurrent analysis pipelines behind a single FastAPI gateway (Fig. 5.1). Both the Next.js "
        "dashboard and the Chrome MV3 extension (whose background.js service worker proxies HTTPS content-script requests to "
        "bypass browser mixed-content and Private Network Access blocks) share the same backend engines and SQLite store.",
    )
    _add_img_docx(
        doc,
        ASSETS_DIR / "system_architecture.png",
        6.4,
        "Fig. 5.1: TrustLens Unified System Architecture integrating PhishLens and ReviewShield.",
    )
    _add_heading(doc, "5.1 Database Design & Unified API Endpoints", level=2)
    _add_body(
        doc,
        "Persistent scan telemetry is stored in backend/data/review_history.db across two normalized tables: scans (id, "
        "product_name, product_url, total_reviews, genuine, deceptive, recommendation, scanned_at) and review_results (id, "
        "scan_id, review_text, reviewer_name, reviewer_id, review_date, prediction, confidence), migrated idempotently via "
        "PRAGMA table_info inspection. Key unified endpoints include POST /api/scan, GET /api/benchmarks, POST /api/reviews/predict, "
        "POST /api/reviews/explain, POST /api/reviews/page-intelligence (backed by PhishLensEngine), POST /api/reviews/save-scan, "
        "GET /api/reviews/collusion-graph, GET /api/reviews/scan-history, and POST /api/reviews/product-chat.",
    )
    _add_heading(doc, "5.2 Key Mathematical Formulations", level=2)
    _add_bullet(doc, "URL Shannon Entropy: ", "H(U) = -sum_i p(c_i) log2 p(c_i) over the scheme-free URL string.")
    _add_bullet(doc, "Dual-Branch URL Score: ", "P_url(U) = 0.45 * P_HistGBM(x_lex) + 0.55 * P_CharNgram(u_str).")
    _add_bullet(doc, "Multimodal Meta-Fusion: ", "P_multi(U, D) = sigma(w_0 + w_1 * P_url + w_2 * P_dom) on domain-grouped splits.")
    _add_bullet(doc, "Visual Similarity: ", "S_vis = 0.45*(1 - d_pHash/64) + 0.30*(1 - d_dHash/64) + 0.25*cos(h_RGB_up, h_RGB_live).")
    _add_bullet(doc, "Review Template Cosine Similarity: ", "sim(A, B) = (A · B) / (||A|| * ||B||) over 10,000-dim TF-IDF vectors (flagged at >= 0.72).")
    _add_bullet(doc, "Adjusted True Rating: ", "R_adj = max(1.0, R_disp * (0.55 + 0.45 * (N_genuine / N_total))).")

    # CHAPTER 6
    _add_heading(doc, "6. IMPLEMENTATION SUMMARY", level=1)
    impl_rows = [
        ["backend/app/ml/fusion.py", "PhishLensEngine: ThreadPoolExecutor parallel threat intel, URL/DOM ML, redirect re-scoring, adaptive fusion."],
        ["backend/app/ml/review_engine.py", "ReviewShieldEngine: Calibrated TF-IDF+LR, SHAP LinearExplainer, AI-authorship, NetworkX collusion graph, PhishLens storefront guard."],
        ["backend/app/routers/reviews.py", "Exposes canonical /api/reviews/* routes plus Chrome extension compatibility aliases."],
        ["backend/app/services/*", "internet_intel.py (Tranco/OpenPhish/DNSBLs/Wikidata), live_fetcher.py (SSRF/TLS/RDAP), visual_verifier.py, review_database.py."],
        ["frontend/src/components/*", "ScannerPanel, ReviewAnalyzerPanel (SHAP), ProductAuditPanel (PhishLens + Store Advisor), CollusionGraphPanel (SVG topology), BenchmarkDashboard."],
        ["extension/*", "MV3 manifest.json, background.js proxy, content.js floating Shadow-DOM copilot + multi-site extractors, popup.html/js."],
    ]
    _add_docx_table(doc, ["Module / Directory", "Responsibilities in TrustLens"], impl_rows, col_widths=[2.3, 4.2])

    # CHAPTER 7
    _add_heading(doc, "7. BENCHMARK RESULTS, ABLATIONS & OUTPUTS", level=1)
    ta = METRICS["track_a_results"]
    tb = METRICS["track_b_results"]

    _add_heading(doc, "7.1 PhishLens Evaluation (Leak-Free Domain-Grouped Splits)", level=2)
    _add_body(
        doc,
        "Track A evaluates 172,512 deduplicated URLs (30,834 unseen test domains via GroupShuffleSplit). Track B evaluates "
        "46,721 unseen PhiUSIIL domains after removing dataset-construction shortcuts. On 152 unseen live OpenPhish URLs, "
        "PhishLens-URL achieved 88.16% recall (vs 23.03% heuristics). Live end-to-end verification across 27 real websites "
        "and 20 active OpenPhish URLs achieved 0/27 false positives and 20/20 (100%) phishing detection.",
    )
    _add_docx_table(
        doc,
        ["Track A Model (Unseen Domains)", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "FPR"],
        [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in ta.items()],
        col_widths=[2.3, 0.7, 0.7, 0.7, 0.7, 0.75, 0.65],
    )
    _add_docx_table(
        doc,
        ["Track B Modality Ablation", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "FPR"],
        [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in tb.items()],
        col_widths=[2.3, 0.7, 0.7, 0.7, 0.7, 0.75, 0.65],
    )

    _add_heading(doc, "7.2 ReviewShield Evaluation (DeRev2018 & Generalization Analysis)", level=2)
    _add_body(
        doc,
        "Supervised review classification was evaluated on 1,552 balanced English reviews from DeRev2018 (776 deceptive, 776 genuine; "
        "80/20 stratified split, N = 311 test samples). TF-IDF (1–2 n-grams, 10,000 features) + Logistic Regression achieved 95.18% "
        "accuracy (98.61% precision, 91.61% recall, 94.98% F1, 98.82% ROC-AUC; CM: 154 true deceptive, 2 false genuine, 13 false "
        "deceptive, 142 true genuine). Crucially, grouped cross-validation revealed that while author-grouped folds stayed at 95.36% "
        "accuracy, writer-grouped folds dropped to 73.26% accuracy (40.64% F1)—demonstrating why ReviewShield signals must act as "
        "explainable screening aids alongside collusion graphs and PhishLens storefront checks rather than sole proof of fraud.",
    )
    _add_docx_table(
        doc,
        ["ReviewShield Experiment / Split", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "Key Finding"],
        [
            ["TF-IDF + Logistic Regression (Selected)", "95.18%", "98.61%", "91.61%", "94.98%", "98.82%", "Best overall F1 & accuracy"],
            ["TF-IDF + Linear SVM", "94.53%", "96.00%", "92.90%", "94.43%", "98.92%", "Slightly higher AUC, lower F1"],
            ["TF-IDF + Random Forest", "92.60%", "97.14%", "87.74%", "92.20%", "97.45%", "Lower recall on sparse TF-IDF"],
            ["Rating-Only LR Baseline", "66.88%", "60.08%", "100.00%", "75.06%", "—", "5-star shortcut skew exposed"],
            ["Text + Rating / Text + Similarity", "94.21% / 94.53%", "92.02% / 98.59%", "96.77% / 90.32%", "94.34% / 94.28%", "99.25% / 97.80%", "Extra features did not beat text-only"],
            ["StratifiedGroupKFold (Author / Writer)", "95.36% / 73.26%", "98.49% / 60.43%", "92.15% / 38.13%", "95.16% / 40.64%", "99.19% / 78.69%", "Writer-group drop requires human oversight"],
        ],
        col_widths=[1.85, 0.75, 0.75, 0.75, 0.75, 0.75, 1.0],
    )

    _add_img_docx(doc, REPORTS_DIR / "track_a_url_comparison.png", 5.2, "Fig. 7.1: PhishLens Track A Unseen-Domain URL Classifier Comparison.")
    _add_img_docx(doc, REPORTS_DIR / "track_b_ablation.png", 5.2, "Fig. 7.2: PhishLens Track B Leak-Free Modality Ablation.")
    _add_img_docx(doc, REPORTS_DIR / "reviewshield_benchmarks.png", 5.8, "Fig. 7.3: ReviewShield DeRev2018 Model Comparison, Writer-Group Split & Confusion Matrix.")
    _add_img_docx(doc, ASSETS_DIR / "ss_github_legit.png", 5.8, "Fig. 7.4: Live PhishLens Verification of GitHub Login (0/8 Flagged, LEGITIMATE).")
    _add_img_docx(doc, ASSETS_DIR / "ss_phishing.png", 5.8, "Fig. 7.5: Live OpenPhish Phishing Detection (5/8 Flagged, PHISHING, Risk 96/100).")

    # CHAPTER 8
    _add_heading(doc, "8. SOFTWARE TESTING & UNIFIED VERIFICATION", level=1)
    _add_body(
        doc,
        "Automated verification was executed across both the FastAPI backend and the Next.js frontend + MV3 extension after "
        "integration: pytest (backend/tests/test_phishlens.py and test_unified_reviewshield.py) passed 7/7 end-to-end tests "
        "(URL/DOM features, live Tranco + Wikidata P856 brand resolution, OCR/SSRF guards, /api/scan, /api/reviews/predict, "
        "/api/reviews/explain, PhishLens-backed storefront intelligence, and SQLite scan-history/collusion-graph endpoints); "
        "ESLint passed with 0 errors; Next.js 16.5.1 production build succeeded; and Node syntax checks passed on background.js, "
        "content.js, and popup.js.",
    )

    # CHAPTER 9 & 10
    _add_heading(doc, "9. CONCLUSION, LIMITATIONS & FUTURE ENHANCEMENTS", level=1)
    _add_body(
        doc,
        "TrustLens demonstrates how web-level cybersecurity (PhishLens) and marketplace review integrity (ReviewShield) reinforce "
        "one another inside a single, explainable full-stack architecture. By enforcing domain-grouped phishing evaluation, "
        "transparently reporting writer-grouped NLP drops, eliminating HTTPS mixed-content blocks via an MV3 background proxy, and "
        "grounding storefront checks in live Tranco/OpenPhish/Wikidata signals, TrustLens provides practical end-to-end protection "
        "for everyday browsing and online shopping.",
    )
    _add_bullet(doc, "Responsible Use & Limitations: ", "Review predictions and SHAP attributions are screening aids—not proof of reviewer intent; supervised DeRev2018 training covers English book reviews, while live marketplace extraction depends on page DOM selectors.")
    _add_bullet(doc, "Future Enhancements: ", "Collect multi-category labelled Indian-language & code-mixed review benchmarks; fine-tune vision-language UI clone detectors; and add .eml email header SPF/DKIM/DMARC inspection.")

    _add_heading(doc, "10. REFERENCES", level=1)
    for ref in IEEE_REFS:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(4)
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(9.5)

    out_docx = DOCS_DIR / "TrustLens_Unified_Project_Report.docx"
    doc.save(str(out_docx))
    print("Generated DOCX:", out_docx)
    return out_docx


def build_pdf() -> Path:
    out_pdf = DOCS_DIR / "TrustLens_Unified_Project_Report.pdf"
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
    )
    styles = getSampleStyleSheet()
    s_center = ParagraphStyle("c", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Roman", fontSize=11, leading=15)
    s_title = ParagraphStyle("t", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Bold", fontSize=16.5, leading=21, textColor=rl_colors.HexColor("#0f172a"))
    s_sub = ParagraphStyle("sub", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Italic", fontSize=11, leading=15, textColor=rl_colors.HexColor("#334155"))
    s_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName="Times-Bold", fontSize=13.5, leading=17, textColor=rl_colors.HexColor("#1e3a8a"), spaceBefore=10, spaceAfter=6, keepWithNext=True)
    s_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Times-Bold", fontSize=11.2, leading=15, textColor=rl_colors.HexColor("#0f172a"), spaceBefore=8, spaceAfter=4, keepWithNext=True)
    s_body = ParagraphStyle("b", parent=styles["Normal"], alignment=TA_JUSTIFY, fontName="Times-Roman", fontSize=10.2, leading=14.2, spaceAfter=6)
    s_ref = ParagraphStyle("ref", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Roman", fontSize=9.0, leading=12.5, spaceAfter=4, leftIndent=18, firstLineIndent=-18)
    s_cell = ParagraphStyle("cell", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Roman", fontSize=8.1, leading=10.8)
    s_cell_hdr = ParagraphStyle("chdr", parent=styles["Normal"], alignment=TA_LEFT, fontName="Times-Bold", fontSize=8.3, leading=11, textColor=rl_colors.white)
    s_cap = ParagraphStyle("cap", parent=styles["Normal"], alignment=TA_CENTER, fontName="Times-Italic", fontSize=8.8, leading=11.5, spaceAfter=8)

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
            with PILImage.open(path) as im:
                w_px, h_px = im.size
            h_in = width_in * (h_px / max(w_px, 1))
            img = RLImage(str(path), width=width_in * inch, height=h_in * inch)
            img.hAlign = "CENTER"
            story.append(KeepTogether([img, Paragraph(cap, s_cap)]))

    story = []
    # Cover Page
    story.append(Paragraph(f"<b>{COLLEGE.upper()}</b><br/><i>{SUB_INST}</i><br/><b>{DEPT}</b><br/>(UG Program: B.E. in Artificial Intelligence and Machine Learning)", s_center))
    story.append(Spacer(1, 0.2 * inch))
    if (ASSETS_DIR / "bmsce_logo.png").exists():
        logo_img = RLImage(str(ASSETS_DIR / "bmsce_logo.png"), width=1.15 * inch, height=1.15 * inch)
        logo_img.hAlign = "CENTER"
        story.append(logo_img)
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(f"<b>{COURSE_LINE}</b>", s_center))
    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph(PROJECT_TITLE, s_title))
    story.append(Spacer(1, 0.08 * inch))
    story.append(Paragraph(PROJECT_SUBTITLE, s_sub))
    story.append(Spacer(1, 0.25 * inch))
    story.append(make_table(["Student Name", "USN", "Department", "Semester & Section"], [list(s) for s in STUDENTS], [1.85, 1.5, 1.15, 1.8]))
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph("<i>Under the Guidance of</i><br/><b>[Faculty Guide Name]</b><br/>[Designation], Department of Machine Learning<br/>B.M.S. College of Engineering, Bengaluru — December 2026", s_center))
    story.append(PageBreak())

    # Certificate & Acknowledgement
    story.append(Paragraph("CERTIFICATE", s_h1))
    story.append(Paragraph(f"This is to certify that the unified project work entitled \"{PROJECT_TITLE} ({PROJECT_SUBTITLE})\" is a bonafide work carried out by Preetham S J (1BM26AI441-T), Kaushal BM (1BF25AI061), Aashutosh Kumar Sah (1BF25AI003), and Alok Kumar Jaiswal (1BF25AI017), students of {DEPT}, {COLLEGE}, Bengaluru, during 2026–27.", s_body))
    story.append(Spacer(1, 0.35 * inch))
    story.append(make_table(["Faculty Guide", "Head of Department", "Examiner"], [["[Faculty Guide Name]\nDept. of Machine Learning", "[HOD Name]\nDept. of Machine Learning", "Internal / External Examiner"]], [2.1, 2.1, 2.1]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("ACKNOWLEDGEMENT", s_h1))
    story.append(Paragraph(f"We sincerely thank the Management, Principal, and Department of Machine Learning at {COLLEGE}, Bengaluru, as well as our project guide [Faculty Guide Name] for guiding this unified integration of PhishLens and ReviewShield into TrustLens.", s_body))
    story.append(PageBreak())

    # Abstract & Profile
    story.append(Paragraph("ABSTRACT", s_h1))
    story.append(Paragraph("TrustLens unifies PhishLens (multimodal phishing & visual brand-spoof detection) and ReviewShield (explainable fake-review, AI-authorship, collusion-graph, and storefront intelligence) into one FastAPI backend, Next.js 16 TypeScript workspace, SQLite scan ledger, and Chrome MV3 extension with background service-worker proxy and floating Shadow-DOM copilot. On domain-grouped PhishLens benchmarks, it achieves 90.49% unseen-domain URL accuracy (0.9609 AUC), 99.69% leak-free multimodal fusion accuracy, 0/27 false positives on live websites, and 20/20 detection on live OpenPhish links. On DeRev2018 (1,552 reviews), the calibrated TF-IDF + Logistic Regression pipeline achieves 95.18% accuracy (94.98% F1, 98.82% ROC-AUC) while transparently reporting a writer-grouped drop to 73.26%, reinforced by SHAP attribution, NetworkX bipartite collusion graphs, cosine template clustering (>= 0.72), Hindi/Kannada translation, and PhishLens-backed storefront verification.", s_body))
    story.append(Paragraph("Unified Project Profile & SDG Alignment", s_h2))
    story.append(make_table(["Dimension", "TrustLens Unified Specification"], SDG_PROFILE, [1.7, 4.6]))
    story.append(PageBreak())

    # TOC & Abbreviations
    story.append(Paragraph("TABLE OF CONTENTS & ABBREVIATIONS", s_h1))
    story.append(make_table(["#", "Chapter"], [
        ["1", "Introduction, SDG Alignment & Comparison with Existing Systems"],
        ["2", "Unified Literature Survey (15 Studies) & Research Gaps"],
        ["3", "Problem Statement, Objectives & Unified Scope"],
        ["4", "Software, Hardware & System Requirements"],
        ["5", "Unified System Architecture, Database Schema & Mathematical Models"],
        ["6", "Implementation Summary (Backend, ML/CV/Graph, Next.js & MV3 Extension)"],
        ["7", "Benchmark Results, Ablations, Grouped Evaluation & Outputs"],
        ["8", "Software Testing & Unified Verification Matrix"],
        ["9", "Conclusion, Responsible AI Limitations & Future Enhancements"],
        ["10", "IEEE References"],
    ], [0.5, 5.8]))
    story.append(Spacer(1, 0.15 * inch))
    story.append(make_table(["Abbreviation", "Full Form"], [[a, b] for a, b in ABBREVIATIONS], [1.5, 4.8]))
    story.append(PageBreak())

    # Intro & Literature
    story.append(Paragraph("1. INTRODUCTION & EXISTING SYSTEMS COMPARISON", s_h1))
    story.append(Paragraph("Online users face coupled threats from zero-day phishing portals and manipulated marketplace reviews/scam storefronts. TrustLens integrates PhishLens's 8–9 concurrent web-security engines with ReviewShield's multilingual NLP, SHAP attribution, AI-authorship scoring, NetworkX collusion graphs, and price-aware store advisor.", s_body))
    story.append(make_table(["Existing Approach", "Limitations", "TrustLens Novelty"], [[a, b, c] for a, b, c in EXISTING_VS_TRUSTLENS], [1.6, 2.3, 2.4]))

    story.append(Paragraph("2. UNIFIED LITERATURE SURVEY (15 STUDIES)", s_h1))
    story.append(make_table(["Ref", "Authors & Year", "Study / Venue", "Contribution", "Identified Gap"], [[r, ay, t, k, g] for r, ay, t, k, g in LIT_PAPERS], [0.4, 1.15, 1.4, 1.65, 1.7]))

    # Problem, Objectives, Requirements
    story.append(Paragraph("3. PROBLEM STATEMENT & OBJECTIVES", s_h1))
    story.append(Paragraph("Problem Statement: Existing cybersecurity and review-moderation tools operate in disconnected silos with leak-prone datasets and brittle extractors. TrustLens delivers a unified platform combining leak-free URL/DOM/visual phishing verification with explainable review classification, collusion graph topology, and storefront safety audits.", s_body))
    story.append(Paragraph("4. SOFTWARE & HARDWARE REQUIREMENTS", s_h1))
    story.append(make_table(["Layer", "Tools & Specs"], [
        ["Backend & API", "Python 3.12+, FastAPI 0.167, Uvicorn 0.56, SQLite3"],
        ["Phishing ML & CV", "Scikit-learn 1.10, RapidOCR, OpenCV, ImageHash, BeautifulSoup4, httpx, certifi, tldextract, Headless Edge"],
        ["Review NLP & Graph", "TF-IDF + LR, SHAP LinearExplainer, NetworkX, deep-translator, langdetect, python-whois"],
        ["Frontend & Extension", "Next.js 16.5.1, React 19.3, TypeScript 5, Tailwind CSS 4, Chrome MV3 (background.js + content.js + popup.js)"],
    ], [1.4, 4.9]))

    # Architecture
    story.append(Paragraph("5. UNIFIED SYSTEM ARCHITECTURE & FORMULATIONS", s_h1))
    add_img(story, ASSETS_DIR / "system_architecture.png", 6.4, "Fig. 5.1: TrustLens Unified Architecture (PhishLens + ReviewShield).")
    story.append(Paragraph("6. KEY MATHEMATICAL & IMPLEMENTATION MODULES", s_h1))
    story.append(Paragraph("PhishLens computes URL Shannon entropy H(U), dual-branch URL score P_url = 0.45*P_HistGBM + 0.55*P_CharNgram, two-stage meta-fusion P_multi, and perceptual similarity S_vis. ReviewShield computes calibrated TF-IDF+LR probabilities, cosine template similarity (>= 0.72), NetworkX bipartite degree/bridge centrality, and adjusted trust rating R_adj = max(1.0, R_disp * (0.55 + 0.45 * genuine_ratio)).", s_body))

    # Benchmarks & Visuals
    story.append(Paragraph("7. BENCHMARK RESULTS, ABLATIONS & OUTPUTS", s_h1))
    ta = METRICS["track_a_results"]
    tb = METRICS["track_b_results"]
    story.append(make_table(["PhishLens Track A", "Acc", "Prec", "Rec", "F1", "AUC", "FPR"], [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in ta.items()], [2.1, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]))
    story.append(Spacer(1, 0.08 * inch))
    story.append(make_table(["PhishLens Track B", "Acc", "Prec", "Rec", "F1", "AUC", "FPR"], [[k, f"{v['accuracy']*100:.2f}%", f"{v['precision']*100:.2f}%", f"{v['recall']*100:.2f}%", f"{v['f1']*100:.2f}%", f"{v['roc_auc']:.4f}", f"{v['fpr']*100:.2f}%"] for k, v in tb.items()], [2.1, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]))
    story.append(Spacer(1, 0.08 * inch))
    story.append(make_table(["ReviewShield DeRev2018", "Acc", "Prec", "Rec", "F1", "AUC"], [
        ["TF-IDF + Logistic Regression", "95.18%", "98.61%", "91.61%", "94.98%", "98.82%"],
        ["TF-IDF + Linear SVM", "94.53%", "96.00%", "92.90%", "94.43%", "98.92%"],
        ["TF-IDF + Random Forest", "92.60%", "97.14%", "87.74%", "92.20%", "97.45%"],
        ["Rating-Only LR", "66.88%", "60.08%", "100.00%", "75.06%", "—"],
        ["Writer-Grouped CV (Honest)", "73.26%", "60.43%", "38.13%", "40.64%", "78.69%"],
    ], [2.4, 0.75, 0.75, 0.75, 0.75, 0.9]))
    story.append(Spacer(1, 0.12 * inch))
    add_img(story, REPORTS_DIR / "track_a_url_comparison.png", 5.2, "Fig. 7.1: PhishLens Track A Multi-Source URL Benchmark.")
    add_img(story, REPORTS_DIR / "track_b_ablation.png", 5.2, "Fig. 7.2: PhishLens Track B Leak-Free Modality Ablation.")
    add_img(story, REPORTS_DIR / "reviewshield_benchmarks.png", 5.8, "Fig. 7.3: ReviewShield DeRev2018 Benchmarks, Writer-Group Split & Confusion Matrix.")
    add_img(story, ASSETS_DIR / "ss_github_legit.png", 5.8, "Fig. 7.4: Live PhishLens Verification — GitHub Login (0/8 Flagged, LEGITIMATE).")
    add_img(story, ASSETS_DIR / "ss_phishing.png", 5.8, "Fig. 7.5: Live OpenPhish Target Detection (5/8 Flagged, PHISHING, Risk 96/100).")

    # Testing, Conclusion & References
    story.append(Paragraph("8. TESTING, CONCLUSION & REFERENCES", s_h1))
    story.append(Paragraph("Testing & Verification: 7/7 pytest backend integration tests (PhishLens + ReviewShield), ESLint (0 errors), Next.js 16.5.1 production build, and Node syntax checks on MV3 extension scripts all passed. Conclusion: TrustLens delivers a cohesive, explainable trust platform combining 99.69% leak-free multimodal phishing detection with 95.18% DeRev2018 review classification, SHAP explanations, collusion graphs, and real-time Chrome extension protection.", s_body))
    story.append(Paragraph("9. REFERENCES", s_h1))
    for r in IEEE_REFS:
        story.append(Paragraph(r, s_ref))

    doc.build(story)
    print("Generated PDF:", out_pdf)
    return out_pdf


if __name__ == "__main__":
    build_docx()
    build_pdf()
