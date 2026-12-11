$ErrorActionPreference = "Stop"

$RootDir = $PSScriptRoot
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$UvicornExe = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $UvicornExe)) {
    Write-Error "Backend virtual environment not found at $UvicornExe. Run: cd backend && python -m venv .venv && .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Error "Frontend node_modules not found. Run: cd frontend && npm install"
    exit 1
}

Write-Host "Starting PhishLens × ReviewShield FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath $UvicornExe `
    -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir -PassThru

Write-Host "Starting PhishLens × ReviewShield Next.js frontend on http://localhost:3000 ..." -ForegroundColor Cyan
$frontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory $FrontendDir -PassThru

Write-Host "Both servers started! Backend PID: $($backendProc.Id), Frontend PID: $($frontendProc.Id)" -ForegroundColor Green
Write-Host "Open http://localhost:3000 in your browser. Close the spawned windows or press Ctrl+C to stop."
