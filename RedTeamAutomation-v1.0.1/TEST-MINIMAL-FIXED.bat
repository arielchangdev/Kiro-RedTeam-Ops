@echo off
chcp 65001 >nul
echo ========================================
echo Red Team Automation - Minimal Test
echo ========================================
echo.

echo Stopping all services...
docker-compose -f docker-compose-minimal.yml down

echo.
echo Cleaning system...
docker system prune -f

echo.
echo Starting minimal services...
docker-compose -f docker-compose-minimal.yml up -d

echo.
echo Waiting for services to start...
timeout /t 60 /nobreak

echo.
echo ========================================
echo Testing Service Status
echo ========================================

echo.
echo Checking container status...
docker-compose -f docker-compose-minimal.yml ps

echo.
echo Testing API health...
curl -f http://localhost:8000/health

echo.
echo Testing database connection...
curl -f http://localhost:8081

echo.
echo ========================================
echo Test Complete!
echo ========================================
echo.
echo Access Points:
echo   • API Health: http://localhost:8000/health
echo   • API Docs: http://localhost:8000/docs
echo   • Database: http://localhost:8081 (admin/admin123)
echo.
echo If there are issues, check logs:
echo   docker-compose -f docker-compose-minimal.yml logs
echo.
pause