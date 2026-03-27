#!/bin/bash
# ============================================================
#  Massive IA - Script d'installation Linux/WSL
#  Prerequis : Python 3.10.x, NVIDIA Driver >= 525
# ============================================================

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo "========================================"
echo "  MASSIVE IA - Installation"
echo "========================================"
echo ""

# --- Verification Python ---
PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '3\.10\.\d+' || true)
if [ -z "$PYTHON_VERSION" ]; then
    echo -e "${RED}[ERREUR]${NC} Python 3.10.x requis."
    python3 --version 2>&1 || echo "Python3 non trouve"
    exit 1
fi
echo -e "${GREEN}[OK]${NC} Python $PYTHON_VERSION detecte"

# --- Verification NVIDIA ---
if ! command -v nvidia-smi &> /dev/null; then
    echo -e "${RED}[ERREUR]${NC} nvidia-smi non trouve. Installe les drivers NVIDIA."
    exit 1
fi
echo -e "${GREEN}[OK]${NC} Driver NVIDIA detecte"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
echo ""

# --- Navigation vers la racine du projet ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

# --- Creation du venv ---
if [ -d "venv" ]; then
    echo -e "${YELLOW}[INFO]${NC} venv existant detecte, suppression..."
    rm -rf venv
fi

echo "[1/4] Creation de l'environnement virtuel..."
python3 -m venv venv
source venv/bin/activate

echo "[2/4] Mise a jour de pip..."
pip install --upgrade pip setuptools wheel

echo "[3/4] Installation PyTorch 2.11+ avec CUDA 12.4..."
echo "       (Telechargement ~2.5 Go, patience...)"
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

echo "[4/4] Installation des dependances Massive IA..."
pip install -r requirements.txt

# --- Verification ---
echo ""
echo "========================================"
echo "  VERIFICATION"
echo "========================================"
python3 -c "
import torch
print(f'PyTorch: {torch.__version__}')
print(f'CUDA disponible: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU: {torch.cuda.get_device_name(0)}')
    print(f'VRAM: {torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f} Go')
"
python3 -c "import fastapi; print(f'FastAPI: {fastapi.__version__}')"
python3 -c "import gradio; print(f'Gradio: {gradio.__version__}')"
python3 -c "import cv2; print(f'OpenCV: {cv2.__version__}')"

# --- Creation .env ---
if [ ! -f ".env" ]; then
    echo ""
    echo -e "${YELLOW}[INFO]${NC} Creation du fichier .env depuis .env.example..."
    cp .env.example .env
    echo -e "${YELLOW}[ACTION]${NC} Edite le fichier .env avec tes parametres."
fi

echo ""
echo "========================================"
echo "  INSTALLATION TERMINEE"
echo "========================================"
echo ""
echo "Prochaines etapes :"
echo "  1. Edite le fichier .env"
echo "  2. Installe ComfyUI separement (voir docs)"
echo "  3. Lance : source venv/bin/activate && python -m app.main"
echo ""
