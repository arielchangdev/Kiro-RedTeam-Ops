@echo off
chcp 65001 >nul
echo ========================================
echo Red Team Automation - Quick Fix
echo ========================================
echo.

echo Stopping all services...
docker-compose down

echo.
echo Cleaning old containers and images...
docker system prune -f

echo.
echo Starting core services...
docker-compose up -d mongodb redis

echo.
echo Waiting for databases to start...
timeout /t 30 /nobreak

echo.
echo Starting API service...
docker-compose up -d redteam-api

echo.
echo Waiting for API to start...
timeout /t 20 /nobreak

echo.
echo Testing API health...
curl -f http://localhost:8000/health

echo.
echo Starting monitoring services...
docker-compose up -d prometheus grafana mongo-express

echo.
echo ========================================
echo Fix Complete!
echo ========================================
echo.
echo Access Points:
echo   • API Health: http://localhost:8000/health
echo   • API Docs: http://localhost:8000/docs
echo   • Database: http://localhost:8081 (admin/admin123)
echo   • Monitoring: http://localhost:3000 (admin/admin123)
echo.
pause