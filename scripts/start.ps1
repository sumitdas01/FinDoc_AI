# FinDoc AI Local Startup Script (Windows PowerShell)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "     FinDoc AI Platform - Local Startup Manager" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$ROOT_DIR = Split-Path -Parent $PSScriptRoot
$PYTHON_VENV = Join-Path $ROOT_DIR "services\python-ai\venv\Scripts\python.exe"

if (-not (Test-Path $PYTHON_VENV)) {
    Write-Host "[!] Virtual environment not found at $PYTHON_VENV." -ForegroundColor Red
    Write-Host "    Run: python -m venv services\python-ai\venv" -ForegroundColor Yellow
    exit 1
}

Write-Host "Choose an action:"
Write-Host "  1) Run Automated Tests (pytest - 33 tests)"
Write-Host "  2) Run Full E2E Verification (all 11 modules)"
Write-Host "  3) Seed Demo Financial Documents (Invoice, PO, Contract)"
Write-Host "  4) Start Python AI Backend (FastAPI on http://127.0.0.1:8000)"
Write-Host "  5) Start React Frontend (Vite on http://localhost:5173)"
Write-Host "  6) Launch Full Stack (Backend + Frontend in separate windows)"
Write-Host "  7) Exit"

$choice = Read-Host "Enter option [1-7]"

switch ($choice) {
    "1" {
        Write-Host "`n[*] Running Automated Test Suite..." -ForegroundColor Green
        & $PYTHON_VENV -m pytest "$ROOT_DIR\services\python-ai\tests" -v -c "$ROOT_DIR\services\python-ai\pytest.ini"
    }
    "2" {
        Write-Host "`n[*] Running Complete End-to-End Verification..." -ForegroundColor Green
        & $PYTHON_VENV "$ROOT_DIR\scripts\verify_e2e.py"
    }
    "3" {
        Write-Host "`n[*] Seeding Demo Dataset..." -ForegroundColor Green
        & $PYTHON_VENV "$ROOT_DIR\scripts\seed_demo_data.py"
    }
    "4" {
        Write-Host "`n[*] Starting FastAPI Backend on http://127.0.0.1:8000 (Docs at /api/v1/docs)..." -ForegroundColor Green
        Set-Location "$ROOT_DIR\services\python-ai"
        & $PYTHON_VENV -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
    }
    "5" {
        Write-Host "`n[*] Starting React Frontend on http://localhost:5173..." -ForegroundColor Green
        Set-Location "$ROOT_DIR\frontend"
        npm run dev
    }
    "6" {
        Write-Host "`n[*] Launching Full Stack Application concurrently..." -ForegroundColor Green
        # Launch backend in a new PowerShell window
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ROOT_DIR\services\python-ai'; & '$PYTHON_VENV' -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
        # Launch frontend in a new PowerShell window
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ROOT_DIR\frontend'; npm run dev"
        Write-Host "[✓] Backend running at http://127.0.0.1:8000 (Swagger: /api/v1/docs)" -ForegroundColor Cyan
        Write-Host "[✓] Frontend running at http://localhost:5173" -ForegroundColor Cyan
    }
    Default {
        Write-Host "Exiting."
    }
}
