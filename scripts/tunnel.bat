@echo off
REM ============================================================
REM  Massive IA - Lancement du Cloudflare Tunnel
REM
REM  Prerequis :
REM   1. winget install Cloudflare.cloudflared
REM   2. cloudflared tunnel login
REM   3. cloudflared tunnel create massive-ia
REM   4. Editer config/cloudflared.yml avec ton tunnel ID
REM   5. Ajouter les CNAME dans le dashboard Cloudflare DNS
REM ============================================================

echo.
echo ========================================
echo   MASSIVE IA - Cloudflare Tunnel
echo ========================================
echo.

cloudflared --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] cloudflared non trouve.
    echo Installe-le : winget install Cloudflare.cloudflared
    pause
    exit /b 1
)
echo [OK] cloudflared detecte

echo.
echo Lancement du tunnel...
echo   api.massivemedias.com   -> http://localhost:8000
echo   lens.massivemedias.com  -> http://localhost:8000/dashboard
echo.

cd /d "%~dp0\.."
cloudflared tunnel --config config\cloudflared.yml run massive-ia-cli
