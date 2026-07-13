# Red Team Automation 應用程式打包工具 (PowerShell 版本)
param(
    [string]$Version = "1.0.0",
    [string]$OutputDir = "dist",
    [switch]$IncludeSource = $false,
    [switch]$NoZip = $false,
    [switch]$Help = $false
)

# 顯示幫助資訊
if ($Help) {
    Write-Host @"
Red Team Automation 應用程式打包工具

用法:
    .\scripts\package-application.ps1 [參數]

參數:
    -Version <版本號>     指定版本號 (預設: 1.0.0)
    -OutputDir <目錄>     指定輸出目錄 (預設: dist)
    -IncludeSource        包含原始碼檔案
    -NoZip               不創建壓縮檔案
    -Help                顯示此幫助資訊

範例:
    .\scripts\package-application.ps1 -Version "2.0.0"
    .\scripts\package-application.ps1 -Version "1.5.0" -IncludeSource
    .\scripts\package-application.ps1 -OutputDir "release" -NoZip
"@
    exit 0
}

$ErrorActionPreference = "Stop"

# 設定變數
$PackageName = "RedTeamAutomation-v$Version"
$OutputPath = Join-Path $PWD $OutputDir
$PackagePath = Join-Path $OutputPath $PackageName
$BuildDate = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Write-Host "🎯 開始創建 Red Team Automation 部署包 v$Version" -ForegroundColor Green
Write-Host ("=" * 60) -ForegroundColor Cyan

# 函數：創建目錄結構
function New-PackageStructure {
    Write-Host "🏗️  創建打包目錄: $PackagePath" -ForegroundColor Cyan
    
    # 清理並創建輸出目錄
    if (Test-Path $OutputPath) {
        Remove-Item $OutputPath -Recurse -Force
    }
    New-Item -ItemType Directory -Path $PackagePath -Force | Out-Null
    
    # 創建子目錄
    $subdirs = @("docs", "scripts", "docker", "templates", "config", "data", "logs", "backups")
    foreach ($subdir in $subdirs) {
        New-Item -ItemType Directory -Path (Join-Path $PackagePath $subdir) -Force | Out-Null
    }
}

# 函數：複製核心檔案
function Copy-CoreFiles {
    Write-Host "📁 複製核心系統檔案..." -ForegroundColor Cyan
    
    $coreFiles = @(
        "docker-compose.yml",
        "docker-compose.prod.yml", 
        "docker-compose.dev.yml",
        "docker-compose.test.yml",
        "docker-compose.minimal.yml",
        "docker-compose.optimized.yml",
        "Dockerfile",
        "Dockerfile.prod",
        "main.py",
        "pyproject.toml",
        "requirements.txt",
        ".env.example",
        ".dockerignore",
        "README.md",
        "README-TESTING.md"
    )
    
    $copiedFiles = @()
    foreach ($file in $coreFiles) {
        if (Test-Path $file) {
            Copy-Item $file $PackagePath -Force
            $copiedFiles += $file
            Write-Host "  ✅ $file" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  $file (檔案不存在)" -ForegroundColor Yellow
        }
    }
    
    return $copiedFiles
}

# 函數：複製目錄
function Copy-Directories {
    param([bool]$IncludeSource)
    
    Write-Host "📂 複製系統目錄..." -ForegroundColor Cyan
    
    # 基本目錄
    $basicDirs = @("deploy", "scripts", "docker", "templates", "config", "data", "docs")
    
    # 原始碼目錄（可選）
    $sourceDirs = @("src", "tests", "frontend", "examples")
    
    $dirsToCopy = $basicDirs
    if ($IncludeSource) {
        $dirsToCopy += $sourceDirs
    }
    
    $copiedDirs = @()
    foreach ($dir in $dirsToCopy) {
        if (Test-Path $dir) {
            $destDir = Join-Path $PackagePath $dir
            Copy-Item $dir $destDir -Recurse -Force
            $copiedDirs += $dir
            Write-Host "  ✅ $dir/" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  $dir/ (目錄不存在)" -ForegroundColor Yellow
        }
    }
    
    return $copiedDirs
}

