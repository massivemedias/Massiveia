"""
Massive IA - Onglet Prints / Mockup (Dashboard)
Interface pour tester la generation de mockups en local.
En production, le site appelle POST /api/v1/prints/mockup.
"""

from __future__ import annotations

import asyncio
import uuid

import gradio as gr

from app.core.config import get_settings
from app.core.logger import logger
from app.modules.prints.mockup_generator import generate_mockup


async def _process_mockup_async(
    image_path: str | None,
    scene_prompt: str,
    progress: gr.Progress = gr.Progress(),
) -> tuple[str | None, str]:
    """Pipeline mockup complet."""
    if image_path is None:
        return None, "Erreur : uploade l'image de ton affiche."

    job_id = uuid.uuid4().hex[:8]
    log_lines = [f"Job {job_id}"]

    try:
        # Lire le fichier
        with open(image_path, "rb") as f:
            image_bytes = f.read()

        size_mb = len(image_bytes) / (1024 * 1024)
        log_lines.append(f"Image chargee | {size_mb:.1f} Mo")

        progress(0.2, desc="Envoi a ComfyUI (ControlNet + SDXL)...")
        log_lines.append("Envoi a ComfyUI...")
        log_lines.append(f"  Scene : {scene_prompt or 'defaut (cozy living room)'}")

        prompt = scene_prompt.strip() if scene_prompt.strip() else None
        result_bytes = await generate_mockup(image_bytes, scene_prompt=prompt)

        progress(0.9, desc="Sauvegarde...")

        settings = get_settings()
        output_dir = settings.outputs_dir("prints")
        output_path = output_dir / f"{job_id}_mockup.png"
        output_path.write_bytes(result_bytes)

        result_mb = len(result_bytes) / (1024 * 1024)
        log_lines.append(f"Mockup genere | {result_mb:.1f} Mo")
        log_lines.append(f"\nTermine! -> {output_path.name}")

        progress(1.0, desc="Termine!")
        return str(output_path), "\n".join(log_lines)

    except Exception as e:
        logger.exception("Mockup job={} | erreur", job_id)
        log_lines.append(f"\nERREUR : {e}")
        return None, "\n".join(log_lines)


def _sync_process_mockup(*args, **kwargs):
    """Wrapper sync pour le pipeline async."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_process_mockup_async(*args, **kwargs))
    finally:
        loop.close()


def create_prints_tab() -> None:
    """Cree le contenu de l'onglet Prints."""

    gr.Markdown(
        "### Prints - Mockup Generator\n"
        "Upload ton affiche et genere un mockup dans un salon via "
        "ControlNet + SDXL. Necessite ComfyUI actif.\n\n"
        "*API distante : `POST /api/v1/prints/mockup`*"
    )

    with gr.Row():
        with gr.Column(scale=1):
            image_input = gr.Image(
                label="Affiche (PNG)",
                type="filepath",
            )

            scene_prompt = gr.Textbox(
                label="Description de la scene",
                placeholder="Laisse vide pour le defaut (cozy living room)...",
                lines=3,
            )

            process_btn = gr.Button(
                "Generer le mockup",
                variant="primary",
                size="lg",
            )

            gr.Markdown(
                "*Generation ~30-60 secondes (SDXL sur RTX 3080).*"
            )

        with gr.Column(scale=2):
            output_image = gr.Image(
                label="Mockup", type="filepath", interactive=False,
            )
            log_output = gr.Textbox(
                label="Log", lines=8, interactive=False,
            )

    process_btn.click(
        fn=_sync_process_mockup,
        inputs=[image_input, scene_prompt],
        outputs=[output_image, log_output],
        show_progress="full",
    )
