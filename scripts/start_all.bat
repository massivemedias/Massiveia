@echo off
REM ============================================================
REM  MASSIVE IA - Tout lancer en UN clic
REM  Double-clique ce fichier et c'est parti.
REM ============================================================

cd /d "%~dp0\.."

echo.
echo   MASSIVE IA - Demarrage complet
echo.

REM --- Tuer les anciens process ---
taskkill /F /IM cloudflared.exe >nul 2>&1
taskkill /F /IM ollama.exe >nul 2>&1

REM --- Ollama (CPU-only, arriere-plan) ---
set OLLAMA_NUM_GPU=0
set OLLAMA_MAX_LOADED_MODELS=1
start /B "" ollama serve >nul 2>&1
echo [OK] Ollama demarre

REM --- Cloudflare Tunnel (arriere-plan) ---
start /B "" "%~dp0cloudflared.exe" tunnel run massive-ia-cli >nul 2>&1
echo [OK] Tunnel Cloudflare demarre

REM --- Attendre 3 sec ---
timeout /t 3 /nobreak >nul

REM --- FastAPI (premier plan) ---
echo [OK] Lancement FastAPI + Dashboard...
echo.
echo   Local  : http://localhost:8000/dashboard
echo   Distant: https://lens.massivemedias.com/dashboard
echo   API    : https://api.massivemedias.com/api/v1
echo.
echo   Ctrl+C pour tout arreter.
echo.

call venv\Scripts\activate.bat
python -m app.main
