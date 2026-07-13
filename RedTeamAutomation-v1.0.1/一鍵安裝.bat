@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║            Red Team Automation 系統 - 一鍵安裝               ║
echo ║                        版本 v1.0.1                          ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🚀 正在檢查系統環境...
echo.

REM 檢查 Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker 未安裝
    echo.
    echo 📥 請先安裝 Docker Desktop:
    echo    https://www.docker.com/products/docker-desktop
    echo.
    echo 安裝完成後請重新執行此程式
    pause
    exit /b 1
)

REM 檢查 Docker 是否運行
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker 未運行
    echo.
    echo 🔧 請啟動 Docker Desktop 後重新執行此程式
    pause
    exit /b 1
)

echo ✅ Docker 環境正常
echo.

echo 🔧 正在準備安裝環境...

REM 建立環境設定檔
if not exist .env (
    copy .env.example .env >nul
    echo ✅ 建立環境設定檔
)

REM 清理舊的容器和網路
echo 🧹 清理舊的容器和網路...
docker-compose down >nul 2>&1
docker network prune -f >nul 2>&1

echo.
echo 🚀 開始安裝 Red Team Automation 系統...
echo    這可能需要 5-15 分鐘，請耐心等待...
echo.

REM 啟動系統
docker-compose up -d

if %errorlevel% equ 0 (
    echo.
    echo ⏳ 等待服務啟動完成...
    timeout /t 60 /nobreak >nul
    
    echo.
    echo 📊 檢查服務狀態...
    docker-compose ps
    
    echo.
    echo 🧪 測試系統連接...
    
    REM 測試 API
    curl -s http://localhost:8000/api/v1/health >nul 2>&1
    if %errorlevel% equ 0 (
        echo ✅ API 服務正常
    ) else (
        echo ⚠️  API 服務啟動中...
    )
    
    echo.
    echo ╔══════════════════════════════════════════════════════════════╗
    echo ║                    🎉 安裝完成！                             ║
    echo ╚══════════════════════════════════════════════════════════════╝
    echo.
    echo 🌐 系統存取點:
    echo    • API 文件: http://localhost:8000/docs
    echo    • 系統監控: http://localhost:3000 (admin/admin123)
    echo    • 資料庫管理: http://localhost:8081 (admin/admin123)
    echo.
    echo 📋 常用指令:
    echo    • 查看狀態: docker-compose ps
    echo    • 查看日誌: docker-compose logs -f
    echo    • 停止系統: docker-compose down
    echo.
    echo 📚 更多說明請查看:
    echo    • 一鍵安裝指南.md
    echo    • 開始使用.md
    echo    • 使用指南.md
    echo.
    
    REM 詢問是否開啟瀏覽器
    set /p openBrowser="是否要開啟瀏覽器查看 API 文件？(Y/n): "
    if /i "%openBrowser%"=="y" (
        start http://localhost:8000/docs
    )
    if /i "%openBrowser%"=="" (
        start http://localhost:8000/docs
    )
    
) else (
    echo.
    echo ❌ 安裝失敗！
    echo.
    echo 🔍 故障排除建議:
    echo    1. 確認 Docker Desktop 正在運行
    echo    2. 檢查系統資源 (記憶體 8GB+, 磁碟 20GB+)
    echo    3. 查看錯誤日誌: docker-compose logs
    echo    4. 重新執行安裝程式
    echo.
    echo 📞 需要協助請查看 "一鍵安裝指南.md"
)

echo.
echo 按任意鍵結束...
pause >nul