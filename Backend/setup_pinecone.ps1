# CloudHalo - Pinecone RAG Setup Script
# This script automates the installation and testing of Pinecone integration

Write-Host "🚀 CloudHalo Pinecone RAG Setup" -ForegroundColor Cyan
Write-Host "================================`n" -ForegroundColor Cyan

# Step 1: Check Python
Write-Host "Step 1: Checking Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.10+" -ForegroundColor Red
    exit 1
}

# Step 2: Navigate to Backend
Write-Host "`nStep 2: Setting up Backend environment..." -ForegroundColor Yellow
cd Backend
Write-Host "✅ In Backend directory: $(Get-Location)" -ForegroundColor Green

# Step 3: Check/Create venv
if (Test-Path "venv") {
    Write-Host "✅ Virtual environment exists" -ForegroundColor Green
    Write-Host "Activating venv..." -ForegroundColor Yellow
    & ".\venv\Scripts\Activate.ps1"
} else {
    Write-Host "⏳ Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
    Write-Host "Activating venv..." -ForegroundColor Yellow
    & ".\venv\Scripts\Activate.ps1"
}

# Step 4: Upgrade pip
Write-Host "`nStep 3: Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip | Out-Null
Write-Host "✅ pip upgraded" -ForegroundColor Green

# Step 5: Install requirements
Write-Host "`nStep 4: Installing dependencies..." -ForegroundColor Yellow
Write-Host "This may take 2-3 minutes..." -ForegroundColor Gray
pip install -r requirements.txt --quiet
Write-Host "✅ Dependencies installed" -ForegroundColor Green

# Step 6: Verify .env
Write-Host "`nStep 5: Verifying .env configuration..." -ForegroundColor Yellow
if (Test-Path ".env") {
    Write-Host "✅ .env file exists" -ForegroundColor Green
    $envContent = Get-Content ".env" | Select-String "PINECONE_API_KEY"
    if ($envContent) {
        Write-Host "✅ Pinecone API key configured" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Pinecone API key not found in .env" -ForegroundColor Yellow
    }
} else {
    Write-Host "⚠️  .env file not found" -ForegroundColor Yellow
}

# Step 7: Test RAG system
Write-Host "`nStep 6: Testing RAG system..." -ForegroundColor Yellow
Write-Host "Running rag_system_pinecone.py test..." -ForegroundColor Gray
python rag_system_pinecone.py | Out-Host

# Step 8: Summary
Write-Host "`n================================" -ForegroundColor Cyan
Write-Host "✅ Setup Complete!" -ForegroundColor Green
Write-Host "================================`n" -ForegroundColor Cyan

Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Start Backend:  python run.py" -ForegroundColor White
Write-Host "  2. Start Frontend: cd ../frontend && npm run dev" -ForegroundColor White
Write-Host "`nAccess:" -ForegroundColor Cyan
Write-Host "  Backend API: http://localhost:8002" -ForegroundColor White
Write-Host "  Frontend:    http://localhost:5173" -ForegroundColor White
Write-Host "  API Docs:    http://localhost:8002/docs" -ForegroundColor White

Write-Host "`n📚 Documentation: PINECONE_SETUP.md" -ForegroundColor Cyan
