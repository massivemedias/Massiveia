"""
Massive IA - Detection de contours pour stickers
Extrait le contour alpha d'une image PNG transparente.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.logger import logger


def extract_alpha_contour(
    image_rgba: np.ndarray,
    simplify_epsilon: float = 1.0,
) -> list[np.ndarray]:
    """Extrait les contours depuis le canal alpha d'une image RGBA.

    Args:
        image_rgba: Image RGBA uint8 (4 canaux, fond transparent).
        simplify_epsilon: Facteur de simplification Douglas-Peucker.
                         0 = pas de simplification, plus haut = plus lisse.

    Returns:
        Liste de contours (arrays Nx1x2 de points).
    """
    if image_rgba.shape[2] != 4:
        raise ValueError("L'image doit etre RGBA (4 canaux)")

    alpha = image_rgba[:, :, 3]

    # Binariser le canal alpha
    _, binary = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)

    # Nettoyer : fermer les petits trous, lisser les bords
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)

    # Trouver les contours externes uniquement
    contours, _ = cv2.findContours(
        binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    if not contours:
        logger.warning("Aucun contour detecte dans l'image")
        return []

    # Simplifier si demande
    if simplify_epsilon > 0:
        contours = [
            cv2.approxPolyDP(c, simplify_epsilon, closed=True)
            for c in contours
        ]

    # Trier par aire decroissante (le plus grand contour en premier)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    total_area = image_rgba.shape[0] * image_rgba.shape[1]
    main_area = cv2.contourArea(contours[0]) if contours else 0
    logger.info(
        "Contours detectes | count={} | principale={:.1f}% de l'image",
        len(contours),
        main_area / total_area * 100,
    )

    return contours


def contour_to_mask(
    contours: list[np.ndarray],
    shape: tuple[int, int],
) -> np.ndarray:
    """Convertit des contours en masque binaire.

    Args:
        contours: Liste de contours OpenCV.
        shape: (height, width) du masque a creer.

    Returns:
        Masque uint8 (255 = interieur, 0 = exterieur).
    """
    mask = np.zeros(shape, dtype=np.uint8)
    cv2.drawContours(mask, contours, -1, 255, thickness=cv2.FILLED)
    return mask
