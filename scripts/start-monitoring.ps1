# 紅隊自動化平台 - 監控系統啟動腳本 (PowerShell)
# Red Team Automation Platform - Monitoring System Startup Script (PowerShell)

param(
    [switch]$SkipVerification,
    [int]$WaitTimeout = 300
)

# 設定錯誤處理
$ErrorActionPreference = "Stop"

Write-Host "=== 紅隊自動化平台監控系統啟動 ===" -ForegroundColor Cyan
Write-Host "Starting Red Team Automation Platform Monitoring System" -ForegroundColor Cyan
Write-Host "Date: $(Get-Date)" -ForegroundColor Cyan
Write-Host

# 日誌函數
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# 檢查Docker是否運行
function Test-Docker {
    Write-Info "檢查Docker服務狀態..."
    try {
        $null = docker info 2>$null
        Write-Success "Docker服務正常"
        return $true
    }
    catch {
        Write-Error "Docker未運行或無法存取"
        return $false
    }
}

# 檢查Docker Compose是否可用
function Test-DockerCompose {
    Write-Info "檢查Docker Compose..."
    try {
        $null = docker-compose --version 2>$null
        Write-Success "Docker Compose可用"
        return $true
    }
    catch {
        Write-Error "Docker Compose未安裝"
        return $false
    }
}

# 檢查配置檔案
function Test-ConfigFiles {
    Write-Info "檢查配置檔案..."
    
    $configFiles = @(
        "docker/prometheus/prometheus.yml",
        "docker/grafana/provisioning/datasources/prometheus.yml",
        "docker/alertmanager/alertmanager.yml",
        "docker-compose.yml"
    )
    
    foreach ($file in $configFiles) {
        if (-not (Test-Path $file)) {
            Write-Error "配置檔案不存在: $file"
            return $false
        }
    }
    
    Write-Success "所有配置檔案存在"
    return $true
}

# 建立必要的目錄
function New-RequiredDirectories {
    Write-Info "建立必要的目錄..."
    
    $directories = @(
        "logs",
        "storage",
        "data",
        "docker/prometheus/rules",
        "docker/grafana/dashboards",
        "docker/alertmanager"
    )
    
    foreach ($dir in $directories) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
            Write-Info "建立目錄: $dir"
        }
    }
    
    Write-Success "目錄建立完成"
}

# 檢查環境變數
function Test-Environment {
    Write-Info "檢查環境變數..."
    
    # 檢查.env檔案
    if (-not (Test-Path ".env")) {
        Write-Warning ".env檔案不存在，使用預設值"
        if (Test-Path ".env.example") {
            Copy-Item ".env.example" ".env"
            Write-Info "已複製.env.example到.env"
        }
    }
    
    Write-Success "環境變數檢查完成"
}

# 啟動基礎服務
function Start-BaseServices {
    Write-Info "啟動基礎服務..."
    
    # 啟動資料庫和快取
    docker-compose up -d mongodb redis
    
    # 等待服務啟動
    Write-Info "等待基礎服務啟動..."
    Start-Sleep -Seconds 10
    
    # 檢查服務狀態
    $mongoStatus = docker-compose ps mongodb
    if ($mongoStatus -match "Up") {
        Write-Success "MongoDB啟動成功"
    }
    else {
        Write-Error "MongoDB啟動失敗"
        throw "MongoDB啟動失敗"
    }
    
    $redisStatus = docker-compose ps redis
    if ($redisStatus -match "Up") {
        Write-Success "Redis啟動成功"
    }
    else {
        Write-Error "Redis啟動失敗"
        throw "Redis啟動失敗"
    }
}

# 啟動監控服務
function Start-MonitoringServices {
    Write-Info "啟動監控服務..."
    
    # 啟動Prometheus
    docker-compose up -d prometheus
    Start-Sleep -Seconds 5
    
    # 啟動Node Exporter和cAdvisor
    docker-compose up -d node-exporter cadvisor
    Start-Sleep -Seconds 5
    
    # 啟動資料庫監控器
    docker-compose up -d mongodb-exporter redis-exporter
    Start-Sleep -Seconds 5
    
    # 啟動Alertmanager
    docker-compose up -d alertmanager
    Start-Sleep -Seconds 5
    
    # 啟動Grafana
    docker-compose up -d grafana
    Start-Sleep -Seconds 10
    
    Write-Success "監控服務啟動完成"
}

# 啟動應用程式
function Start-Application {
    Write-Info "啟動應用程式..."
    
    # 啟動API服務
    docker-compose up -d redteam-api
    Start-Sleep -Seconds 10
    
    # 啟動日誌聚合
    docker-compose up -d fluentd
    
    Write-Success "應用程式啟動完成"
}

