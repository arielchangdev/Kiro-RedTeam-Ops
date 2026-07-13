# Red Team Automation 簡化安裝腳本
param(
    [string]$Action = "install"
)

Write-Host ""
Write-Host "Red Team Automation 系統安裝程式" -ForegroundColor Magenta
Write-Host "=================================" -ForegroundColor Magenta
Write-Host ""

function Test-Docker {
    Write-Host "檢查 Docker..." -ForegroundColor Yellow
    try {
        $version = docker --version
        Write-Host "✅ Docker 可用: $version" -ForegroundColor Green
        return $true
    }
    catch {
        Write-Host "❌ Docker 不可用，請先安裝 Docker Desktop" -ForegroundColor Red
        return $false
    }
}

function Test-DockerCompose {
    Write-Host "檢查 Docker Compose..." -ForegroundColor Yellow
    try {
        $version = docker-compose --version
        Write-Host "✅ Docker Compose 可用: $version" -ForegroundColor Green
        return $true
    }
    catch {
        Write-Host "❌ Docker Compose 不可用" -ForegroundColor Red
        return $false
    }
}

function Start-Services {
    Write-Host "啟動系統服務..." -ForegroundColor Yellow
    try {
        docker-compose up -d
        Write-Host "✅ 服務啟動成功" -ForegroundColor Green
        
        Write-Host "等待服務就緒..." -ForegroundColor Yellow
        Start-Sleep -Seconds 30
        
        Write-Host ""
        Write-Host "系統存取資訊:" -ForegroundColor Cyan
        Write-Host "API 文件: http://localhost:8000/docs" -ForegroundColor White
        Write-Host "Grafana: http://localhost:3000 (admin/admin123)" -ForegroundColor White
        Write-Host "MongoDB: http://localhost:8081 (admin/admin123)" -ForegroundColor White
        Write-Host ""
    }
    catch {
        Write-Host "❌ 服務啟動失敗: $($_.Exception.Message)" -ForegroundColor Red
    }
}

function Stop-Services {
    Write-Host "停止系統服務..." -ForegroundColor Yellow
    try {
        docker-compose down
        Write-Host "✅ 服務已停止" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ 停止服務失敗: $($_.Exception.Message)" -ForegroundColor Red
    }
}

function Show-Status {
    Write-Host "系統狀態:" -ForegroundColor Cyan
    docker-compose ps
}

# 主程式邏輯
switch ($Action.ToLower()) {
    "install" {
        Write-Host "開始安裝 Red Team Automation 系統..." -ForegroundColor Cyan
        
        if (-not (Test-Docker)) { exit 1 }
        if (-not (Test-DockerCompose)) { exit 1 }
        
        # 複製環境配置
        if (Test-Path ".env.example") {
            Copy-Item ".env.example" ".env" -Force
            Write-Host "✅ 環境配置已設定" -ForegroundColor Green
        }
        
        Start-Services
        Write-Host "🎉 安裝完成！" -ForegroundColor Green
    }
    
    "start" {
        Start-Services
    }
    
    "stop" {
        Stop-Services
    }
    
    "status" {
        Show-Status
    }
    
    default {
        Write-Host "可用操作: install, start, stop, status" -ForegroundColor Yellow
    }
}