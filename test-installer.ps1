# 測試安裝程式的簡化版本
param(
    [string]$Action = "test"
)

Write-Host "🧪 測試 Red Team Automation 安裝程式..." -ForegroundColor Cyan

# 測試 Docker 是否可用
Write-Host "檢查 Docker..." -ForegroundColor Yellow
try {
    $dockerVersion = docker --version 2>$null
    if ($dockerVersion) {
        Write-Host "✅ Docker 可用: $dockerVersion" -ForegroundColor Green
    } else {
        Write-Host "❌ Docker 不可用" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Docker 命令執行失敗" -ForegroundColor Red
}

# 測試 Docker Compose 是否可用
Write-Host "檢查 Docker Compose..." -ForegroundColor Yellow
try {
    $composeVersion = docker-compose --version 2>$null
    if ($composeVersion) {
        Write-Host "✅ Docker Compose 可用: $composeVersion" -ForegroundColor Green
    } else {
        Write-Host "❌ Docker Compose 不可用" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Docker Compose 命令執行失敗" -ForegroundColor Red
}

# 檢查系統資源
Write-Host "檢查系統資源..." -ForegroundColor Yellow
try {
    $memory = Get-CimInstance -ClassName Win32_ComputerSystem | Select-Object -ExpandProperty TotalPhysicalMemory
    $memoryGB = [math]::Round($memory / 1GB, 2)
    Write-Host "✅ 系統記憶體: ${memoryGB}GB" -ForegroundColor Green
} catch {
    Write-Host "⚠️  無法檢查系統記憶體" -ForegroundColor Yellow
}

# 檢查檔案是否存在
Write-Host "檢查必要檔案..." -ForegroundColor Yellow
$requiredFiles = @(
    "docker-compose.yml",
    ".env.example",
    "deploy/RedTeamAutomation-Installer-Fixed.ps1"
)

foreach ($file in $requiredFiles) {
    if (Test-Path $file) {
        Write-Host "✅ $file 存在" -ForegroundColor Green
    } else {
        Write-Host "❌ $file 不存在" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "🎯 測試完成！" -ForegroundColor Cyan
Write-Host "如果所有檢查都通過，可以執行:" -ForegroundColor White
Write-Host "  .\deploy\RedTeamAutomation-Installer-Fixed.ps1 -Action install" -ForegroundColor Yellow