# 驗證服務狀態
function Test-Services {
    if ($SkipVerification) {
        Write-Warning "跳過服務驗證"
        return $true
    }
    
    Write-Info "驗證服務狀態..."
    
    $services = @(
        @{Name="prometheus"; Port=9090; Path="/-/healthy"},
        @{Name="grafana"; Port=3000; Path="/api/health"},
        @{Name="alertmanager"; Port=9093; Path="/-/healthy"},
        @{Name="redteam-api"; Port=8000; Path="/api/v1/health"}
    )
    
    foreach ($service in $services) {
        Write-Info "檢查 $($service.Name)..."
        
        $maxAttempts = 30
        $attempt = 1
        $success = $false
        
        while ($attempt -le $maxAttempts -and -not $success) {
            try {
                $url = "http://localhost:$($service.Port)$($service.Path)"
                $response = Invoke-WebRequest -Uri $url -TimeoutSec 5 -UseBasicParsing
                if ($response.StatusCode -eq 200) {
                    Write-Success "$($service.Name) 服務正常"
                    $success = $true
                }
            }
            catch {
                if ($attempt -eq $maxAttempts) {
                    Write-Error "$($service.Name) 服務檢查失敗"
                    return $false
                }
                
                Write-Info "等待 $($service.Name) 啟動... (嘗試 $attempt/$maxAttempts)"
                Start-Sleep -Seconds 5
                $attempt++
            }
        }
    }
    
    Write-Success "所有服務驗證完成"
    return $true
}

# 顯示存取資訊
function Show-AccessInfo {
    Write-Host
    Write-Host "=== 服務存取資訊 ===" -ForegroundColor Cyan
    Write-Host
    Write-Host "🔍 Prometheus (指標收集):" -ForegroundColor Yellow
    Write-Host "   URL: http://localhost:9090"
    Write-Host
    Write-Host "📊 Grafana (視覺化儀表板):" -ForegroundColor Yellow
    Write-Host "   URL: http://localhost:3000"
    Write-Host "   預設帳號: admin"
    Write-Host "   預設密碼: admin123"
    Write-Host
    Write-Host "🚨 Alertmanager (告警管理):" -ForegroundColor Yellow
    Write-Host "   URL: http://localhost:9093"
    Write-Host
    Write-Host "🔧 紅隊自動化API:" -ForegroundColor Yellow
    Write-Host "   URL: http://localhost:8000"
    Write-Host "   文件: http://localhost:8000/docs"
    Write-Host "   健康檢查: http://localhost:8000/api/v1/health"
    Write-Host "   監控端點: http://localhost:8000/api/v1/monitoring/health"
    Write-Host
    Write-Host "📈 系統指標:" -ForegroundColor Yellow
    Write-Host "   Node Exporter: http://localhost:9100"
    Write-Host "   cAdvisor: http://localhost:8080"
    Write-Host "   MongoDB Exporter: http://localhost:9216"
    Write-Host "   Redis Exporter: http://localhost:9121"
    Write-Host
}

# 顯示後續步驟
function Show-NextSteps {
    Write-Host "=== 後續步驟 ===" -ForegroundColor Cyan
    Write-Host
    Write-Host "1. 存取Grafana儀表板查看監控資料"
    Write-Host "2. 檢查Prometheus目標狀態: http://localhost:9090/targets"
    Write-Host "3. 設定告警通知 (編輯 docker/alertmanager/alertmanager.yml)"
    Write-Host "4. 自定義監控儀表板"
    Write-Host "5. 檢視運維手冊: docs/operations/monitoring-guide.md"
    Write-Host
    Write-Host "如需停止監控系統，執行: docker-compose down"
    Write-Host "如需查看日誌，執行: docker-compose logs -f [service_name]"
    Write-Host
}

# 主函數
function Main {
    try {
        Write-Host "開始啟動監控系統..." -ForegroundColor Cyan
        Write-Host
        
        # 執行檢查和啟動步驟
        if (-not (Test-Docker)) { exit 1 }
        if (-not (Test-DockerCompose)) { exit 1 }
        if (-not (Test-ConfigFiles)) { exit 1 }
        
        New-RequiredDirectories
        Test-Environment
        
        Write-Host
        Write-Info "開始啟動服務..."
        Write-Host
        
        Start-BaseServices
        Start-MonitoringServices
        Start-Application
        
        Write-Host
        Write-Info "驗證服務狀態..."
        Write-Host
        
        if (Test-Services) {
            Write-Host
            Write-Success "🎉 監控系統啟動成功！" -ForegroundColor Green
            Show-AccessInfo
            Show-NextSteps
        }
        else {
            Write-Host
            Write-Error "❌ 部分服務啟動失敗，請檢查日誌"
            Write-Host
            Write-Host "檢查服務狀態: docker-compose ps"
            Write-Host "查看日誌: docker-compose logs [service_name]"
            exit 1
        }
    }
    catch {
        Write-Host
        Write-Error "啟動過程中發生錯誤: $($_.Exception.Message)"
        Write-Host
        Write-Host "檢查服務狀態: docker-compose ps"
        Write-Host "查看日誌: docker-compose logs"
        exit 1
    }
}

# 處理Ctrl+C中斷
$null = Register-EngineEvent PowerShell.Exiting -Action {
    Write-Host
    Write-Warning "啟動過程被中斷"
}

# 執行主函數
Main