@echo off
REM 部署後驗證測試 - Windows批次腳本
REM Post-deployment Validation Test - Windows Batch Script

setlocal enabledelayedexpansion

echo.
echo ========================================
echo Red Team Automation 部署後驗證測試
echo Post-deployment Validation Test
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
if not exist "scripts\post_deployment_test.py" (
    echo 錯誤: 找不到測試腳本
    echo Error: Test script not found
    echo 請確保在正確的項目目錄中執行此腳本
    echo Please ensure you are running this script in the correct project directory
    pause
    exit /b 1
)

REM 執行部署後測試
echo 正在執行部署後驗證測試...
echo Running post-deployment validation test...
echo.

python scripts\post_deployment_test.py %*

set EXIT_CODE=%errorlevel%

echo.
echo ========================================

if %EXIT_CODE% equ 0 (
    echo ✅ 測試完成 - 所有測試通過
    echo ✅ Test completed - All tests passed
) else if %EXIT_CODE% equ 1 (
    echo ⚠️ 測試完成 - 有警告
    echo ⚠️ Test completed - Warnings found
) else if %EXIT_CODE% equ 2 (
    echo ❌ 測試失敗 - 發現問題
    echo ❌ Test failed - Issues found
) else (
    echo ❓ 測試過程中發生錯誤
    echo ❓ Error occurred during testing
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