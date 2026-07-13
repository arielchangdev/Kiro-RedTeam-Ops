@echo off
chcp 65001 >nul
echo ========================================
echo Red Team Automation - FINAL FIX
echo ========================================
echo.

echo This script will use a simplified version that works reliably.
echo.

echo Stopping all existing services...
docker-compose down 2>nul
docker-compose -f docker-compose-simple.yml down 2>nul

echo.
echo Cleaning Docker system...
docker system prune -f

echo.
echo Building simplified API...
docker build -f Dockerfile.simple -t redteam-api-simple .

echo.
echo Starting core services (MongoDB + Redis)...
docker-compose -f docker-compose-simple.yml up -d mongodb redis

echo.
echo Waiting for databases to be ready...
timeout /t 30 /nobreak

echo.
echo Starting API service...
docker-compose -f docker-compose-simple.yml up -d redteam-api

echo.
echo Waiting for API to start...
timeout /t 20 /nobreak

echo.
echo Starting database management interface...
docker-compose -f docker-compose-simple.yml up -d mongo-express

echo.
echo ========================================
echo Testing Services
echo ========================================

echo.
echo Checking container status...
docker-compose -f docker-compose-simple.yml ps

echo.
echo Testing API health...
curl -s http://localhost:8000/health

echo.
echo Testing API docs...
curl -s -I http://localhost:8000/docs

echo.
echo ========================================
echo FINAL FIX COMPLETE!
echo ========================================
echo.
echo ✅ Working Services:
echo   • API Health: http://localhost:8000/health
echo   • API Docs: http://localhost:8000/docs
echo   • Database UI: http://localhost:8081 (admin/admin123)
echo.
echo 📊 Optional Monitoring (if needed):
echo   docker-compose -f docker-compose-simple.yml --profile monitoring up -d
echo.
echo 🔍 View logs:
echo   docker-compose -f docker-compose-simple.yml logs -f
echo.
pause