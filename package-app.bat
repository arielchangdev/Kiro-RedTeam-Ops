@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║            Red Team Automation 應用程式打包工具              ║
echo ║                        一鍵打包程式                          ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🎯 開始打包 Red Team Automation 應用程式...
echo.

REM 檢查 PowerShell 是否可用
powershell -Command "Write-Host '✅ PowerShell 可用' -ForegroundColor Green" 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ PowerShell 不可用，請安裝 PowerShell 5.0 或更高版本
    pause
    exit /b 1
)

REM 檢查 Python 是否可用
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ 使用 Python 版本打包工具
    python scripts/package-application.py --version 1.0.0
) else (
    echo ✅ 使用 PowerShell 版本打包工具
    powershell -ExecutionPolicy Bypass -File "scripts/package-application.ps1" -Version "1.0.0"
)

if %ERRORLEVEL% EQU 0 (
    echo.
    echo 🎉 打包完成！
    echo 📦 部署包位置: dist/RedTeamAutomation-v1.0.0/
    echo 🗜️  壓縮檔位置: dist/RedTeamAutomation-v1.0.0.zip
    echo.
    echo 🚀 現在可以將部署包分發給客戶使用！
) else (
    echo.
    echo ❌ 打包失敗，請檢查錯誤訊息
)

echo.
pause