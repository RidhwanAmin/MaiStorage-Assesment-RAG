# Start script for local development (Windows PowerShell)
# Ensures virtual environment is activated and starts FastAPI server

Write-Host "🚀 Starting Azure RAG Backend (FastAPI)..." -ForegroundColor Green

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Host "📦 Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Install/update dependencies
Write-Host "📥 Installing dependencies..." -ForegroundColor Yellow
python -m pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

# Check if .env file exists
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  Warning: .env file not found" -ForegroundColor Red
    Write-Host "   Please copy .env.example to .env and configure your Azure resources"
    Write-Host "   Copy-Item .env.example .env"
    exit 1
}

# Start FastAPI server with hot reload
Write-Host "✅ Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "📚 API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
