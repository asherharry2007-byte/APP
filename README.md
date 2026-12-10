# PhishLens — Multimodal Phishing & Visual Brand-Spoofing Detection Platform

Full-stack VirusTotal-style phishing detector combining **URL Lexical/Entropy & Char N-Gram ML**, **Live HTML/DOM Structural Analysis** (with WAF/CAPTCHA & SPA fallback), **Live Threat Intelligence** (OpenPhish, Spamhaus DBL, SURBL, PhishStats, Tranco Top-1M, RDAP age, `certifi` TLS, and live Wikidata `P856` / DuckDuckGo brand verification), and **Screenshot Spatial OCR + QR + Headless Edge Visual Diffing**.

---

## Project Structure

- `backend/` — FastAPI backend, ML pipelines, live threat intelligence, and automated scripts
  - `app/main.py` — FastAPI routes (`/api/health`, `/api/scan`, `/api/benchmarks`, `/api/reports/{filename}`, `/api/samples`)
  - `app/features/url_features.py` — 34 scheme-free URL lexical, structural & Shannon entropy features + `.bank.in` / `.fin.in` support
  - `app/features/dom_features.py` — 29 scale-invariant HTML/DOM structural features aligned with PhiUSIIL (excluding minified-HTML artifacts)
  - `app/features/screenshot_ui.py` — RapidOCR spatial address-bar/body extraction, OpenCV QR decoder, urgency/credential cues & UI layout metrics
  - `app/services/live_fetcher.py` — SSRF-guarded live HTML/TLS fetcher, WAF/SPA shell detector, and RDAP registration age inspector
  - `app/services/internet_intel.py` — Tranco Top-1M lookup, live OpenPhish/Spamhaus/SURBL/PhishStats queries, and dynamic Wikidata `P856`/DuckDuckGo brand verification
  - `app/services/visual_verifier.py` — Headless Microsoft Edge/Chrome capture and `pHash`/`dHash`/RGB-histogram/OCR visual consistency verifier
  - `app/ml/fusion.py` — Concurrent `ThreadPoolExecutor` multi-engine orchestrator & adaptive verdict fusion (`PhishLensEngine`)
  - `models/` — Pre-trained `.joblib` models (`url_model.joblib`, `dom_model.joblib`, `multimodal_model.joblib`) ready to run out of the box
  - `data/` — Runtime lookup data (`tranco_top1m.csv`, `openphish_feed.txt`, `brand_gallery/`)
  - `reports/` — Leak-free Track A & Track B benchmark metrics (`evaluation_metrics.json`) and evaluation charts
  - `scripts/` — Model training/benchmarking, live system audit, and report/PPTX generators
  - `tests/test_phishlens.py` — Unit & FastAPI end-to-end tests
  - `requirements.txt` — Python dependencies
- `frontend/` — Next.js 16 + React 19 + TypeScript + Tailwind CSS dashboard (`Site Checker`, `Research Data`, `How It Works`)
- `docs/` — Project Report (`PhishLens_Project_Report.docx` / `.pdf`), Presentation (`PhishLens_Presentation.pptx`), architecture diagram, and screenshots
- `start_phishlens.ps1` — One-command launcher for Windows PowerShell

---

## First-Time Setup (After Cloning)

### Prerequisites
- **Python 3.11+** (tested on Python 3.14)
- **Node.js 20+** and `npm`
- **Microsoft Edge or Google Chrome** (optional, used by headless visual diffing)

### 1. Setup Backend (`backend/`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

*(macOS / Linux: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`)*

### 2. Setup Frontend (`frontend/`)

```powershell
cd frontend
npm install
```

*(Optional: if running backend on a custom host/port, create `frontend/.env.local` with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000`.)*

---

## Running the App

### Option A — Single Command (Windows PowerShell, from repo root)

```powershell
.\start_phishlens.ps1
```

### Option B — Two Terminals (All Platforms)

**Terminal 1 (Backend API at `http://127.0.0.1:8000`):**
```bash
cd backend
# Windows: .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
# macOS/Linux: uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend UI at `http://localhost:3000`):**
```bash
cd frontend
npm run dev
```

Open `http://localhost:3000` in your browser.

---

## Tests & Re-Training

**Run Backend Tests:**
```powershell
.\backend\.venv\Scripts\pytest.exe -v backend\tests\test_phishlens.py
```

**Build Production Frontend Check:**
```powershell
cd frontend
npm run build
```

**Retrain Benchmarks (Optional):**
Pre-trained models are already committed in `backend/models/`. Large raw CSV datasets (`PhiUSIIL_Phishing_URL_Dataset.csv` and `phishing_site_urls.csv`, >140 MB combined) are excluded via `.gitignore`; place them in `backend/data/` if re-running:
```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\train_and_benchmark.py
```
