@echo off
REM ============================================================
REM  Massive IA - Lancement de tous les services
REM
REM  Lance dans l'ordre :
REM   1. Ollama (CPU-only, arriere-plan)
REM   2. ComfyUI (GPU, arriere-plan)
REM   3. FastAPI + Gradio (premier plan)
REM
REM  Ctrl+C pour tout arreter.
REM ============================================================

echo.
echo ========================================
echo   MASSIVE IA - Demarrage
echo ========================================
echo.

REM --- Verification du venv ---
cd /d "%~dp0\.."
if not exist venv\Scripts\activate.bat (
    echo [ERREUR] venv introuvable. Lance scripts\install.bat d'abord.
    pause
    exit /b 1
)

REM --- Variables CPU-only pour Ollama ---
set OLLAMA_NUM_GPU=0
set OLLAMA_MAX_LOADED_MODELS=1

REM --- 1. Lancer Ollama ---
echo [1/3] Demarrage Ollama (CPU-only)...
tasklist /FI "IMAGENAME eq ollama.exe" | findstr /I "ollama.exe" >nul
if errorlevel 1 (
    start "Ollama" /MIN cmd /c "ollama serve"
    timeout /t 3 /nobreak >nul
    echo [OK] Ollama demarre en arriere-plan
) else (
    echo [OK] Ollama deja en cours d'execution
)

REM --- 2. Lancer ComfyUI ---
echo [2/3] Demarrage ComfyUI...

REM ============================================================
REM  IMPORTANT : Ajuste ce chemin vers TON installation ComfyUI
REM  Exemple : set COMFYUI_DIR=C:\ComfyUI
REM ============================================================
set COMFYUI_DIR=%COMFYUI_PATH%

if "%COMFYUI_DIR%"=="" (
    echo [WARN] COMFYUI_PATH non defini dans .env
    echo        ComfyUI ne sera pas lance automatiquement.
    echo        Lance-le manuellement ou definis COMFYUI_PATH.
) else (
    if exist "%COMFYUI_DIR%\main.py" (
        start "ComfyUI" /MIN cmd /c "cd /d %COMFYUI_DIR% && python main.py --listen 127.0.0.1 --port 8188"
        timeout /t 5 /nobreak >nul
        echo [OK] ComfyUI demarre en arriere-plan
    ) else (
        echo [WARN] ComfyUI non trouve dans %COMFYUI_DIR%
        echo        Lance-le manuellement.
    )
)

REM --- 3. Lancer FastAPI + Gradio ---
echo [3/3] Demarrage FastAPI + Dashboard Gradio...
echo.
echo ========================================
echo   Services locaux :
echo     Dashboard : http://localhost:8000/dashboard
echo     API       : http://localhost:8000/api/v1
echo     Health    : http://localhost:8000/health
echo     ComfyUI   : http://localhost:8188
echo     Ollama    : http://localhost:11434
echo.
echo   Pour l'acces distant (Cloudflare Tunnel) :
echo     Lance scripts\tunnel.bat dans un autre terminal
echo     -> api.massivemedias.com
echo     -> lens.massivemedias.com
echo ========================================
echo.

call venv\Scripts\activate.bat
python -m app.main
