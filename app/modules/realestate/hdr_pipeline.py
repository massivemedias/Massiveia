"""
Massive IA - Pipeline HDR (fusion Mertens)
Aligne et fusionne 3 a 5 brackets d'exposition en une seule image HDR.

Algorithme : Exposure Fusion de Mertens (pas de tonemapping, resultat naturel).
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger


def load_brackets(paths: list[Path]) -> list[np.ndarray]:
    """Charge les images bracket depuis le disque.

    Args:
        paths: Liste de 3 a 5 chemins d'images.

    Returns:
        Liste d'images BGR (OpenCV).

    Raises:
        ValueError: Si moins de 3 ou plus de 5 images.
    """
    if not 3 <= len(paths) <= 5:
        raise ValueError(f"Il faut 3 a 5 brackets, recu {len(paths)}")

    images = []
    for p in paths:
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"Impossible de lire l'image : {p}")
        images.append(img)
        logger.debug("Bracket charge | {} | {}x{}", p.name, img.shape[1], img.shape[0])

    return images


def align_brackets(images: list[np.ndarray]) -> list[np.ndarray]:
    """Aligne les brackets par rapport a l'image mediane (MTB).

    OpenCV AlignMTB utilise les Median Threshold Bitmaps pour un
    alignement robuste sans info d'exposition.

    Args:
        images: Liste d'images BGR de meme dimension.

    Returns:
        Liste d'images alignees.
    """
    aligner = cv2.createAlignMTB()
    aligned = [img.copy() for img in images]
    aligner.process(aligned, aligned)
    logger.info("Alignement MTB termine | {} brackets", len(aligned))
    return aligned


def merge_mertens(
    images: list[np.ndarray],
    exposure_weight: float | None = None,
    contrast_weight: float | None = None,
    saturation_weight: float | None = None,
) -> np.ndarray:
    """Fusionne les brackets via l'algorithme Mertens (Exposure Fusion).

    Mertens ne necessite pas les temps d'exposition : il combine les images
    en privilegiant les pixels bien exposes, contrastes et satures.

    Args:
        images: Liste d'images BGR alignees.
        exposure_weight: Poids de la qualite d'exposition (defaut: config).
        contrast_weight: Poids du contraste local (defaut: config).
        saturation_weight: Poids de la saturation (defaut: config).

    Returns:
        Image fusionnee BGR uint8.
    """
    settings = get_settings()
    cfg = settings.realestate.hdr

    ew = exposure_weight if exposure_weight is not None else cfg.exposure_weight
    cw = contrast_weight if contrast_weight is not None else cfg.contrast_weight
    sw = saturation_weight if saturation_weight is not None else cfg.saturation_weight

    merger = cv2.createMergeMertens(cw, sw, ew)
    # MergeMertens retourne du float32 [0, 1]
    fused_float = merger.process(images)

    # Clip et conversion en uint8
    fused = np.clip(fused_float * 255, 0, 255).astype(np.uint8)

    logger.info(
        "Fusion Mertens terminee | poids=(exposure={}, contrast={}, saturation={})",
        ew, cw, sw,
    )
    return fused


def process_hdr(paths: list[Path]) -> np.ndarray:
    """Pipeline HDR complet : charge -> aligne -> fusionne.

    Args:
        paths: Liste de 3 a 5 chemins d'images bracket.

    Returns:
        Image HDR fusionnee BGR uint8.
    """
    logger.info("Pipeline HDR | {} brackets", len(paths))

    images = load_brackets(paths)

    # Verifier que toutes les images ont la meme taille
    shapes = [img.shape for img in images]
    if len(set(shapes)) > 1:
        logger.warning(
            "Dimensions differentes detectees, resize sur la premiere image"
        )
        target_h, target_w = images[0].shape[:2]
        images = [
            cv2.resize(img, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
            if img.shape[:2] != (target_h, target_w) else img
            for img in images
        ]

    aligned = align_brackets(images)
    fused = merge_mertens(aligned)

    logger.info("HDR termine | output={}x{}", fused.shape[1], fused.shape[0])
    return fused