# 函數：創建啟動腳本
function New-StartupScripts {
    Write-Host "🚀 創建啟動腳本..." -ForegroundColor Cyan
    
    # Windows 啟動腳本
    $windowsScript = @"
@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                Red Team Automation 系統                      ║
echo ║                     快速啟動程式                             ║
echo ║                     版本 $Version                              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🚀 正在啟動 Red Team Automation 系統...
echo.

REM 檢查 PowerShell 執行原則
powershell -Command "if ((Get-ExecutionPolicy) -eq 'Restricted') { Write-Host '⚙️  設定 PowerShell 執行原則...' -ForegroundColor Yellow; Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force }"

REM 執行安裝程式
echo 📦 執行系統安裝程式...
powershell -ExecutionPolicy Bypass -File "deploy\RedTeamAutomation-Installer.ps1"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ 系統啟動成功！
    echo 🌐 請開啟瀏覽器訪問: http://localhost:8000/docs
    echo.
) else (
    echo.
    echo ❌ 系統啟動失敗，請檢查錯誤訊息
    echo.
)

pause
"@
    
    Set-Content (Join-Path $PackagePath "啟動系統.bat") $windowsScript -Encoding UTF8
    
    # Linux/macOS 啟動腳本
    $linuxScript = @"
#!/bin/bash

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                Red Team Automation 系統                      ║"
echo "║                     快速啟動程式                             ║"
echo "║                     版本 $Version                              ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

echo "🚀 正在啟動 Red Team Automation 系統..."
echo ""

# 設定執行權限
chmod +x deploy/RedTeamAutomation-Installer.sh

# 執行安裝程式
echo "📦 執行系統安裝程式..."
./deploy/RedTeamAutomation-Installer.sh

