# Red Team Automation - 快速測試腳本
# 這個腳本會打包並測試整個系統

param(
    [string]$Action = "all",
    [switch]$Clean = $false,
    [switch]$Verbose = $false
)

$ErrorActionPreference = "Stop"

Write-Host "🚀 Red Team Automation 系統測試" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Green

# 設定環境變數
if (-not (Test-Path ".env")) {
    Write-Host "📝 建立環境設定檔..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
}

# 清理舊的容器和映像檔
if ($Clean) {
    Write-Host "🧹 清理舊的 Docker 資源..." -ForegroundColor Yellow
    docker-compose down -v --remove-orphans 2>$null
    docker system prune -f 2>$null
}

switch ($Action.ToLower()) {
    "build" {
        Write-Host "🔨 建構 Docker 映像檔..." -ForegroundColor Cyan
        docker-compose build --no-cache
        if ($LASTEXITCODE -ne 0) { 
            Write-Error "建構失敗！"
            exit 1
        }
        Write-Host "✅ 建構完成！" -ForegroundColor Green
    }
    
    "test" {
        Write-Host "🧪 執行測試套件..." -ForegroundColor Cyan
        
        # 啟動測試環境
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing up -d mongodb-test redis-test
        
        # 等待服務啟動
        Write-Host "⏳ 等待測試服務啟動..." -ForegroundColor Yellow
        Start-Sleep -Seconds 10
        
        # 執行單元測試
        Write-Host "🔬 執行單元測試..." -ForegroundColor Cyan
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm unit-tests
        
        # 執行整合測試
        Write-Host "🔗 執行整合測試..." -ForegroundColor Cyan
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm integration-tests
        
        # 清理測試環境
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing down -v
        
        Write-Host "✅ 測試完成！" -ForegroundColor Green
    }
    
    "start" {
        Write-Host "🚀 啟動完整系統..." -ForegroundColor Cyan
        docker-compose up -d
        
        Write-Host "⏳ 等待服務啟動..." -ForegroundColor Yellow
        Start-Sleep -Seconds 30
        
        # 檢查服務狀態
        Write-Host "🔍 檢查服務狀態..." -ForegroundColor Cyan
        docker-compose ps
        
        Write-Host ""
        Write-Host "🌐 系統已啟動！可以透過以下網址存取：" -ForegroundColor Green
        Write-Host "   • API 文件: http://localhost:8000/docs" -ForegroundColor White
        Write-Host "   • Grafana 監控: http://localhost:3000 (admin/admin123)" -ForegroundColor White
        Write-Host "   • MongoDB 管理: http://localhost:8081 (admin/admin123)" -ForegroundColor White
        Write-Host "   • Prometheus: http://localhost:9090" -ForegroundColor White
    }
    
    "stop" {
        Write-Host "🛑 停止系統..." -ForegroundColor Yellow
        docker-compose down
        Write-Host "✅ 系統已停止！" -ForegroundColor Green
    }
    
    "logs" {
        Write-Host "📋 顯示系統日誌..." -ForegroundColor Cyan
        docker-compose logs -f --tail=100
    }
    
    "health" {
        Write-Host "🏥 檢查系統健康狀態..." -ForegroundColor Cyan
        
        $services = @(
            @{Name="API"; Url="http://localhost:8000/api/v1/health"},
            @{Name="Grafana"; Url="http://localhost:3000/api/health"},
            @{Name="Prometheus"; Url="http://localhost:9090/-/healthy"}
        )
        
        foreach ($service in $services) {
            try {
                $response = Invoke-WebRequest -Uri $service.Url -TimeoutSec 5 -UseBasicParsing
                if ($response.StatusCode -eq 200) {
                    Write-Host "✅ $($service.Name): 健康" -ForegroundColor Green
                } else {
                    Write-Host "⚠️  $($service.Name): 異常 (狀態碼: $($response.StatusCode))" -ForegroundColor Yellow
                }
            } catch {
                Write-Host "❌ $($service.Name): 無法連接" -ForegroundColor Red
            }
        }
    }
    
    "all" {
        Write-Host "🔄 執行完整測試流程..." -ForegroundColor Cyan
        
        # 建構
        & $MyInvocation.MyCommand.Path -Action "build"
        
        # 測試
        & $MyInvocation.MyCommand.Path -Action "test"
        
        # 啟動系統
        & $MyInvocation.MyCommand.Path -Action "start"
        
        # 健康檢查
        Start-Sleep -Seconds 10
        & $MyInvocation.MyCommand.Path -Action "health"
        
        Write-Host ""
        Write-Host "🎉 完整測試流程完成！" -ForegroundColor Green
        Write-Host "系統已準備就緒，可以開始使用。" -ForegroundColor White
    }
    
    default {
        Write-Host "❓ 使用方式:" -ForegroundColor Yellow
        Write-Host "  .\scripts\quick-test.ps1 [Action] [-Clean] [-Verbose]" -ForegroundColor White
        Write-Host ""
        Write-Host "可用的動作:" -ForegroundColor Yellow
        Write-Host "  build   - 建構 Docker 映像檔" -ForegroundColor White
        Write-Host "  test    - 執行測試套件" -ForegroundColor White
        Write-Host "  start   - 啟動完整系統" -ForegroundColor White
        Write-Host "  stop    - 停止系統" -ForegroundColor White
        Write-Host "  logs    - 顯示系統日誌" -ForegroundColor White
        Write-Host "  health  - 檢查系統健康狀態" -ForegroundColor White
        Write-Host "  all     - 執行完整測試流程 (預設)" -ForegroundColor White
        Write-Host ""
        Write-Host "選項:" -ForegroundColor Yellow
        Write-Host "  -Clean    - 清理舊的 Docker 資源" -ForegroundColor White
        Write-Host "  -Verbose  - 顯示詳細輸出" -ForegroundColor White
    }
}