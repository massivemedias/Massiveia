"""
Massive IA - Window Pull
Detecte les fenetres via SAM (Segment Anything Model) sur ComfyUI,
puis compose l'exposition exterieure optimale a partir des brackets.

Pipeline :
1. Envoyer l'image HDR a ComfyUI pour segmenter les fenetres via SAM.
2. Recuperer le masque binaire des fenetres.
3. Selectionner le bracket le mieux expose pour l'exterieur (le plus sombre).
4. Composer : HDR pour l'interieur + bracket sombre pour les fenetres,
   avec feathering pour un blend naturel.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.core.config import get_settings, BASE_DIR
from app.core.comfyui_client import ComfyUIClient
from app.core.logger import logger

WORKFLOW_PATH = BASE_DIR / "comfyui" / "workflows" / "sam_segment.json"


async def segment_windows(
    image: np.ndarray,
    prompt: str = "window, glass window, window frame",
) -> np.ndarray:
    """Segmente les fenetres de l'image via SAM sur ComfyUI.

    Args:
        image: Image BGR uint8 (typiquement le resultat HDR).
        prompt: Prompt texte pour guider SAM vers les fenetres.

    Returns:
        Masque binaire uint8 (255 = fenetre, 0 = reste).
    """
    settings = get_settings()

    # Encoder l'image en PNG pour l'upload
    _, png_bytes = cv2.imencode(".png", image)

    async with ComfyUIClient() as client:
        # Upload vers ComfyUI
        upload_info = await client.upload_image(
            png_bytes.tobytes(),
            filename="window_pull_input.png",
            subfolder="massive-ia",
        )

        # Lancer le workflow SAM avec le prompt fenetre
        overrides = {
            "1": {"image": upload_info["name"]},  # LoadImage node
            "3": {"text": prompt},                  # SAM prompt node
        }

        images = await client.run_workflow_from_file(
            WORKFLOW_PATH,
            overrides=overrides,
        )

    if not images:
        logger.error("SAM n'a retourne aucun masque")
        raise RuntimeError("Echec segmentation SAM : aucun masque retourne")

    # Decoder le masque retourne
    mask_array = np.frombuffer(images[0], dtype=np.uint8)
    mask = cv2.imdecode(mask_array, cv2.IMREAD_GRAYSCALE)

    if mask is None:
        raise RuntimeError("Impossible de decoder le masque SAM")

    # Binariser (seuil a 128)
    _, mask = cv2.threshold(mask, 128, 255, cv2.THRESH_BINARY)

    logger.info(
        "Segmentation fenetres | pixels_fenetre={:.1f}%",
        (mask > 0).sum() / mask.size * 100,
    )
    return mask


def select_exterior_bracket(brackets: list[np.ndarray]) -> np.ndarray:
    """Selectionne le bracket le mieux expose pour l'exterieur.

    En photographie immobiliere, l'exposition la plus courte (sombre)
    preserve les details des fenetres (ciel, paysage).

    Args:
        brackets: Liste d'images BGR (les memes que pour le HDR).

    Returns:
        Le bracket le plus sombre (luminosite moyenne la plus basse).
    """
    best_idx = -1
    best_brightness = float("inf")

    for i, img in enumerate(brackets):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        brightness = gray.mean()
        logger.debug("Bracket {} | luminosite moyenne = {:.1f}", i, brightness)
        if brightness < best_brightness:
            best_brightness = brightness
            best_idx = i

    logger.info(
        "Bracket exterieur selectionne | index={} | brightness={:.1f}",
        best_idx, best_brightness,
    )
    return brackets[best_idx]


def composite_window_pull(
    interior: np.ndarray,
    exterior: np.ndarray,
    mask: np.ndarray,
    feather_radius: int | None = None,
) -> np.ndarray:
    """Compose l'image finale : interieur HDR + exterieur dans les fenetres.

    Args:
        interior: Image HDR pour l'interieur.
        exterior: Bracket sombre pour les fenetres.
        mask: Masque binaire des fenetres (255 = fenetre).
        feather_radius: Rayon du flou gaussien pour le feathering.

    Returns:
        Image composite BGR uint8.
    """
    if feather_radius is None:
        settings = get_settings()
        feather_radius = settings.realestate.window_pull.feather_radius

    # S'assurer que toutes les images ont la meme taille
    h, w = interior.shape[:2]
    if exterior.shape[:2] != (h, w):
        exterior = cv2.resize(exterior, (w, h), interpolation=cv2.INTER_LANCZOS4)
    if mask.shape[:2] != (h, w):
        mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)

    # Feathering : flou gaussien sur le masque pour un blend doux
    kernel_size = feather_radius * 2 + 1
    soft_mask = cv2.GaussianBlur(
        mask.astype(np.float32) / 255.0,
        (kernel_size, kernel_size),
        0,
    )

    # Expand mask to 3 channels
    soft_mask_3ch = np.stack([soft_mask] * 3, axis=-1)

    # Composition : interieur * (1 - mask) + exterieur * mask
    composite = (
        interior.astype(np.float32) * (1.0 - soft_mask_3ch)
        + exterior.astype(np.float32) * soft_mask_3ch
    )

    result = np.clip(composite, 0, 255).astype(np.uint8)
    logger.info("Window Pull composite termine | feather={}px", feather_radius)
    return result


async def process_window_pull(
    hdr_image: np.ndarray,
    brackets: list[np.ndarray],
) -> np.ndarray:
    """Pipeline Window Pull complet.

    Args:
        hdr_image: Image HDR fusionnee (interieur).
        brackets: Liste des brackets originaux (pour choisir l'exterieur).

    Returns:
        Image composite avec fenetres corrigees.
    """
    logger.info("Window Pull | debut")

    mask = await segment_windows(hdr_image)
    exterior = select_exterior_bracket(brackets)
    result = composite_window_pull(hdr_image, exterior, mask)

    logger.info("Window Pull | termine")
    return result
