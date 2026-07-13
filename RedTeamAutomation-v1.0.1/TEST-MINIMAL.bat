@echo off
echo ========================================
echo Red Team Automation - Minimal Test
echo ========================================
echo.

echo This will start a minimal version with:
echo - API Server (port 8000)
echo - MongoDB Database (port 27017)
echo - Redis Cache (port 6379)
echo - MongoDB Admin (port 8081)
echo.

echo Checking Docker...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed
    echo Please install Docker Desktop first
    pause
    exit /b 1
)

echo Creating .env file...
if not exist .env (
    copy .env.example .env
)

echo.
echo Starting minimal system...
docker-compose up -d mongodb redis redteam-api mongo-express

echo.
echo Waiting for services...
timeout /t 45 /nobreak

echo.
echo Service Status:
docker-compose ps

echo.
echo ========================================
echo Access Points:
echo   API: http://localhost:8000/docs
echo   MongoDB Admin: http://localhost:8081 (admin/admin123)
echo ========================================
echo.
echo Press any key to continue...
pause