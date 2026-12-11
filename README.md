# PhishLens × ReviewShield — Unified Phishing, Brand & Review Trust Platform

Full-stack VirusTotal-style **phishing & brand-spoof detector** unified with **multilingual fake-review, AI-authorship, collusion-graph, and storefront intelligence**:

- **PhishLens Multimodal Engine**: URL Lexical/Entropy & Char N-Gram ML, Live HTML/DOM Structural Analysis (with WAF/CAPTCHA & SPA fallback), Live Threat Intelligence (OpenPhish, Spamhaus DBL, SURBL, PhishStats, Tranco Top-1M, RDAP age, `certifi` TLS, Wikidata `P856` / DuckDuckGo brand verification), and Screenshot Spatial OCR + QR + Headless Edge Visual Diffing.
- **ReviewShield AI & Store Intelligence Engine**: Calibrated DeRev2018 TF-IDF + Logistic Regression review classifier (with Hindi & Kannada auto-translation), AI-prompted authorship scorer, SHAP token-level explainability, NetworkX bipartite Product–Reviewer collusion graph, PR campaign surge detector, PhishLens-backed storefront phishing guard, cross-store price comparison, and AI shopping copilot.
- **Unified Chrome Extension (`extension/`)**: Floating Shadow-DOM shopping copilot + popup scanner that audits reviews, detects PR surges, checks storefront safety via the unified API, and launches deep PhishLens scans.

---

## Project Structure

- `backend/` — Unified FastAPI backend, ML pipelines, SQLite store (`review_history.db`), and tests
  - `app/main.py` — Unified FastAPI app (`/api/health`, `/api/scan`, `/api/benchmarks`, `/api/reports/{filename}`, `/api/samples`, plus `/api/reviews/*` and Chrome extension root aliases)
  - `app/routers/reviews.py` — ReviewShield routes (`/api/reviews/predict`, `/explain`, `/page-intelligence`, `/product-chat`, `/save-scan`, `/collusion-graph`, `/scan-history`, `/model-diagnostics`)
  - `app/ml/fusion.py` — `PhishLensEngine` multimodal orchestrator
  - `app/ml/review_engine.py` — `ReviewShieldEngine` (NLP, SHAP, AI-authorship, NetworkX collusion graph, PhishLens-backed storefront guard, store advisor, LLM copilot)
  - `app/features/` — `url_features.py`, `dom_features.py`, `screenshot_ui.py`
  - `app/services/` — `internet_intel.py`, `live_fetcher.py`, `visual_verifier.py`, `review_database.py`
  - `models/` — Pre-trained models (`url_model.joblib`, `dom_model.joblib`, `multimodal_model.joblib`, `review_shield_model.pkl`)
  - `data/` — Runtime data (`tranco_top1m.csv`, `openphish_feed.txt`, `brand_gallery/`, `derev_gold.csv`, `review_history.db`)
  - `tests/` — `test_phishlens.py` and `test_unified_reviewshield.py`
- `frontend/` — Unified Next.js 16 + React 19 + TypeScript + Tailwind CSS dashboard (`Site Checker`, `Review Analyzer`, `Product Audit`, `Collusion Graph`, `Research Data`, `How It Works`)
- `extension/` — Chrome MV3 Extension (`manifest.json`, `popup.html/js/css`, `content.js`)
- `start_phishlens.ps1` — One-command launcher for Windows PowerShell

---

## First-Time Setup

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and `npm`
- **Microsoft Edge or Google Chrome** (optional, for headless visual diffing and loading `extension/`)

### 1. Setup Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. Setup Frontend (`frontend/`)
```powershell
cd frontend
npm install
```

*(Optional: set `GEMINI_API_KEY` or `GROQ_API_KEY` environment variables for external LLM answers in the extension shopping copilot; otherwise the built-in spec & review engine handles Q&A locally.)*

---

## Running the Unified App

```powershell
.\start_phishlens.ps1
```

Or in two terminals:
1. **Backend (`http://127.0.0.1:8000`)**:
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. **Frontend (`http://localhost:3000`)**:
   ```powershell
   cd frontend
   npm run dev
   ```

### Loading the Chrome Extension
1. Open `chrome://extensions` (or `edge://extensions`)
2. Enable **Developer mode**
3. Click **Load unpacked** and select the `extension/` folder

---

## Tests & Verification

```powershell
# Backend test suite (PhishLens + ReviewShield unified tests)
.\backend\.venv\Scripts\python.exe -m pytest -v backend\tests\

# Production Next.js frontend build
cd frontend
npm run build
```
