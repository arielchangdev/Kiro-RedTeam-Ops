# PowerShell script for backup and recovery testing on Windows
# This script provides comprehensive testing of backup and disaster recovery functionality

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet("comprehensive", "quick", "integrity", "restore", "recovery")]
    [string]$TestMode = "comprehensive",
    
    [Parameter(Mandatory=$false)]
    [string]$BackupId = "",
    
    [Parameter(Mandatory=$false)]
    [string]$OutputFile = "",
    
    [Parameter(Mandatory=$false)]
    [switch]$DryRun = $false,
    
    [Parameter(Mandatory=$false)]
    [switch]$Verbose = $false
)

# Set error action preference
$ErrorActionPreference = "Stop"

# Color functions for output
function Write-Success {
    param([string]$Message)
    Write-Host "✅ $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "❌ $Message" -ForegroundColor Red
}

function Write-Warning {
    param([string]$Message)
    Write-Host "⚠️  $Message" -ForegroundColor Yellow
}

function Write-Info {
    param([string]$Message)
    Write-Host "ℹ️  $Message" -ForegroundColor Blue
}

# Configuration
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$PythonScript = Join-Path $ScriptDir "test_backup_recovery_flow.py"
$DataDir = Join-Path $ProjectRoot "data\backup_tests"

# Ensure data directory exists
if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

function Test-Prerequisites {
    Write-Info "Checking prerequisites..."
    
    # Check Python
    try {
        $pythonVersion = python --version 2>&1
        Write-Success "Python found: $pythonVersion"
    }
    catch {
        Write-Error "Python not found. Please install Python 3.8 or later."
        return $false
    }
    
    # Check if project dependencies are installed
    try {
        python -c "import asyncio, json, pathlib" 2>$null
        Write-Success "Required Python modules available"
    }
    catch {
        Write-Error "Required Python modules not available. Please run 'pip install -r requirements.txt'"
        return $false
    }
    
    # Check if backup test script exists
    if (-not (Test-Path $PythonScript)) {
        Write-Error "Backup test script not found: $PythonScript"
        return $false
    }
    
    # Check Docker (if available)
    try {
        $dockerVersion = docker --version 2>$null
        Write-Success "Docker found: $dockerVersion"
    }
    catch {
        Write-Warning "Docker not found. Some tests may not work properly."
    }
    
    # Check Docker Compose (if available)
    try {
        $composeVersion = docker-compose --version 2>$null
        Write-Success "Docker Compose found: $composeVersion"
    }
    catch {
        Write-Warning "Docker Compose not found. Some tests may not work properly."
    }
    
    return $true
}

function Invoke-BackupTest {
    param(
        [string]$Mode,
        [string]$BackupId,
        [string]$OutputFile,
        [bool]$DryRun
    )
    
    Write-Info "Starting backup and recovery test in $Mode mode..."
    
    # Build Python command
    $pythonArgs = @("$PythonScript", "--mode", $Mode)
    
    if ($BackupId) {
        $pythonArgs += @("--backup-id", $BackupId)
    }
    
    if ($OutputFile) {
        $pythonArgs += @("--output", $OutputFile)
    }
    
    if ($DryRun) {
        $pythonArgs += "--dry-run"
    }
    
    if ($Verbose) {
        $pythonArgs += "--verbose"
    }
    
    try {
        # Change to project root directory
        Push-Location $ProjectRoot
        
        # Run Python test script
        $result = & python @pythonArgs
        $exitCode = $LASTEXITCODE
        
        if ($exitCode -eq 0) {
            Write-Success "Backup and recovery test completed successfully"
            return $true
        }
        else {
            Write-Error "Backup and recovery test failed with exit code: $exitCode"
            return $false
        }
    }
    catch {
        Write-Error "Failed to run backup test: $($_.Exception.Message)"
        return $false
    }
    finally {
        Pop-Location
    }
}

