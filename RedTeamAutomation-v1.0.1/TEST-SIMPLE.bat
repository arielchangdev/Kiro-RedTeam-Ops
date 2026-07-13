@echo off
echo ========================================
echo Red Team Automation - Simple Test
echo ========================================
echo.

echo This will start basic services only:
echo - MongoDB Database (port 27017)
echo - Redis Cache (port 6379)
echo - MongoDB Admin (port 8081)
echo.

echo Checking Docker...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed
    pause
    exit /b 1
)

echo Creating .env file...
if not exist .env (
    copy .env.example .env
)

echo.
echo Starting basic services...
docker-compose up -d mongodb redis mongo-express

echo.
echo Waiting for services...
timeout /t 30 /nobreak

echo.
echo Service Status:
docker-compose ps

echo.
echo ========================================
echo Access Points:
echo   MongoDB Admin: http://localhost:8081 (admin/admin123)
echo   MongoDB Direct: mongodb://admin:admin123@localhost:27017
echo   Redis: redis://localhost:6379
echo ========================================
echo.
echo Press any key to continue...
pause