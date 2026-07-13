@echo off
REM Red Team Automation - Minimal Startup Script (Windows)
REM Starts only core services for basic functionality

setlocal enabledelayedexpansion

REM Configuration
set COMPOSE_FILE=docker-compose.core.yml
set PROJECT_NAME=redteam-minimal

echo === Red Team Automation - Minimal Startup ===
echo Starting core services only...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker first.
    exit /b 1
)

REM Check if docker-compose is available
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo Error: docker-compose is not installed.
    exit /b 1
)

REM Check if compose file exists
if not exist "%COMPOSE_FILE%" (
    echo Error: %COMPOSE_FILE% not found.
    exit /b 1
)

REM Create necessary directories
echo Creating necessary directories...
if not exist "storage" mkdir storage
if not exist "logs" mkdir logs
if not exist "data" mkdir data

REM Set environment variables if not set
if not defined MONGO_ROOT_USERNAME set MONGO_ROOT_USERNAME=admin
if not defined MONGO_ROOT_PASSWORD set MONGO_ROOT_PASSWORD=admin123
if not defined SECRET_KEY set SECRET_KEY=your-super-secret-key-change-this-in-production-at-least-32-chars
if not defined DEBUG set DEBUG=false
if not defined ENVIRONMENT set ENVIRONMENT=production
if not defined LOG_LEVEL set LOG_LEVEL=INFO

echo Environment Configuration:
echo   MongoDB User: %MONGO_ROOT_USERNAME%
echo   Environment: %ENVIRONMENT%
echo   Log Level: %LOG_LEVEL%
echo   Debug Mode: %DEBUG%

REM Stop any existing containers
echo Stopping any existing containers...
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" down --remove-orphans >nul 2>&1

REM Start core services
echo Starting core services...
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" up -d

REM Wait for services to be healthy
echo Waiting for services to be ready...

REM Check MongoDB
echo Checking MongoDB health...
set /a attempt=1
:check_mongodb
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" ps mongodb | findstr /C:"healthy" >nul 2>&1
if not errorlevel 1 (
    echo ✓ MongoDB is ready
    goto check_redis
)
if !attempt! geq 30 (
    echo ✗ MongoDB failed to start properly
    goto show_status
)
echo   Attempt !attempt!/30 - waiting for MongoDB...
timeout /t 10 /nobreak >nul
set /a attempt+=1
goto check_mongodb

:check_redis
echo Checking Redis health...
set /a attempt=1
:check_redis_loop
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" ps redis | findstr /C:"healthy" >nul 2>&1
if not errorlevel 1 (
    echo ✓ Redis is ready
    goto check_api
)
if !attempt! geq 30 (
    echo ✗ Redis failed to start properly
    goto show_status
)
echo   Attempt !attempt!/30 - waiting for Redis...
timeout /t 10 /nobreak >nul
set /a attempt+=1
goto check_redis_loop

:check_api
echo Checking Red Team API health...
set /a attempt=1
:check_api_loop
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" ps redteam-api | findstr /C:"healthy" >nul 2>&1
if not errorlevel 1 (
    echo ✓ Red Team API is ready
    goto success
)
if !attempt! geq 30 (
    echo ✗ Red Team API failed to start properly
    goto show_status
)
echo   Attempt !attempt!/30 - waiting for Red Team API...
timeout /t 10 /nobreak >nul
set /a attempt+=1
goto check_api_loop

:success
echo.
echo === Service Status ===
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" ps
echo.
echo ✓ All core services are running successfully!
echo.
echo Access Points:
echo   • Red Team API: http://localhost:8000
echo   • API Health Check: http://localhost:8000/health
echo   • MongoDB: localhost:27017
echo   • Redis: localhost:6379
echo.
echo To stop services: docker-compose -f %COMPOSE_FILE% -p %PROJECT_NAME% down
echo To view logs: docker-compose -f %COMPOSE_FILE% -p %PROJECT_NAME% logs -f
goto end

:show_status
echo.
echo === Service Status ===
docker-compose -f "%COMPOSE_FILE%" -p "%PROJECT_NAME%" ps
echo.
echo ✗ Some services failed to start properly.
echo Check logs with: docker-compose -f %COMPOSE_FILE% -p %PROJECT_NAME% logs
exit /b 1

:end
endlocal