# Red Team Automation 系統啟動腳本
Write-Host ""
Write-Host "Red Team Automation 系統啟動程式" -ForegroundColor Magenta
Write-Host "=================================" -ForegroundColor Magenta
Write-Host ""

# 檢查 Docker
Write-Host "檢查 Docker..." -ForegroundColor Yellow
try {
    $dockerVersion = docker --version
    Write-Host "✅ Docker 可用: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker 不可用，請先安裝 Docker Desktop" -ForegroundColor Red
    Write-Host "下載地址: https://www.docker.com/products/docker-desktop" -ForegroundColor Cyan
    pause
    exit 1
}

# 檢查 Docker Compose
Write-Host "檢查 Docker Compose..." -ForegroundColor Yellow
try {
    $composeVersion = docker-compose --version
    Write-Host "✅ Docker Compose 可用: $composeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker Compose 不可用" -ForegroundColor Red
    pause
    exit 1
}

# 初始化環境
Write-Host "初始化環境..." -ForegroundColor Yellow
if (Test-Path ".env.example") {
    Copy-Item ".env.example" ".env" -Force
    Write-Host "✅ 環境配置已設定" -ForegroundColor Green
}

# 創建必要目錄
$directories = @("logs", "data", "backups")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✅ 創建目錄: $dir" -ForegroundColor Green
    }
}

# 啟動系統
Write-Host "啟動系統服務..." -ForegroundColor Yellow
try {
    docker-compose up -d
    Write-Host "✅ 服務啟動成功" -ForegroundColor Green
    
    Write-Host "等待服務就緒..." -ForegroundColor Yellow
    Start-Sleep -Seconds 30
    
    Write-Host ""
    Write-Host "🌐 系統存取資訊:" -ForegroundColor Cyan
    Write-Host "🔗 API 文件:      http://localhost:8000/docs" -ForegroundColor White
    Write-Host "🎯 Web 介面:      http://localhost:8000" -ForegroundColor White
    Write-Host "📊 Grafana 監控:  http://localhost:3000 (admin/admin123)" -ForegroundColor White
    Write-Host "🗄️  MongoDB 管理:  http://localhost:8081 (admin/admin123)" -ForegroundColor White
    Write-Host ""
    Write-Host "🎉 系統已準備就緒！請開啟瀏覽器訪問上述網址。" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ 服務啟動失敗: $($_.Exception.Message)" -ForegroundColor Red
}

pause