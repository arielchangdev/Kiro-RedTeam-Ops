@echo off
REM Red Team Automation 系統診斷腳本
REM System Diagnostics Script for Red Team Automation

echo ========================================
echo Red Team Automation 系統診斷工具
echo System Diagnostics Tool
echo ========================================
echo.

REM 檢查Python是否安裝
python --version >nul 2>&1
if errorlevel 1 (
    echo 錯誤: 未找到Python，請先安裝Python 3.8+
    echo Error: Python not found, please install Python 3.8+
    pause
    exit /b 1
)

REM 執行診斷
echo 正在執行系統診斷...
echo Running system diagnostics...
echo.

python scripts/run_diagnostics.py

REM 檢查執行結果
if errorlevel 1 (
    echo.
    echo 診斷發現問題，請查看上方的詳細信息
    echo Diagnostics found issues, please check the details above
) else (
    echo.
    echo 診斷完成
    echo Diagnostics completed
)

echo.
echo 按任意鍵退出...
echo Press any key to exit...
pause >nul