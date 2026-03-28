"""
Massive IA - Sky Replacement
Remplace le ciel gris par un ciel bleu estival via SAM + SDXL inpainting.

Pipeline :
1. Segmenter le ciel via SAM (prompt "sky, cloudy sky, grey sky").
2. Envoyer le masque ciel + image originale a SDXL inpainting via ComfyUI.
3. SDXL genere un ciel bleu coherent avec l'eclairage de la scene.
4. Composer le resultat final.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings, BASE_DIR
from app.core.comfyui_client import ComfyUIClient
from app.core.logger import logger

SAM_WORKFLOW = BASE_DIR / "comfyui" / "workflows" / "sam_segment.json"
SKY_INPAINT_WORKFLOW = BASE_DIR / "comfyui" / "workflows" / "sky_inpaint.json"


async def segment_sky(image: np.ndarray) -> np.ndarray:
    """Segmente le ciel de l'image via SAM.

    Args:
        image: Image BGR uint8.

    Returns:
        Masque binaire uint8 (255 = ciel, 0 = reste).
    """
    _, png_bytes = cv2.imencode(".png", image)

    async with ComfyUIClient() as client:
        upload_info = await client.upload_image(
            png_bytes.tobytes(),
            filename="sky_segment_input.png",
            subfolder="massive-ia",
        )

        overrides = {
            "1": {"image": upload_info["name"]},
            "3": {"text": "sky, cloudy sky, overcast sky, grey sky"},
        }

        images = await client.run_workflow_from_file(
            SAM_WORKFLOW,
            overrides=overrides,
        )

    if not images:
        raise RuntimeError("SAM n'a retourne aucun masque pour le ciel")

    mask_array = np.frombuffer(images[0], dtype=np.uint8)
    mask = cv2.imdecode(mask_array, cv2.IMREAD_GRAYSCALE)

    if mask is None:
        raise RuntimeError("Impossible de decoder le masque ciel SAM")

    _, mask = cv2.threshold(mask, 128, 255, cv2.THRESH_BINARY)

    sky_pct = (mask > 0).sum() / mask.size * 100
    logger.info("Segmentation ciel | couverture={:.1f}%", sky_pct)

    if sky_pct < 1.0:
        logger.warning("Tres peu de ciel detecte ({:.1f}%), skip possible", sky_pct)

    return mask


async def inpaint_sky(
    image: np.ndarray,
    sky_mask: np.ndarray,
    prompt: str = "beautiful clear blue summer sky with soft white clouds, natural lighting",
) -> np.ndarray:
    """Remplace le ciel via SDXL inpainting sur ComfyUI.

    Args:
        image: Image BGR uint8.
        sky_mask: Masque binaire du ciel (255 = zone a remplacer).
        prompt: Description du ciel souhaite.

    Returns:
        Image avec le ciel remplace, BGR uint8.
    """
    settings = get_settings()
    cfg = settings.realestate.sky_replacement

    # Dilater legerement le masque pour couvrir les bords
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    sky_mask_dilated = cv2.dilate(sky_mask, kernel, iterations=2)

    # Encoder image + masque
    _, img_png = cv2.imencode(".png", image)
    _, mask_png = cv2.imencode(".png", sky_mask_dilated)

    async with ComfyUIClient() as client:
        img_info = await client.upload_image(
            img_png.tobytes(),
            filename="sky_inpaint_image.png",
            subfolder="massive-ia",
        )
        mask_info = await client.upload_image(
            mask_png.tobytes(),
            filename="sky_inpaint_mask.png",
            subfolder="massive-ia",
        )

        overrides = {
            "1": {"image": img_info["name"]},       # LoadImage (source)
            "2": {"image": mask_info["name"]},       # LoadImage (mask)
            "5": {"text": prompt},                    # CLIP prompt
            "7": {                                    # KSampler
                "steps": cfg.sdxl_steps,
                "cfg": cfg.sdxl_cfg,
            },
        }

        images = await client.run_workflow_from_file(
            SKY_INPAINT_WORKFLOW,
            overrides=overrides,
        )

    if not images:
        raise RuntimeError("SDXL inpainting n'a retourne aucune image")

    result_array = np.frombuffer(images[0], dtype=np.uint8)
    result = cv2.imdecode(result_array, cv2.IMREAD_COLOR)

    if result is None:
        raise RuntimeError("Impossible de decoder le resultat SDXL inpainting")

    # S'assurer de la meme taille
    h, w = image.shape[:2]
    if result.shape[:2] != (h, w):
        result = cv2.resize(result, (w, h), interpolation=cv2.INTER_LANCZOS4)

    logger.info("Inpainting ciel termine | steps={} cfg={}", cfg.sdxl_steps, cfg.sdxl_cfg)
    return result


def blend_sky(
    original: np.ndarray,
    inpainted: np.ndarray,
    sky_mask: np.ndarray,
    feather_px: int = 10,
) -> np.ndarray:
    """Compose l'image originale avec le ciel inpainte via masque adouci.

    Args:
        original: Image originale BGR.
        inpainted: Image avec ciel SDXL.
        sky_mask: Masque binaire du ciel.
        feather_px: Rayon de feathering.

    Returns:
        Image finale BGR uint8.
    """
    h, w = original.shape[:2]
    if inpainted.shape[:2] != (h, w):
        inpainted = cv2.resize(inpainted, (w, h), interpolation=cv2.INTER_LANCZOS4)
    if sky_mask.shape[:2] != (h, w):
        sky_mask = cv2.resize(sky_mask, (w, h), interpolation=cv2.INTER_NEAREST)

    # Feathering
    kernel_size = feather_px * 2 + 1
    soft_mask = cv2.GaussianBlur(
        sky_mask.astype(np.float32) / 255.0,
        (kernel_size, kernel_size),
        0,
    )
    soft_mask_3ch = np.stack([soft_mask] * 3, axis=-1)

    # Zone ciel = inpainting, zone sol = original
    composite = (
        original.astype(np.float32) * (1.0 - soft_mask_3ch)
        + inpainted.astype(np.float32) * soft_mask_3ch
    )

    return np.clip(composite, 0, 255).astype(np.uint8)


async def process_sky_replacement(image: np.ndarray) -> np.ndarray:
    """Pipeline Sky Replacement complet.

    Args:
        image: Image BGR uint8 (apres HDR + window pull).

    Returns:
        Image avec ciel remplace.
    """
    logger.info("Sky Replacement | debut")

    sky_mask = await segment_sky(image)

    # Si quasi pas de ciel, retourner l'original
    sky_pct = (sky_mask > 0).sum() / sky_mask.size * 100
    if sky_pct < 1.0:
        logger.info("Pas assez de ciel detecte ({:.1f}%), skip", sky_pct)
        return image

    inpainted = await inpaint_sky(image, sky_mask)
    result = blend_sky(image, inpainted, sky_mask)

    logger.info("Sky Replacement | termine")
    return result
