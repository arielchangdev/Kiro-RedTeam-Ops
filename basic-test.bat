@echo off
echo.
echo Red Team Automation 基本測試
echo ============================
echo.

echo 檢查 Docker...
docker --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker 不可用
    goto :end
)

echo.
echo 檢查 Docker Compose...
docker-compose --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker Compose 不可用
    goto :end
)

echo.
echo 檢查必要檔案...
if exist docker-compose.yml (
    echo ✅ docker-compose.yml 存在
) else (
    echo ❌ docker-compose.yml 不存在
)

if exist .env.example (
    echo ✅ .env.example 存在
) else (
    echo ❌ .env.example 不存在
)

echo.
echo 🎯 基本檢查完成！
echo.
echo 如果所有檢查都通過，可以執行:
echo   docker-compose up -d
echo.

:end
pause