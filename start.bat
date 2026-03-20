@echo off
echo ============================================
echo   "Should I Be Trading?" Dashboard
echo ============================================
echo.

if not exist .env (
    echo ERROR: .env file not found!
    echo Please copy .env.example to .env and add your API keys.
    echo.
    pause
    exit /b 1
)

echo Starting services...
docker-compose up -d --build

echo Waiting for services to start...
timeout /t 8 /nobreak >nul

echo Opening dashboard in browser...
start http://localhost:3000

echo.
echo Dashboard is running at http://localhost:3000
echo.
echo To stop: press any key or run "docker-compose down"
pause >nul
docker-compose down
