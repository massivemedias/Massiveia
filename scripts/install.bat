@echo off
REM ============================================================
REM  Massive IA - Script d'installation Windows
REM  Prerequis : Python 3.10.x installe et dans le PATH
REM  Prerequis : NVIDIA Driver >= 525 (pour CUDA 12.x)
REM ============================================================

echo.
echo ========================================
echo   MASSIVE IA - Installation
echo ========================================
echo.

REM --- Verification Python ---
python --version 2>nul | findstr /R "3\.10\." >nul
if errorlevel 1 (
    echo [ERREUR] Python 3.10.x requis. Version detectee :
    python --version 2>nul || echo Python non trouve dans le PATH
    echo Telecharge Python 3.10 depuis https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python 3.10 detecte

REM --- Verification NVIDIA Driver ---
nvidia-smi >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] nvidia-smi non trouve. Installe les drivers NVIDIA.
    pause
    exit /b 1
)
echo [OK] Driver NVIDIA detecte
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
echo.

REM --- Creation du venv ---
cd /d "%~dp0\.."
if exist venv (
    echo [INFO] venv existant detecte, suppression...
    rmdir /s /q venv
)

echo [1/4] Creation de l'environnement virtuel...
python -m venv venv
if errorlevel 1 (
    echo [ERREUR] Echec creation venv
    pause
    exit /b 1
)

REM --- Activation ---
call venv\Scripts\activate.bat

REM --- Upgrade pip ---
echo [2/4] Mise a jour de pip...
python -m pip install --upgrade pip setuptools wheel

REM --- Installation PyTorch avec CUDA 12.4 ---
echo [3/4] Installation PyTorch 2.11+ avec CUDA 12.4...
echo       (Telechargement ~2.5 Go, patience...)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
if errorlevel 1 (
    echo [ERREUR] Echec installation PyTorch
    pause
    exit /b 1
)

REM --- Installation des dependances projet ---
echo [4/4] Installation des dependances Massive IA...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERREUR] Echec installation requirements
    pause
    exit /b 1
)

REM --- Verification CUDA ---
echo.
echo ========================================
echo   VERIFICATION
echo ========================================
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA disponible: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"AUCUN\"}'); print(f'VRAM: {torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f} Go' if torch.cuda.is_available() else '')"

python -c "import fastapi; print(f'FastAPI: {fastapi.__version__}')"
python -c "import gradio; print(f'Gradio: {gradio.__version__}')"
python -c "import cv2; print(f'OpenCV: {cv2.__version__}')"

REM --- Verification Ollama ---
echo.
echo ========================================
echo   OLLAMA (LLM local)
echo ========================================
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] Ollama non detecte.
    echo        Installe-le : winget install Ollama.Ollama
    echo        Ou telecharge depuis https://ollama.com/download/windows
    echo        Puis lance scripts\setup_ollama.bat
) else (
    echo [OK] Ollama detecte
    ollama --version
    echo.
    echo Configuration CPU-only pour sanctuariser la VRAM...
    setx OLLAMA_NUM_GPU 0 >nul 2>&1
    setx OLLAMA_MAX_LOADED_MODELS 1 >nul 2>&1
    echo [OK] OLLAMA_NUM_GPU=0 (CPU-only)
    echo.
    echo Telechargement du modele Mistral 7B...
    ollama pull mistral:7b-instruct-q4_K_M
)

REM --- Creation du .env ---
if not exist .env (
    echo.
    echo [INFO] Creation du fichier .env depuis .env.example...
    copy .env.example .env
    echo [ACTION] Edite le fichier .env avec tes parametres avant de lancer le serveur.
)

REM --- Creation des dossiers data ---
if not exist data\uploads mkdir data\uploads
if not exist data\temp mkdir data\temp
if not exist data\outputs\realestate mkdir data\outputs\realestate
if not exist data\outputs\stickers mkdir data\outputs\stickers
if not exist data\outputs\prints mkdir data\outputs\prints
if not exist logs mkdir logs
echo [OK] Dossiers data/ et logs/ crees

echo.
echo ========================================
echo   INSTALLATION TERMINEE
echo ========================================
echo.
echo Prochaines etapes :
echo   1. Edite le fichier .env (COMFYUI_PATH, API_SECRET_KEY)
echo   2. Installe ComfyUI separement (voir docs)
echo   3. Lance tout : scripts\start.bat
echo.
echo Ou lance les services un par un :
echo   ollama serve
echo   python -m app.main
echo.
pause
