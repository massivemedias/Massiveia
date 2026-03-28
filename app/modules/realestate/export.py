"""
Massive IA - Export Centris
Redimensionne au bord long 3500px, compresse en JPEG < 9 Mo.
Utilise une boucle de reduction de qualite pour respecter la contrainte de taille.
"""

from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from app.core.config import get_settings
from app.core.logger import logger


def export_centris(
    image: np.ndarray,
    output_path: Path | None = None,
) -> bytes:
    """Redimensionne et compresse une image pour Centris.

    Args:
        image: Image BGR (OpenCV) a exporter.
        output_path: Si fourni, sauvegarde aussi sur disque.

    Returns:
        Bytes du JPEG final (< max_size_mb Mo).
    """
    settings = get_settings()
    cfg = settings.realestate.export

    # --- Resize au bord long ---
    h, w = image.shape[:2]
    long_edge = max(h, w)

    if long_edge > cfg.long_edge_px:
        scale = cfg.long_edge_px / long_edge
        new_w = round(w * scale)
        new_h = round(h * scale)
        image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
        logger.debug("Resize {}x{} -> {}x{}", w, h, new_w, new_h)

    # --- Conversion BGR -> RGB pour Pillow ---
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)

    # --- Compression JPEG iterative ---
    max_bytes = cfg.max_size_mb * 1024 * 1024
    quality = cfg.initial_quality

    while quality >= cfg.min_quality:
        buf = io.BytesIO()
        pil_img.save(
            buf,
            format="JPEG",
            quality=quality,
            optimize=True,
            subsampling=0,  # 4:4:4 pour meilleure qualite
        )
        size = buf.tell()

        if size <= max_bytes:
            logger.info(
                "Export Centris | quality={} | size={:.2f} Mo",
                quality,
                size / (1024 * 1024),
            )
            jpeg_bytes = buf.getvalue()

            if output_path:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(jpeg_bytes)
                logger.info("Sauvegarde -> {}", output_path)

            return jpeg_bytes

        # Trop gros, on baisse la qualite
        logger.debug(
            "JPEG trop gros ({:.2f} Mo) a quality={}, reduction...",
            size / (1024 * 1024),
            quality,
        )
        quality -= 5

    # Dernier recours : qualite minimale atteinte, on force le subsampling 4:2:0
    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=cfg.min_quality, optimize=True, subsampling=2)
    jpeg_bytes = buf.getvalue()
    size = len(jpeg_bytes)

    logger.warning(
        "Export force a quality={} subsampling=4:2:0 | size={:.2f} Mo",
        cfg.min_quality,
        size / (1024 * 1024),
    )

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(jpeg_bytes)

    return jpeg_bytes
