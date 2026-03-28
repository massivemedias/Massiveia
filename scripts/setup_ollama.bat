@echo off
REM ============================================================
REM  Massive IA - Installation et configuration Ollama (CPU-only)
REM
REM  OBJECTIF : Forcer Mistral 7B sur CPU/RAM (64 Go) pour
REM  sanctuariser les 12 Go VRAM de la RTX 3080 pour ComfyUI.
REM ============================================================

echo.
echo ========================================
echo   MASSIVE IA - Setup Ollama (CPU-only)
echo ========================================
echo.

REM --- Verification Ollama ---
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] Ollama non trouve. Lancement de l'installation...
    echo.
    echo Telecharge Ollama depuis : https://ollama.com/download/windows
    echo Puis relance ce script.
    echo.
    echo Ou installe via winget :
    echo   winget install Ollama.Ollama
    echo.
    pause
    exit /b 1
)
echo [OK] Ollama detecte
ollama --version

REM ============================================================
REM  CONFIGURATION CRITIQUE : FORCER CPU-ONLY
REM ============================================================
REM
REM  OLLAMA_NUM_GPU=0 : dit a Ollama de ne charger AUCUNE couche
REM  du modele sur le GPU. Tout passe par le CPU + RAM systeme.
REM
REM  Avec un i9 + 64 Go RAM, Mistral 7B Q4_K_M (~4.4 Go)
REM  tourne confortablement a ~15-25 tokens/sec en CPU.
REM  C'est suffisant pour du chat interactif.
REM
REM  OLLAMA_MAX_LOADED_MODELS=1 : garde un seul modele en RAM
REM  pour eviter de gonfler la consommation memoire.
REM ============================================================

echo.
echo [1/3] Configuration des variables d'environnement...

REM Variables pour la session courante
set OLLAMA_NUM_GPU=0
set OLLAMA_MAX_LOADED_MODELS=1

REM Variables persistantes (niveau utilisateur)
setx OLLAMA_NUM_GPU 0
setx OLLAMA_MAX_LOADED_MODELS 1

echo [OK] OLLAMA_NUM_GPU=0 (CPU-only, VRAM sanctuarisee)
echo [OK] OLLAMA_MAX_LOADED_MODELS=1

REM --- Telecharger Mistral 7B quantifie ---
echo.
echo [2/3] Telechargement de Mistral 7B (Q4_K_M ~4.4 Go)...
echo       Premiere execution = telechargement, patience...
ollama pull mistral:7b-instruct-q4_K_M
if errorlevel 1 (
    echo [ERREUR] Echec telechargement Mistral
    echo Verifie ta connexion internet.
    pause
    exit /b 1
)
echo [OK] Mistral 7B Q4_K_M telecharge

REM --- Verification ---
echo.
echo [3/3] Verification...
echo.
echo ========================================
echo   MODELES INSTALLES
echo ========================================
ollama list

echo.
echo ========================================
echo   TEST RAPIDE (CPU-only)
echo ========================================
echo Envoi d'un prompt test...
echo.

REM Test rapide pour verifier que ca marche
ollama run mistral:7b-instruct-q4_K_M "Reponds en une phrase : quel est ton nom et sur quoi tournes-tu ?" --verbose

echo.
echo ========================================
echo   SETUP OLLAMA TERMINE
echo ========================================
echo.
echo Configuration :
echo   - Modele   : mistral:7b-instruct-q4_K_M (~4.4 Go RAM)
echo   - GPU      : DESACTIVE (OLLAMA_NUM_GPU=0)
echo   - RAM      : ~5-6 Go utilises (sur 64 Go disponibles)
echo   - VRAM     : 0 Go (12 Go libres pour ComfyUI)
echo   - Vitesse  : ~15-25 tokens/sec (i9 CPU)
echo.
echo Pour lancer Ollama en arriere-plan :
echo   ollama serve
echo.
echo L'endpoint FastAPI /api/v1/chat est pret a l'utiliser.
echo.
pause
