@echo off
REM Red Team Automation Environment Manager (Windows)
REM Simple environment switching and configuration management

setlocal enabledelayedexpansion

set COMMAND=%1
set ENVIRONMENT=%2

if "%COMMAND%"=="" (
    call :show_help
    exit /b 0
)

if "%COMMAND%"=="list" (
    call :list_environments
    exit /b 0
)

if "%COMMAND%"=="switch" (
    if "%ENVIRONMENT%"=="" (
        echo Error: Environment name required
        call :show_help
        exit /b 1
    )
    call :switch_environment %ENVIRONMENT%
    exit /b 0
)

if "%COMMAND%"=="validate" (
    if "%ENVIRONMENT%"=="" (
        echo Error: Environment name required
        call :show_help
        exit /b 1
    )
    call :validate_environment %ENVIRONMENT%
    exit /b 0
)

if "%COMMAND%"=="generate-env" (
    if "%ENVIRONMENT%"=="" (
        echo Error: Environment name required
        call :show_help
        exit /b 1
    )
    call :generate_env %ENVIRONMENT%
    exit /b 0
)

echo Error: Unknown command '%COMMAND%'
call :show_help
exit /b 1

:show_help
echo Red Team Automation Environment Manager
echo.
echo Usage: env-manager.bat ^<command^> [environment]
echo.
echo Commands:
echo   list                    - List available environments
echo   switch ^<env^>            - Switch to environment
echo   validate ^<env^>          - Validate environment configuration
echo   generate-env ^<env^>      - Generate .env file for environment
echo.
echo Available environments:
echo   core        - Minimal core services only
echo   development - Development with tools and debugging
echo   test        - Testing environment for CI/CD
echo   production  - Production with full security
echo   minimal     - Enhanced minimal with optional services
goto :eof

:list_environments
echo Available environments:
echo ==================================================
echo • core        - Minimal core services only
echo   Compose file: docker-compose.core.yml
echo.
echo • development - Development environment with tools and debugging
echo   Compose file: docker-compose.dev.yml
echo.
echo • test        - Testing environment for CI/CD and automated testing
echo   Compose file: docker-compose.test.yml
echo.
echo • production  - Production environment with full security and monitoring
echo   Compose file: docker-compose.production.yml
echo.
echo • minimal     - Enhanced minimal with optional management and monitoring
echo   Compose file: docker-compose.minimal-enhanced.yml
goto :eof

:switch_environment
set ENV_NAME=%1

REM Validate environment name
if "%ENV_NAME%"=="core" (
    set COMPOSE_FILE=docker-compose.core.yml
    set ENV_DESC=Core services only
) else if "%ENV_NAME%"=="development" (
    set COMPOSE_FILE=docker-compose.dev.yml
    set ENV_DESC=Development environment
) else if "%ENV_NAME%"=="test" (
    set COMPOSE_FILE=docker-compose.test.yml
    set ENV_DESC=Testing environment
) else if "%ENV_NAME%"=="production" (
    set COMPOSE_FILE=docker-compose.production.yml
    set ENV_DESC=Production environment
) else if "%ENV_NAME%"=="minimal" (
    set COMPOSE_FILE=docker-compose.minimal-enhanced.yml
    set ENV_DESC=Enhanced minimal environment
) else (
    echo Error: Unknown environment '%ENV_NAME%'
    call :show_help
    exit /b 1
)

echo Switching to environment: %ENV_NAME%
echo Description: %ENV_DESC%
echo Compose file: %COMPOSE_FILE%

REM Check if compose file exists
if not exist "%COMPOSE_FILE%" (
    echo Error: Compose file not found: %COMPOSE_FILE%
    exit /b 1
)

REM Generate environment file
call :generate_env %ENV_NAME%

REM Create startup script
call :create_startup_script %ENV_NAME% %COMPOSE_FILE%

echo.
echo Environment switched successfully!
echo Generated files:
echo   .env - Environment variables
echo   start-%ENV_NAME%.bat - Startup script
echo.
echo To start the environment:
echo   start-%ENV_NAME%.bat
echo.
echo Or manually:
echo   docker-compose -f %COMPOSE_FILE% up -d
goto :eof

:validate_environment
set ENV_NAME=%1

REM Validate environment name and get compose file
if "%ENV_NAME%"=="core" (
    set COMPOSE_FILE=docker-compose.core.yml
) else if "%ENV_NAME%"=="development" (
    set COMPOSE_FILE=docker-compose.dev.yml
) else if "%ENV_NAME%"=="test" (
    set COMPOSE_FILE=docker-compose.test.yml
) else if "%ENV_NAME%"=="production" (
    set COMPOSE_FILE=docker-compose.production.yml
) else if "%ENV_NAME%"=="minimal" (
    set COMPOSE_FILE=docker-compose.minimal-enhanced.yml
) else (
    echo Error: Unknown environment '%ENV_NAME%'
    exit /b 1
)

echo Validating environment: %ENV_NAME%
echo ------------------------------

REM Check if compose file exists
if exist "%COMPOSE_FILE%" (
    echo ✓ Compose file exists: %COMPOSE_FILE%
) else (
    echo ✗ Compose file not found: %COMPOSE_FILE%
    exit /b 1
)

REM Validate compose file syntax
docker-compose -f "%COMPOSE_FILE%" config >nul 2>&1
if errorlevel 1 (
    echo ✗ Compose file syntax error
    docker-compose -f "%COMPOSE_FILE%" config
    exit /b 1
) else (
    echo ✓ Compose file syntax is valid
)

REM Check for required directories
if not exist "storage" (
    echo ⚠ Directory missing (will be created): storage
    mkdir storage
) else (
    echo ✓ Directory exists: storage
)

