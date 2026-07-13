# 建立 Red Team Automation 部署包
param(
    [string]$Version = "1.0.0"
)

Write-Host "Creating Red Team Automation deployment package v$Version..." -ForegroundColor Green

# 建立輸出目錄
$outputDir = "RedTeamAutomation-v$Version"
if (Test-Path $outputDir) {
    Remove-Item $outputDir -Recurse -Force
}
New-Item -ItemType Directory -Path $outputDir -Force | Out-Null

# 複製必要檔案
$files = @(
    "docker-compose.yml",
    "docker-compose.prod.yml", 
    "docker-compose.test.yml",
    "Dockerfile",
    "Dockerfile.prod",
    "requirements.txt",
    ".env.example",
    ".dockerignore",
    "README.md",
    "README-TESTING.md",
    "main.py",
    "pyproject.toml"
)

Write-Host "Copying files..." -ForegroundColor Cyan
foreach ($file in $files) {
    if (Test-Path $file) {
        Copy-Item $file $outputDir -Force
        Write-Host "  $file" -ForegroundColor Green
    }
}

# 複製目錄
$dirs = @("deploy", "scripts", "docker", "templates", "src", "tests", "frontend")
Write-Host "Copying directories..." -ForegroundColor Cyan
foreach ($dir in $dirs) {
    if (Test-Path $dir) {
        Copy-Item $dir $outputDir -Recurse -Force
        Write-Host "  $dir/" -ForegroundColor Green
    }
}

# 建立快速啟動腳本
$quickStart = @"
@echo off
echo Starting Red Team Automation System...
echo.
powershell -ExecutionPolicy Bypass -File "deploy\RedTeamAutomation-Installer.ps1"
pause
"@

Set-Content "$outputDir\START-SYSTEM.bat" $quickStart

Write-Host ""
Write-Host "Deployment package created: $outputDir" -ForegroundColor Green
Write-Host "Ready to distribute!" -ForegroundColor Yellow