function Show-TestResults {
    param([string]$OutputFile)
    
    if ($OutputFile -and (Test-Path $OutputFile)) {
        Write-Info "Test results saved to: $OutputFile"
        
        try {
            $results = Get-Content $OutputFile | ConvertFrom-Json
            
            Write-Host "`n=== Test Results Summary ===" -ForegroundColor Cyan
            Write-Host "Total Tests: $($results.total_tests)" -ForegroundColor White
            Write-Host "Passed Tests: $($results.passed_tests)" -ForegroundColor Green
            Write-Host "Failed Tests: $($results.failed_tests)" -ForegroundColor Red
            Write-Host "Success Rate: $([math]::Round($results.success_rate * 100, 2))%" -ForegroundColor White
            Write-Host "Duration: $([math]::Round($results.duration_seconds, 1)) seconds" -ForegroundColor White
            
            if ($results.test_results) {
                Write-Host "`n=== Individual Test Results ===" -ForegroundColor Cyan
                foreach ($testName in $results.test_results.PSObject.Properties.Name) {
                    $testResult = $results.test_results.$testName
                    $status = if ($testResult) { "✅ PASS" } else { "❌ FAIL" }
                    Write-Host "$status - $testName" -ForegroundColor $(if ($testResult) { "Green" } else { "Red" })
                }
            }
        }
        catch {
            Write-Warning "Could not parse test results file: $($_.Exception.Message)"
        }
    }
}

function Show-Usage {
    Write-Host @"
Backup and Recovery Test Script for Windows

Usage: .\backup_recovery_test.ps1 [OPTIONS]

Options:
  -TestMode <mode>     Test mode: comprehensive, quick, integrity, restore, recovery (default: comprehensive)
  -BackupId <id>       Specific backup ID to test (optional)
  -OutputFile <file>   Output file for test results (optional)
  -DryRun             Run in dry-run mode without making changes
  -Verbose            Enable verbose output
  -Help               Show this help message

Examples:
  .\backup_recovery_test.ps1
  .\backup_recovery_test.ps1 -TestMode quick
  .\backup_recovery_test.ps1 -TestMode integrity -BackupId backup_20241014_120000
  .\backup_recovery_test.ps1 -TestMode comprehensive -OutputFile results.json
  .\backup_recovery_test.ps1 -DryRun -Verbose

Test Modes:
  comprehensive  - Run all backup and recovery tests (default)
  quick         - Run essential tests only
  integrity     - Test backup integrity only
  restore       - Test backup restore functionality
  recovery      - Test disaster recovery plans
"@
}

# Main execution
function Main {
    Write-Host "=== Backup and Recovery Test Script ===" -ForegroundColor Cyan
    Write-Host "Starting at: $(Get-Date)" -ForegroundColor Gray
    Write-Host ""
    
    # Check prerequisites
    if (-not (Test-Prerequisites)) {
        Write-Error "Prerequisites check failed. Please resolve the issues above."
        exit 1
    }
    
    Write-Host ""
    
    # Generate output file if not specified
    if (-not $OutputFile) {
        $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $OutputFile = Join-Path $DataDir "test_results_$timestamp.json"
    }
    
    # Run the test
    $success = Invoke-BackupTest -Mode $TestMode -BackupId $BackupId -OutputFile $OutputFile -DryRun $DryRun
    
    Write-Host ""
    
    # Show results
    Show-TestResults -OutputFile $OutputFile
    
    Write-Host ""
    Write-Host "=== Test Completed ===" -ForegroundColor Cyan
    Write-Host "Finished at: $(Get-Date)" -ForegroundColor Gray
    
    if ($success) {
        Write-Success "All tests completed successfully!"
        exit 0
    }
    else {
        Write-Error "Some tests failed. Please check the results above."
        exit 1
    }
}

# Handle help parameter
if ($args -contains "-Help" -or $args -contains "--help" -or $args -contains "-h") {
    Show-Usage
    exit 0
}

# Run main function
try {
    Main
}
catch {
    Write-Error "Script execution failed: $($_.Exception.Message)"
    if ($Verbose) {
        Write-Host $_.ScriptStackTrace -ForegroundColor Red
    }
    exit 1
}