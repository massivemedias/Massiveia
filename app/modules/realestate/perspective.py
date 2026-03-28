"""
Massive IA - Correction de perspective
Redresse les lignes verticales (et optionnellement horizontales)
pour la photographie immobiliere.

Methode : detection de lignes via LSD (Line Segment Detector),
clustering des angles, puis correction par homographie.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger


def _detect_lines(gray: np.ndarray) -> np.ndarray | None:
    """Detecte les segments de ligne via LSD (Line Segment Detector).

    Returns:
        Array Nx1x4 (x1,y1,x2,y2) ou None si aucune ligne.
    """
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    lines, widths, precs, nfas = lsd.detect(gray)
    if lines is None or len(lines) == 0:
        return None
    return lines


def _filter_vertical_lines(
    lines: np.ndarray,
    angle_threshold: float = 15.0,
    min_length: float = 50.0,
) -> list[tuple[float, float]]:
    """Filtre les lignes quasi-verticales et retourne leurs angles.

    Args:
        lines: Segments LSD (Nx1x4).
        angle_threshold: Tolerance en degres autour de 90° (vertical).
        min_length: Longueur minimale en pixels pour considerer une ligne.

    Returns:
        Liste de (angle_en_degres, longueur) pour les lignes verticales.
    """
    verticals = []

    for line in lines:
        x1, y1, x2, y2 = line[0]
        dx = x2 - x1
        dy = y2 - y1
        length = np.sqrt(dx * dx + dy * dy)

        if length < min_length:
            continue

        # Angle par rapport a l'horizontale (en degres)
        angle = np.degrees(np.arctan2(dy, dx))

        # Normaliser : les verticales sont proches de ±90°
        deviation_from_vertical = abs(abs(angle) - 90.0)

        if deviation_from_vertical <= angle_threshold:
            verticals.append((angle, length))

    return verticals


def _estimate_vertical_vanishing_angle(
    verticals: list[tuple[float, float]],
) -> float:
    """Estime l'angle de correction a partir des lignes verticales.

    Utilise une moyenne ponderee par la longueur des lignes pour etre
    plus robuste (les longues lignes comme les murs/cadres de portes
    comptent plus que les petits details).

    Returns:
        Angle de deviation moyen par rapport a la verticale pure (en degres).
        Positif = penche a droite, negatif = penche a gauche.
    """
    if not verticals:
        return 0.0

    total_weight = 0.0
    weighted_sum = 0.0

    for angle, length in verticals:
        # Deviation par rapport a la verticale pure (90° ou -90°)
        if angle > 0:
            deviation = angle - 90.0
        else:
            deviation = angle + 90.0

        weighted_sum += deviation * length
        total_weight += length

    if total_weight == 0:
        return 0.0

    return weighted_sum / total_weight


def correct_perspective(
    image: np.ndarray,
    max_correction: float | None = None,
) -> np.ndarray:
    """Redresse les lignes verticales d'une photo immobiliere.

    Detecte les lignes verticales (murs, cadres de portes, fenetres),
    estime l'inclinaison globale, et applique une transformation
    perspective pour les redresser.

    Args:
        image: Image BGR uint8.
        max_correction: Angle max de correction en degres (defaut: config).

    Returns:
        Image corrigee BGR uint8.
    """
    if max_correction is None:
        settings = get_settings()
        max_correction = settings.realestate.perspective.max_correction_degrees

    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # --- Detection des lignes ---
    lines = _detect_lines(gray)
    if lines is None:
        logger.warning("Aucune ligne detectee, pas de correction perspective")
        return image

    # --- Filtrer les verticales ---
    verticals = _filter_vertical_lines(lines)
    if len(verticals) < 3:
        logger.warning(
            "Trop peu de lignes verticales ({}) pour une correction fiable",
            len(verticals),
        )
        return image

    # --- Estimer l'angle de correction ---
    deviation = _estimate_vertical_vanishing_angle(verticals)

    if abs(deviation) < 0.3:
        logger.info("Deviation negligeable ({:.2f}°), pas de correction", deviation)
        return image

    # Limiter la correction
    correction = np.clip(deviation, -max_correction, max_correction)
    logger.info(
        "Perspective | deviation={:.2f}° | correction={:.2f}° | lignes={}",
        deviation, correction, len(verticals),
    )

    # --- Appliquer la correction via transformation perspective ---
    # On simule un redressement en deformant les coins superieurs
    # proportionnellement a l'angle de deviation
    shift = np.tan(np.radians(correction)) * h / 2

    # Points source (coins de l'image)
    src = np.float32([
        [0, 0],
        [w, 0],
        [w, h],
        [0, h],
    ])

    # Points destination (coins decales pour redresser)
    dst = np.float32([
        [0 + shift, 0],
        [w - shift, 0],
        [w + shift, h],
        [0 - shift, h],
    ])

    matrix = cv2.getPerspectiveTransform(src, dst)
    corrected = cv2.warpPerspective(
        image,
        matrix,
        (w, h),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REFLECT_101,
    )

    # --- Crop pour enlever les bords noirs ---
    abs_shift = abs(shift)
    if abs_shift > 1:
        margin = int(abs_shift) + 1
        corrected = corrected[:, margin:w - margin]
        # Re-resize a la taille originale pour garder les proportions
        corrected = cv2.resize(corrected, (w, h), interpolation=cv2.INTER_LANCZOS4)

    logger.info("Perspective corrigee | shift={:.1f}px", shift)
    return corrected
