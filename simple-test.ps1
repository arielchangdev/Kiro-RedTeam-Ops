Write-Host "測試 Red Team Automation 系統..." -ForegroundColor Cyan

# 檢查 Docker
try {
    $dockerVersion = docker --version
    Write-Host "✅ Docker: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker 不可用" -ForegroundColor Red
}

# 檢查 Docker Compose
try {
    $composeVersion = docker-compose --version
    Write-Host "✅ Docker Compose: $composeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker Compose 不可用" -ForegroundColor Red
}

# 檢查檔案
if (Test-Path "docker-compose.yml") {
    Write-Host "✅ docker-compose.yml 存在" -ForegroundColor Green
} else {
    Write-Host "❌ docker-compose.yml 不存在" -ForegroundColor Red
}

Write-Host "測試完成！" -ForegroundColor Cyan