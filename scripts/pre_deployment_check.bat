@echo off
REM 部署前驗證檢查 - Windows批次腳本
REM Pre-deployment Validation Check - Windows Batch Script

setlocal enabledelayedexpansion

echo.
echo ========================================
echo Red Team Automation 部署前驗證檢查
echo Pre-deployment Validation Check
echo ========================================
echo.

REM 檢查Python是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo 錯誤: Python未安裝或不在PATH中
    echo Error: Python is not installed or not in PATH
    echo 請安裝Python 3.7或更高版本
    echo Please install Python 3.7 or higher
    pause
    exit /b 1
)

REM 切換到項目根目錄
cd /d "%~dp0\.."

REM 檢查腳本是否存在
if not exist "scripts\pre_deployment_check.py" (
    echo 錯誤: 找不到驗證腳本
    echo Error: Validation script not found
    echo 請確保在正確的項目目錄中執行此腳本
    echo Please ensure you are running this script in the correct project directory
    pause
    exit /b 1
)

REM 執行驗證檢查
echo 正在執行部署前驗證檢查...
echo Running pre-deployment validation check...
echo.

python scripts\pre_deployment_check.py %*

set EXIT_CODE=%errorlevel%

echo.
echo ========================================

if %EXIT_CODE% equ 0 (
    echo ✅ 驗證完成 - 系統準備就緒
    echo ✅ Validation completed - System ready
) else if %EXIT_CODE% equ 1 (
    echo ⚠️ 驗證完成 - 有警告
    echo ⚠️ Validation completed - Warnings found
) else if %EXIT_CODE% equ 2 (
    echo ❌ 驗證失敗 - 系統未準備好
    echo ❌ Validation failed - System not ready
) else (
    echo ❓ 驗證過程中發生錯誤
    echo ❓ Error occurred during validation
)

echo ========================================
echo.

REM 如果有錯誤，暫停以便查看結果
if %EXIT_CODE% neq 0 (
    echo 按任意鍵繼續...
    echo Press any key to continue...
    pause >nul
)

exit /b %EXIT_CODE%