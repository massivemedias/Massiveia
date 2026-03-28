"""
Massive IA - Logging centralise via Loguru
Rotation quotidienne, format structure, niveaux configurables.
"""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from app.core.config import BASE_DIR, get_settings


# Supprimer le handler par defaut de loguru
logger.remove()

_LOG_DIR = BASE_DIR / "logs"
_LOG_DIR.mkdir(exist_ok=True)

_LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    "<level>{message}</level>"
)

_LOG_FORMAT_FILE = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
    "{level: <8} | "
    "{name}:{function}:{line} | "
    "{message}"
)


def setup_logging() -> None:
    """Configure le logging pour toute l'application.

    Appeler une seule fois au demarrage (dans app/main.py).

    Usage :
        from app.core.logger import setup_logging, logger
        setup_logging()
        logger.info("Massive IA demarre")
    """
    settings = get_settings()

    # Console - colore
    logger.add(
        sys.stderr,
        format=_LOG_FORMAT,
        level=settings.log_level,
        colorize=True,
        backtrace=True,
        diagnose=True,
    )

    # Fichier principal - rotation quotidienne, 30 jours de retention
    logger.add(
        _LOG_DIR / "massive-ia.log",
        format=_LOG_FORMAT_FILE,
        level=settings.log_level,
        rotation="00:00",     # Nouvelle rotation a minuit
        retention="30 days",
        compression="gz",
        encoding="utf-8",
        enqueue=True,         # Thread-safe pour FastAPI async
    )

    # Fichier erreurs separé - pour debug rapide
    logger.add(
        _LOG_DIR / "errors.log",
        format=_LOG_FORMAT_FILE,
        level="ERROR",
        rotation="1 week",
        retention="90 days",
        compression="gz",
        encoding="utf-8",
        enqueue=True,
    )

    # Log specifique ComfyUI - pour tracer les appels API
    logger.add(
        _LOG_DIR / "comfyui.log",
        format=_LOG_FORMAT_FILE,
        level="DEBUG",
        rotation="1 day",
        retention="7 days",
        compression="gz",
        filter=lambda record: "comfyui" in record["name"].lower(),
        encoding="utf-8",
        enqueue=True,
    )

    logger.info(
        "Logging configure | level={} | logs_dir={}",
        settings.log_level,
        _LOG_DIR,
    )


# Re-export logger pour usage direct
__all__ = ["logger", "setup_logging"]
