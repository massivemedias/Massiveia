"""
Massive IA - Point d'entree principal
Lance FastAPI + Gradio, verifie la connexion ComfyUI.

Usage :
    python -m app.main
    uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logger import setup_logging, logger
from app.core.comfyui_client import ComfyUIClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gere le cycle de vie de l'application."""
    setup_logging()
    settings = get_settings()

    logger.info("=" * 60)
    logger.info("MASSIVE IA - Demarrage")
    logger.info("=" * 60)
    logger.info("FastAPI sur {}:{}", settings.fastapi.host, settings.fastapi.port)
    logger.info("ComfyUI attendu sur {}", settings.comfyui.base_url)
    logger.info("Ollama attendu sur {}", settings.ollama.base_url)

    # Verification ComfyUI
    async with ComfyUIClient() as client:
        if await client.health_check():
            logger.info("ComfyUI connecte et operationnel")
        else:
            logger.warning(
                "ComfyUI non disponible sur {} - "
                "les fonctions IA seront desactivees jusqu'a reconnexion",
                settings.comfyui.base_url,
            )

    # Verification Ollama
    import httpx
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(f"{settings.ollama.base_url}/api/tags")
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                logger.info("Ollama connecte | modeles={}", models)
            else:
                logger.warning("Ollama repond mais statut {}", resp.status_code)
    except (httpx.ConnectError, httpx.TimeoutException):
        logger.warning(
            "Ollama non disponible sur {} - l'endpoint /api/chat sera inactif",
            settings.ollama.base_url,
        )

    yield

    logger.info("MASSIVE IA - Arret")


# --- Application FastAPI ---
app = FastAPI(
    title="Massive IA",
    description="Serveur de production IA - Immobilier & Stickers/Prints",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS pour le site MassiveMedias
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://massivemedias.com",
        "https://www.massivemedias.com",
        "https://lens.massivemedias.com",
        "https://api.massivemedias.com",
        "http://localhost:3000",  # Dev local
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    """Endpoint de sante pour monitoring / Cloudflare."""
    settings = get_settings()
    async with ComfyUIClient() as client:
        comfyui_ok = await client.health_check()
    # Check Ollama
    import httpx
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            ollama_resp = await http.get(f"{settings.ollama.base_url}/api/tags")
            ollama_ok = ollama_resp.status_code == 200
    except (httpx.ConnectError, httpx.TimeoutException):
        ollama_ok = False

    return {
        "status": "ok",
        "comfyui": "connected" if comfyui_ok else "disconnected",
        "ollama": "connected" if ollama_ok else "disconnected",
        "version": "0.1.0",
    }


# --- Routes API (Stickers, Prints, Chat) ---
from app.api.routes import router as api_router
app.include_router(api_router, prefix="/api/v1")

# --- Montage Gradio (Dashboard multi-onglets) ---
import gradio as gr
from app.ui.gradio_app import create_gradio_app

_settings = get_settings()
gradio_app = create_gradio_app()
gradio_app.auth = (_settings.gradio.auth_user, _settings.gradio.auth_pass)
gradio_app.auth_message = "Massive IA - Connexion requise"
app = gr.mount_gradio_app(app, gradio_app, path="/dashboard")


if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.fastapi.host,
        port=settings.fastapi.port,
        workers=settings.fastapi.workers,
        log_level=settings.log_level.lower(),
        reload=False,  # Pas de reload en prod
    )
