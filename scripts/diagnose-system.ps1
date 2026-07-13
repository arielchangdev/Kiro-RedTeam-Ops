# Red Team Automation 系統診斷 PowerShell 腳本
# System Diagnostics PowerShell Script for Red Team Automation

param(
    [switch]$Verbose,
    [switch]$Json,
    [string]$Output,
    [switch]$Quiet
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Red Team Automation 系統診斷工具" -ForegroundColor Cyan
Write-Host "System Diagnostics Tool" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 檢查Python是否安裝
try {
    $pythonVersion = python --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Python not found"
    }
    Write-Host "Python版本: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "錯誤: 未找到Python，請先安裝Python 3.8+" -ForegroundColor Red
    Write-Host "Error: Python not found, please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# 構建命令參數
$args = @()
if ($Verbose) { $args += "--verbose" }
if ($Json) { $args += "--json" }
if ($Quiet) { $args += "--quiet" }
if ($Output) { $args += "--output", $Output }

# 執行診斷
Write-Host "正在執行系統診斷..." -ForegroundColor Blue
Write-Host "Running system diagnostics..." -ForegroundColor Blue
Write-Host ""

try {
    if ($args.Count -gt 0) {
        & python -m src.core.diagnostics.cli @args
    } else {
        & python scripts/run_diagnostics.py
    }
    
    $exitCode = $LASTEXITCODE
    
    Write-Host ""
    switch ($exitCode) {
        0 { 
            Write-Host "診斷完成，系統狀態良好" -ForegroundColor Green
            Write-Host "Diagnostics completed, system is healthy" -ForegroundColor Green
        }
        1 { 
            Write-Host "診斷發現嚴重問題，需要立即修復" -ForegroundColor Red
            Write-Host "Diagnostics found critical issues that need immediate attention" -ForegroundColor Red
        }
        2 { 
            Write-Host "診斷發現警告，建議進行優化" -ForegroundColor Yellow
            Write-Host "Diagnostics found warnings, optimization recommended" -ForegroundColor Yellow
        }
        default { 
            Write-Host "診斷過程中發生未知錯誤" -ForegroundColor Red
            Write-Host "Unknown error occurred during diagnostics" -ForegroundColor Red
        }
    }
    
    exit $exitCode
    
} catch {
    Write-Host "執行診斷時發生錯誤: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Error running diagnostics: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}