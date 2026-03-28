"""
Massive IA - Generateur de Mockups (Prints)
Utilise ControlNet (Depth/Canny) + SDXL via ComfyUI pour incruster
une affiche dans un mockup de salon "cozy" en respectant la perspective.

Pipeline :
1. Recevoir l'image PNG de l'affiche.
2. Envoyer a ComfyUI avec le workflow ControlNet + SDXL.
3. ControlNet assure le respect de la perspective et des ombres.
4. Retourner l'image du mockup genere.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings, BASE_DIR
from app.core.comfyui_client import ComfyUIClient
from app.core.logger import logger

WORKFLOW_PATH = BASE_DIR / "comfyui" / "workflows" / "controlnet_mockup.json"


async def generate_mockup(
    poster_image: bytes,
    scene_prompt: str | None = None,
) -> bytes:
    """Genere un mockup de l'affiche dans un salon via ControlNet + SDXL.

    Args:
        poster_image: Bytes de l'image PNG de l'affiche.
        scene_prompt: Description de la scene (defaut: config).

    Returns:
        Bytes de l'image PNG du mockup genere.
    """
    settings = get_settings()
    cfg_cn = settings.prints.controlnet
    cfg_sdxl = settings.prints.sdxl
    cfg_mockup = settings.prints.mockup

    if scene_prompt is None:
        scene_prompt = (
            f"A {cfg_mockup.scene.replace('_', ' ')} with a framed art print "
            "on the wall, cozy interior, natural lighting, photorealistic, "
            "soft shadows, 4k quality"
        )

    async with ComfyUIClient() as client:
        # Upload l'affiche
        upload_info = await client.upload_image(
            poster_image,
            filename="mockup_poster_input.png",
            subfolder="massive-ia",
        )

        overrides = {
            "1": {"image": upload_info["name"]},       # LoadImage (poster)
            "4": {"text": scene_prompt},                # CLIP positive prompt
            "5": {                                       # CLIP negative prompt
                "text": "ugly, blurry, low quality, distorted, watermark, text"
            },
            "6": {                                       # ControlNet Apply
                "strength": cfg_cn.strength,
            },
            "7": {                                       # KSampler
                "steps": cfg_sdxl.steps,
                "cfg": cfg_sdxl.cfg,
                "sampler_name": cfg_sdxl.sampler,
            },
        }

        images = await client.run_workflow_from_file(
            WORKFLOW_PATH,
            overrides=overrides,
        )

    if not images:
        raise RuntimeError("ComfyUI n'a retourne aucune image pour le mockup")

    logger.info(
        "Mockup genere | controlnet={} strength={} | steps={}",
        cfg_cn.model, cfg_cn.strength, cfg_sdxl.steps,
    )
    return images[0]