if not exist "logs" (
    echo ⚠ Directory missing (will be created): logs
    mkdir logs
) else (
    echo ✓ Directory exists: logs
)

if not exist "data" (
    echo ⚠ Directory missing (will be created): data
    mkdir data
) else (
    echo ✓ Directory exists: data
)

echo ✓ Environment validation completed
goto :eof

:generate_env
set ENV_NAME=%1

echo Generating .env file for environment: %ENV_NAME%

(
echo # Environment configuration for %ENV_NAME%
echo # Generated automatically
echo.
echo # Core Configuration
if "%ENV_NAME%"=="development" (
    echo ENVIRONMENT=development
    echo DEBUG=true
    echo LOG_LEVEL=DEBUG
) else if "%ENV_NAME%"=="test" (
    echo ENVIRONMENT=test
    echo DEBUG=false
    echo LOG_LEVEL=WARNING
    echo TESTING=true
) else (
    echo ENVIRONMENT=production
    echo DEBUG=false
    echo LOG_LEVEL=INFO
)
echo.
echo # Database Configuration
echo MONGO_ROOT_USERNAME=admin
echo MONGO_ROOT_PASSWORD=change_this_password_in_production
echo.
echo # Security Configuration
echo SECRET_KEY=change_this_secret_key_in_production_at_least_32_characters_long
echo.
echo # Port Configuration
if "%ENV_NAME%"=="test" (
    echo API_PORT=8001
    echo MONGODB_PORT=27018
    echo REDIS_PORT=6380
) else (
    echo API_PORT=8000
    echo MONGODB_PORT=27017
    echo REDIS_PORT=6379
)

if "%ENV_NAME%"=="development" (
    echo MONGO_EXPRESS_PORT=8081
    echo REDIS_COMMANDER_PORT=8082
    echo PROMETHEUS_PORT=9090
    echo GRAFANA_PORT=3000
)

if "%ENV_NAME%"=="production" (
    echo HTTP_PORT=80
    echo HTTPS_PORT=443
    echo PROMETHEUS_PORT=9090
    echo GRAFANA_PORT=3000
    echo ALERTMANAGER_PORT=9093
    echo NODE_EXPORTER_PORT=9100
    echo.
    echo # Production-specific Configuration
    echo GRAFANA_ADMIN_PASSWORD=change_this_grafana_password
    echo WORKERS=4
    echo MAX_WORKERS=8
    echo WORKER_TIMEOUT=120
)

if "%ENV_NAME%"=="minimal" (
    echo MONGO_EXPRESS_PORT=8081
    echo PROMETHEUS_PORT=9090
    echo GRAFANA_PORT=3000
)
) > .env

echo Environment file generated: .env
echo ⚠️ Remember to update passwords and secret keys before deployment!
goto :eof

:create_startup_script
set ENV_NAME=%1
set COMPOSE_FILE=%2

(
echo @echo off
echo REM Red Team Automation - %ENV_NAME% Environment Startup Script
echo REM Generated automatically
echo.
echo echo Starting Red Team Automation - %ENV_NAME% Environment
echo echo Compose file: %COMPOSE_FILE%
echo.
echo REM Check if Docker is running
echo docker info ^>nul 2^>^&1
echo if errorlevel 1 ^(
echo     echo Error: Docker is not running. Please start Docker first.
echo     exit /b 1
echo ^)
echo.
echo REM Create necessary directories
echo if not exist "storage" mkdir storage
echo if not exist "logs" mkdir logs
echo if not exist "data" mkdir data
echo.
echo REM Stop any existing containers
echo echo Stopping existing containers...
echo docker-compose -f %COMPOSE_FILE% down --remove-orphans ^>nul 2^>^&1
echo.
echo REM Start services
echo echo Starting services...

if "%ENV_NAME%"=="development" (
    echo docker-compose -f %COMPOSE_FILE% --profile monitoring up -d
) else if "%ENV_NAME%"=="production" (
    echo docker-compose -f %COMPOSE_FILE% --profile monitoring up -d
) else if "%ENV_NAME%"=="minimal" (
    echo docker-compose -f %COMPOSE_FILE% --profile management --profile monitoring up -d
) else if "%ENV_NAME%"=="test" (
    echo docker-compose -f %COMPOSE_FILE% --profile testing up -d
) else (
    echo docker-compose -f %COMPOSE_FILE% up -d
)

echo.
echo REM Wait for services to be ready
echo echo Waiting for services to be ready...
echo timeout /t 10 /nobreak ^>nul
echo.
echo REM Show status
echo echo Service status:
echo docker-compose -f %COMPOSE_FILE% ps
echo.
echo echo Environment started successfully!
echo echo Access points:

if "%ENV_NAME%"=="test" (
    echo echo   API: http://localhost:8001
) else (
    echo echo   API: http://localhost:8000
)

if "%ENV_NAME%"=="development" (
    echo echo   MongoDB Express: http://localhost:8081
    echo echo   Redis Commander: http://localhost:8082
    echo echo   Prometheus: http://localhost:9090
    echo echo   Grafana: http://localhost:3000
)

if "%ENV_NAME%"=="production" (
    echo echo   Prometheus: http://localhost:9090
    echo echo   Grafana: http://localhost:3000
    echo echo   Alertmanager: http://localhost:9093
)

if "%ENV_NAME%"=="minimal" (
    echo echo   MongoDB Express: http://localhost:8081
    echo echo   Prometheus: http://localhost:9090
    echo echo   Grafana: http://localhost:3000
)
) > start-%ENV_NAME%.bat

echo Startup script created: start-%ENV_NAME%.bat
goto :eof