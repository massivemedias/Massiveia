"""
Massive IA - Generation du Stroke (fond perdu) pour stickers
Cree un contour elargi autour du design pour la decoupe.

Le stroke sert de "bleed" (fond perdu) pour que la decoupe
du sticker ne coupe pas dans le design.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger


def generate_stroke(
    image_rgba: np.ndarray,
    stroke_px: int | None = None,
    stroke_color: tuple[int, int, int, int] = (255, 255, 255, 255),
) -> np.ndarray:
    """Genere un stroke (fond perdu) autour du design PNG transparent.

    Dilate le canal alpha pour creer une bordure uniforme autour du sujet,
    puis compose le design original par-dessus.

    Args:
        image_rgba: Image RGBA uint8 (design sur fond transparent).
        stroke_px: Epaisseur du stroke en pixels.
                   Si None, calcule depuis la config (3mm a 300dpi).
        stroke_color: Couleur RGBA du stroke (defaut: blanc opaque).

    Returns:
        Image RGBA avec le stroke ajoute.
    """
    if image_rgba.shape[2] != 4:
        raise ValueError("L'image doit etre RGBA (4 canaux)")

    if stroke_px is None:
        settings = get_settings()
        stroke_px = settings.stickers.stroke_px  # 3mm @ 300dpi = ~35px

    h, w = image_rgba.shape[:2]
    alpha = image_rgba[:, :, 3]

    # --- Creer le masque du stroke ---
    # Binariser l'alpha
    _, binary = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)

    # Dilater pour creer le fond perdu
    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (stroke_px * 2 + 1, stroke_px * 2 + 1)
    )
    dilated = cv2.dilate(binary, kernel, iterations=1)

    # Le stroke = zone dilatee MOINS le design original
    stroke_mask = cv2.subtract(dilated, binary)

    # --- Composer l'image finale ---
    # Canvas RGBA transparent
    result = np.zeros((h, w, 4), dtype=np.uint8)

    # Peindre le stroke
    result[stroke_mask > 0] = stroke_color

    # Peindre aussi le "remplissage" sous le design (fond du stroke)
    result[dilated > 0, :3] = np.where(
        result[dilated > 0, :3] == 0,
        stroke_color[:3],
        result[dilated > 0, :3],
    )
    result[dilated > 0, 3] = stroke_color[3]

    # Superposer le design original (alpha compositing)
    alpha_float = alpha.astype(np.float32) / 255.0
    for c in range(3):
        result[:, :, c] = (
            image_rgba[:, :, c].astype(np.float32) * alpha_float
            + result[:, :, c].astype(np.float32) * (1.0 - alpha_float)
        ).astype(np.uint8)
    result[:, :, 3] = np.maximum(result[:, :, 3], alpha)

    logger.info(
        "Stroke genere | epaisseur={}px ({:.1f}mm @ 300dpi) | couleur={}",
        stroke_px,
        stroke_px * 25.4 / 300,
        stroke_color[:3],
    )

    return result


def generate_die_cut_path(
    image_rgba: np.ndarray,
    offset_px: int | None = None,
) -> list[np.ndarray]:
    """Genere le chemin de decoupe (die-cut line) pour le sticker.

    Le chemin suit le contour du stroke (pas du design) pour
    que la decoupe soit a l'exterieur du fond perdu.

    Args:
        image_rgba: Image RGBA avec stroke deja applique.
        offset_px: Offset supplementaire par rapport au bord alpha.

    Returns:
        Liste de contours representant le chemin de decoupe.
    """
    if offset_px is None:
        offset_px = 2  # 2px de marge de securite

    alpha = image_rgba[:, :, 3]
    _, binary = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)

    if offset_px > 0:
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (offset_px * 2 + 1, offset_px * 2 + 1)
        )
        binary = cv2.dilate(binary, kernel, iterations=1)

    contours, _ = cv2.findContours(
        binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    # Lisser les contours pour une decoupe propre
    smoothed = [
        cv2.approxPolyDP(c, epsilon=2.0, closed=True) for c in contours
    ]

    logger.info("Die-cut path genere | {} contours | offset={}px", len(smoothed), offset_px)
    return smoothed
