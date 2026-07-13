@echo off
chcp 65001 >nul
echo ========================================
echo Red Team Automation - Diagnostic Tool
echo ========================================
echo.

echo Checking Docker status...
docker --version
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop and try again.
    pause
    exit /b 1
)
echo Docker is running OK

echo.
echo Checking container status...
docker-compose ps

echo.
echo Checking API logs...
docker-compose logs --tail=20 redteam-api

echo.
echo Checking Prometheus logs...
docker-compose logs --tail=10 prometheus

echo.
echo Testing API endpoints...
echo Testing /health...
curl -s http://localhost:8000/health

echo.
echo Testing /docs...
curl -s -I http://localhost:8000/docs

echo.
echo ========================================
echo Diagnostic Complete
echo ========================================
pause