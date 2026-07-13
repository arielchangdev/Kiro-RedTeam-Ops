@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                Red Team Automation 系統                      ║
echo ║                     快速啟動程式                             ║
echo ║                     版本 1.0.0                              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🔍 檢查系統需求...
echo.

REM 檢查 Docker
echo 檢查 Docker...
docker --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker 不可用，請先安裝 Docker Desktop
    echo 下載地址: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)
echo ✅ Docker 可用

REM 檢查 Docker Compose
echo 檢查 Docker Compose...
docker-compose --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker Compose 不可用
    pause
    exit /b 1
)
echo ✅ Docker Compose 可用

echo.
echo ⚙️  初始化環境...

REM 設定環境變數
if exist .env.example (
    copy .env.example .env >nul 2>&1
    echo ✅ 環境配置已設定
)

REM 創建必要目錄
if not exist logs mkdir logs
if not exist data mkdir data
if not exist backups mkdir backups
echo ✅ 目錄結構已創建

echo.
echo 🚀 啟動系統服務...
docker-compose up -d

if %ERRORLEVEL% EQU 0 (
    echo ✅ 服務啟動成功
    echo.
    echo ⏳ 等待服務就緒...
    timeout /t 30 /nobreak >nul
    
    echo.
    echo 🌐 系統存取資訊:
    echo ================================
    echo 🔗 API 文件:      http://localhost:8000/docs
    echo 🎯 Web 介面:      http://localhost:8000
    echo 📊 Grafana 監控:  http://localhost:3000 (admin/admin123)
    echo 🗄️  MongoDB 管理:  http://localhost:8081 (admin/admin123)
    echo 📈 Prometheus:    http://localhost:9090
    echo.
    echo 🎉 系統已準備就緒！請開啟瀏覽器訪問上述網址。
) else (
    echo ❌ 服務啟動失敗
    echo 請檢查 Docker 是否正常運行
)

echo.
pause