if [ `$? -eq 0 ]; then
    echo ""
    echo "✅ 系統啟動成功！"
    echo "🌐 請開啟瀏覽器訪問: http://localhost:8000/docs"
    echo ""
else
    echo ""
    echo "❌ 系統啟動失敗，請檢查錯誤訊息"
    echo ""
fi

echo "按任意鍵繼續..."
read -n 1
"@
    
    Set-Content (Join-Path $PackagePath "啟動系統.sh") $linuxScript -Encoding UTF8
    
    Write-Host "  ✅ 啟動系統.bat" -ForegroundColor Green
    Write-Host "  ✅ 啟動系統.sh" -ForegroundColor Green
}

# 函數：創建版本資訊
function New-VersionInfo {
    Write-Host "📋 創建版本資訊..." -ForegroundColor Cyan
    
    $versionInfo = @{
        version = $Version
        buildDate = $BuildDate
        packageName = $PackageName
        components = @{
            api = "FastAPI 0.104.1"
            database = "MongoDB 7.0"
            cache = "Redis 7.2"
            monitoring = "Grafana 10.1.0 + Prometheus 2.47.0"
            frontend = "React 18.2.0"
            containerization = "Docker 24.0+"
        }
        requirements = @{
            memory = "8GB RAM (建議 16GB+)"
            disk = "20GB 可用空間 (建議 50GB+)"
            network = "穩定的網際網路連線"
            os = @(
                "Windows 10/11",
                "Windows Server 2019/2022", 
                "Ubuntu 20.04+",
                "CentOS 8+",
                "RHEL 8+",
                "macOS 10.15+"
            )
        }
        features = @(
            "自動化紅隊演練",
            "漏洞掃描和評估",
            "攻擊路徑分析",
            "即時監控和告警",
            "詳細報告生成",
            "多環境部署支援",
            "一鍵安裝部署",
            "完整備份恢復"
        )
        ports = @{
            api = 8000
            frontend = 3000
            grafana = 3000
            prometheus = 9090
            mongodb = 27017
            redis = 6379
            mongodb_express = 8081
        }
    }
    
    $versionInfo | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $PackagePath "version.json") -Encoding UTF8
    Write-Host "  ✅ version.json" -ForegroundColor Green
}

# 函數：創建快速指南
function New-QuickGuide {
    Write-Host "📖 創建快速指南..." -ForegroundColor Cyan
    
    $quickGuide = @"
# Red Team Automation 系統 - 快速指南

## 🚀 快速啟動

### Windows 用戶
1. 雙擊 ``啟動系統.bat``
2. 等待安裝完成（約 5-10 分鐘）
3. 開啟瀏覽器訪問 http://localhost:8000/docs

### Linux/macOS 用戶
1. 執行 ``./啟動系統.sh``
2. 等待安裝完成（約 5-10 分鐘）
3. 開啟瀏覽器訪問 http://localhost:8000/docs

## 📋 系統需求

### 硬體需求
- **記憶體**: 8GB RAM (建議 16GB+)
- **磁碟**: 20GB 可用空間 (建議 50GB+)
- **網路**: 穩定的網際網路連線

### 軟體需求
- Docker Desktop (Windows/macOS) 或 Docker Engine (Linux)
- Docker Compose v2.0+

## 🌐 系統存取點

| 服務 | 網址 | 帳號/密碼 | 說明 |
|------|------|-----------|------|
| **🔗 API 文件** | http://localhost:8000/docs | 無需認證 | Swagger API 文件 |
| **🎯 Web 介面** | http://localhost:8000 | admin/admin123 | 主要操作介面 |
| **📊 Grafana 監控** | http://localhost:3000 | admin/admin123 | 系統監控儀表板 |
| **🗄️ MongoDB 管理** | http://localhost:8081 | admin/admin123 | 資料庫管理介面 |
| **📈 Prometheus** | http://localhost:9090 | 無需認證 | 指標收集系統 |

## 🎯 主要功能

### 1. 偵察模組
- **被動偵察**: OSINT 資訊收集
- **主動偵察**: 網路掃描和服務探測
- **社交工程**: 目標資訊分析

### 2. 漏洞掃描
- **網路掃描**: 端口和服務掃描
- **漏洞評估**: 已知漏洞檢測
- **風險評估**: 漏洞風險分析

### 3. 攻擊執行
- **攻擊選擇**: 自動化攻擊路徑選擇
- **權限提升**: 系統權限獲取
- **橫向移動**: 網路內部滲透

### 4. 報告生成
- **技術報告**: 詳細技術分析
- **執行摘要**: 高層管理報告
- **修復建議**: 安全改善建議

## 🔧 基本操作

### 啟動系統
```bash
# Windows
啟動系統.bat

# Linux/macOS
./啟動系統.sh
```

### 停止系統
```bash
docker-compose down
```

### 查看系統狀態
```bash
docker-compose ps
```

### 查看日誌
```bash
# 查看所有服務日誌
docker-compose logs -f

# 查看特定服務日誌
docker-compose logs -f redteam-api
```

## 🧪 快速測試

### 1. API 測試
1. 開啟 http://localhost:8000/docs
2. 測試 ``/api/v1/health`` 端點
3. 查看 API 文件和測試介面

### 2. 功能測試
1. 登入系統 (admin/admin123)
2. 創建測試目標
3. 執行基本掃描
4. 查看結果報告

### 3. 監控測試
1. 開啟 Grafana (http://localhost:3000)
2. 查看系統監控儀表板
3. 檢查系統指標和告警

## 🔒 安全注意事項

### 生產環境部署
1. **變更預設密碼**
2. **設定防火牆規則**
3. **啟用 HTTPS**
4. **定期更新系統**

### 使用限制
- 僅用於授權的安全測試
- 遵守相關法律法規
- 不得用於惡意攻擊

## 🛠️ 故障排除

### 常見問題

1. **Docker 無法啟動**
   - 檢查 Docker 服務狀態
   - 確認系統資源充足
   - 重新啟動 Docker 服務

2. **連接埠衝突**
   - 檢查連接埠使用情況
   - 修改 docker-compose.yml 中的連接埠設定

3. **記憶體不足**
   - 關閉不必要的應用程式
   - 增加系統記憶體
   - 調整 Docker 資源限制

### 獲取協助
- 查看 ``docs/`` 目錄中的詳細文件
- 檢查系統日誌檔案
- 聯繫技術支援團隊

## 📞 技術支援

如需協助，請：
1. 查看完整文件 (``docs/`` 目錄)
2. 檢查系統日誌
3. 聯繫技術支援

---

**版本**: $Version  
**建立日期**: $($BuildDate.Split()[0])  
**支援**: Red Team Automation 開發團隊

🎉 **開始使用 Red Team Automation 系統！**
"@
    
    Set-Content (Join-Path $PackagePath "快速指南.md") $quickGuide -Encoding UTF8
    Write-Host "  ✅ 快速指南.md" -ForegroundColor Green
}

# 函數：創建部署配置
function New-DeploymentConfigs {
    Write-Host "⚙️  創建部署配置檔案..." -ForegroundColor Cyan
    
    # 生產環境配置
    $prodEnv = @"
# Red Team Automation 生產環境配置

# 應用程式設定
DEBUG=false
ENVIRONMENT=production
LOG_LEVEL=INFO
SECRET_KEY=change-this-in-production
JWT_SECRET_KEY=change-this-jwt-secret-in-production

# 資料庫設定
MONGODB_URL=mongodb://mongodb:27017/redteam_automation
MONGODB_USERNAME=admin
MONGODB_PASSWORD=change-this-password
REDIS_URL=redis://redis:6379
REDIS_PASSWORD=change-this-redis-password

# API 設定
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# 監控設定
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3000
GRAFANA_ADMIN_PASSWORD=change-this-grafana-password

# 安全設定
CORS_ORIGINS=["http://localhost:3000", "http://localhost:8000"]
ALLOWED_HOSTS=["localhost", "127.0.0.1"]

# 日誌設定
LOG_FILE_PATH=/app/logs/app.log
LOG_MAX_SIZE=100MB
LOG_BACKUP_COUNT=5

# 備份設定
BACKUP_ENABLED=true
BACKUP_SCHEDULE=0 2 * * *
BACKUP_RETENTION_DAYS=30
"@
    
    Set-Content (Join-Path $PackagePath ".env.production") $prodEnv -Encoding UTF8
    
    # 開發環境配置
    $devEnv = @"
# Red Team Automation 開發環境配置

# 應用程式設定
DEBUG=true
ENVIRONMENT=development
LOG_LEVEL=DEBUG
SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret-key

# 資料庫設定
MONGODB_URL=mongodb://mongodb:27017/redteam_automation_dev
MONGODB_USERNAME=admin
MONGODB_PASSWORD=admin123
REDIS_URL=redis://redis:6379

# API 設定
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1

# 監控設定
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3000
GRAFANA_ADMIN_PASSWORD=admin123

# 安全設定
CORS_ORIGINS=["*"]
ALLOWED_HOSTS=["*"]

# 日誌設定
LOG_FILE_PATH=/app/logs/app.log
LOG_MAX_SIZE=50MB
LOG_BACKUP_COUNT=3

# 備份設定
BACKUP_ENABLED=false
"@
    
    Set-Content (Join-Path $PackagePath ".env.development") $devEnv -Encoding UTF8
    
    Write-Host "  ✅ .env.production" -ForegroundColor Green
    Write-Host "  ✅ .env.development" -ForegroundColor Green
}

# 函數：創建壓縮檔案
function New-ZipArchive {
    Write-Host "📦 創建壓縮檔案..." -ForegroundColor Cyan
    
    $zipPath = Join-Path $OutputPath "$PackageName.zip"
    
    try {
        Compress-Archive -Path $PackagePath -DestinationPath $zipPath -Force
        
        # 計算檔案大小
        $zipSize = (Get-Item $zipPath).Length
        $zipSizeMB = [math]::Round($zipSize / 1MB, 2)
        
        Write-Host "  ✅ $($PackageName).zip ($zipSizeMB MB)" -ForegroundColor Green
        return @($zipPath, $zipSizeMB)
    } catch {
        Write-Host "  ⚠️  無法創建壓縮檔案: $($_.Exception.Message)" -ForegroundColor Yellow
        return $null
    }
}

# 函數：生成打包清單
function New-PackageManifest {
    param($CopiedFiles, $CopiedDirs)
    
    Write-Host "📋 生成打包清單..." -ForegroundColor Cyan
    
    $manifest = @{
        packageInfo = @{
            name = $PackageName
            version = $Version
            buildDate = $BuildDate
            packageType = "complete"
        }
        contents = @{
            coreFiles = $CopiedFiles
            directories = $CopiedDirs
            scripts = @("啟動系統.bat", "啟動系統.sh")
            documentation = @("快速指南.md", "version.json", "MANIFEST.json")
        }
        requirements = @{
            docker = "24.0+"
            dockerCompose = "2.0+"
            memory = "8GB+"
            disk = "20GB+"
        }
    }
    
    $manifest | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $PackagePath "MANIFEST.json") -Encoding UTF8
    Write-Host "  ✅ MANIFEST.json" -ForegroundColor Green
}

# 主要執行流程
try {
    # 1. 創建目錄結構
    New-PackageStructure
    
    # 2. 複製核心檔案
    $copiedFiles = Copy-CoreFiles
    
    # 3. 複製目錄
    $copiedDirs = Copy-Directories -IncludeSource $IncludeSource
    
    # 4. 創建啟動腳本
    New-StartupScripts
    
    # 5. 創建版本資訊
    New-VersionInfo
    
    # 6. 創建快速指南
    New-QuickGuide
    
    # 7. 創建部署配置
    New-DeploymentConfigs
    
    # 8. 生成打包清單
    New-PackageManifest -CopiedFiles $copiedFiles -CopiedDirs $copiedDirs
    
    # 9. 創建壓縮檔案
    $zipInfo = $null
    if (-not $NoZip) {
        $zipInfo = New-ZipArchive
    }
    
    # 計算打包大小
    $packageSize = (Get-ChildItem $PackagePath -Recurse | Measure-Object -Property Length -Sum).Sum
    $packageSizeMB = [math]::Round($packageSize / 1MB, 2)
    
    # 顯示結果
    Write-Host ""
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host "🎉 部署包創建完成！" -ForegroundColor Green
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host "📦 包名稱: $PackageName" -ForegroundColor White
    Write-Host "📍 位置: $PackagePath" -ForegroundColor White
    Write-Host "📏 大小: $packageSizeMB MB" -ForegroundColor White
    Write-Host "📅 建立時間: $BuildDate" -ForegroundColor White
    
    if ($zipInfo) {
        Write-Host "🗜️  壓縮檔: $($PackageName).zip ($($zipInfo[1]) MB)" -ForegroundColor White
    }
    
    Write-Host ""
    Write-Host "📁 包含內容:" -ForegroundColor Yellow
    Write-Host "  • 核心檔案: $($copiedFiles.Count) 個" -ForegroundColor White
    Write-Host "  • 系統目錄: $($copiedDirs.Count) 個" -ForegroundColor White
    Write-Host "  • 啟動腳本: Windows + Linux/macOS" -ForegroundColor White
    Write-Host "  • 完整文件: 快速指南、安裝清單、操作手冊" -ForegroundColor White
    Write-Host "  • 配置檔案: 生產和開發環境" -ForegroundColor White
    
    if ($IncludeSource) {
        Write-Host "  • 原始碼: 包含完整原始碼" -ForegroundColor White
    }
    
    Write-Host ""
    Write-Host "🚀 使用方式:" -ForegroundColor Yellow
    Write-Host "  1. 解壓縮到目標系統" -ForegroundColor White
    Write-Host "  2. 執行 '啟動系統.bat' (Windows) 或 './啟動系統.sh' (Linux/macOS)" -ForegroundColor White
    Write-Host "  3. 等待安裝完成" -ForegroundColor White
    Write-Host "  4. 開啟瀏覽器訪問 http://localhost:8000/docs" -ForegroundColor White
    
    Write-Host ""
    Write-Host "✅ 部署包已準備就緒，可以分發給客戶！" -ForegroundColor Green
    
} catch {
    Write-Host ""
    Write-Host "❌ 打包過程中發生錯誤: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "詳細錯誤: $($_.Exception.StackTrace)" -ForegroundColor Red
    exit 1
}