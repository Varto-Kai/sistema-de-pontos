@echo off
setlocal
cd /d "%~dp0.."
echo ========================================================
echo   Inicializando Kairós - Ambiente de Producao Docker
echo ========================================================

python scripts\ensure_secret_key.py
if %ERRORLEVEL% NEQ 0 (
    echo [ERRO] Falha ao verificar/gerar KAIROS_SECRET_KEY no .env.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo Subindo conteineres com Docker Compose...
docker compose up -d --build
if %ERRORLEVEL% NEQ 0 (
    echo [ERRO] Falha ao executar docker compose.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo ========================================================
echo   Kairós iniciado com sucesso!
echo   Frontend: http://localhost:3000
echo   API Docs: http://localhost:8000/docs
echo ========================================================
pause
