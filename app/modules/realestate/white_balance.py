"""
Massive IA - Ajustement de la balance des blancs
Algorithmes purement CPU : Grey World, Max White, Learning-Based (OpenCV xphoto).
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger


def _grey_world(image: np.ndarray) -> np.ndarray:
    """Balance des blancs Grey World.

    Hypothese : la moyenne de chaque canal devrait etre grise (neutre).
    On ramene chaque canal vers la luminance moyenne globale.
    """
    b, g, r = cv2.split(image.astype(np.float32))

    avg_b, avg_g, avg_r = b.mean(), g.mean(), r.mean()
    avg_gray = (avg_b + avg_g + avg_r) / 3.0

    scale_b = avg_gray / avg_b if avg_b > 0 else 1.0
    scale_g = avg_gray / avg_g if avg_g > 0 else 1.0
    scale_r = avg_gray / avg_r if avg_r > 0 else 1.0

    b = np.clip(b * scale_b, 0, 255)
    g = np.clip(g * scale_g, 0, 255)
    r = np.clip(r * scale_r, 0, 255)

    result = cv2.merge([b, g, r]).astype(np.uint8)
    logger.debug(
        "Grey World | scales=(B={:.3f}, G={:.3f}, R={:.3f})",
        scale_b, scale_g, scale_r,
    )
    return result


def _max_white(image: np.ndarray) -> np.ndarray:
    """Balance des blancs Max White.

    Hypothese : le pixel le plus brillant de la scene devrait etre blanc.
    """
    b, g, r = cv2.split(image.astype(np.float32))

    max_b, max_g, max_r = b.max(), g.max(), r.max()

    scale_b = 255.0 / max_b if max_b > 0 else 1.0
    scale_g = 255.0 / max_g if max_g > 0 else 1.0
    scale_r = 255.0 / max_r if max_r > 0 else 1.0

    b = np.clip(b * scale_b, 0, 255)
    g = np.clip(g * scale_g, 0, 255)
    r = np.clip(r * scale_r, 0, 255)

    result = cv2.merge([b, g, r]).astype(np.uint8)
    logger.debug(
        "Max White | scales=(B={:.3f}, G={:.3f}, R={:.3f})",
        scale_b, scale_g, scale_r,
    )
    return result


def _learning_based(image: np.ndarray) -> np.ndarray:
    """Balance des blancs via le modele appris d'OpenCV (xphoto).

    Utilise un modele pre-entraine pour estimer l'illuminant.
    Necessite opencv-contrib-python.
    """
    wb = cv2.xphoto.createLearningBasedWB()
    result = wb.balanceWhite(image)
    logger.debug("Learning-Based WB applique")
    return result


_ALGORITHMS = {
    "grey_world": _grey_world,
    "max_white": _max_white,
    "learning_based": _learning_based,
}


def correct_white_balance(
    image: np.ndarray,
    algorithm: str | None = None,
) -> np.ndarray:
    """Corrige la balance des blancs de l'image.

    Args:
        image: Image BGR uint8.
        algorithm: "grey_world", "max_white" ou "learning_based".
                   Si None, utilise la valeur de la config.

    Returns:
        Image BGR uint8 corrigee.
    """
    if algorithm is None:
        settings = get_settings()
        algorithm = settings.realestate.white_balance.algorithm

    func = _ALGORITHMS.get(algorithm)
    if func is None:
        raise ValueError(
            f"Algorithme WB inconnu : '{algorithm}'. "
            f"Choix : {list(_ALGORITHMS.keys())}"
        )

    logger.info("White Balance | algo={}", algorithm)
    return func(image)
