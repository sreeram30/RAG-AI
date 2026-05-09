# CloudHalo Chatbot - Startup Script

Write-Host "🚀 Starting CloudHalo API (Backend)..." -ForegroundColor Cyan
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-Command cd Backend; .\venv\Scripts\python.exe run.py"

Write-Host "✨ Starting CloudHalo Frontend..." -ForegroundColor Green
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-Command cd frontend; npm run dev"

Write-Host "`nReady!" -ForegroundColor Yellow
Write-Host "Backend: http://localhost:8002"
Write-Host "Frontend: http://localhost:5173"
Write-Host "`nNote: Ensure your vLLM server is running on http://localhost:8001"
