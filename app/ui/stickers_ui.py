"""
Massive IA - Onglet Stickers (Dashboard)
Interface pour tester le pipeline stickers en local.
En production, le site appelle POST /api/v1/stickers/process.
"""

from __future__ import annotations

import uuid

import cv2
import numpy as np
import gradio as gr

from app.core.config import get_settings
from app.core.logger import logger
from app.modules.stickers.contour import extract_alpha_contour
from app.modules.stickers.stroke import generate_stroke
from app.modules.stickers.shader import apply_shader


def _process_sticker(
    image_path: str | None,
    shader_type: str,
    stroke_color_hex: str,
) -> tuple[str | None, str]:
    """Pipeline sticker complet."""
    if image_path is None:
        return None, "Erreur : uploade une image PNG transparente."

    job_id = uuid.uuid4().hex[:8]
    log_lines = [f"Job {job_id}"]

    try:
        # Charger en RGBA
        img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None, "Erreur : impossible de lire l'image."

        if img.shape[2] != 4:
            return None, "Erreur : l'image doit avoir un canal alpha (PNG transparent)."

        h, w = img.shape[:2]
        log_lines.append(f"Image chargee | {w}x{h} | RGBA")

        # 1. Contour
        contours = extract_alpha_contour(img)
        log_lines.append(f"1/3 Contours detectes : {len(contours)}")
        if not contours:
            return None, "\n".join(log_lines + ["Erreur : aucun sujet detecte."])

        # 2. Stroke
        hex_clean = stroke_color_hex.lstrip("#")
        r, g, b = int(hex_clean[:2], 16), int(hex_clean[2:4], 16), int(hex_clean[4:6], 16)
        with_stroke = generate_stroke(img, stroke_color=(r, g, b, 255))

        settings = get_settings()
        log_lines.append(
            f"2/3 Stroke ajoute | {settings.stickers.stroke_px}px "
            f"({settings.stickers.stroke_mm}mm @ {settings.stickers.stroke_dpi}dpi)"
        )

        # 3. Shader
        final = apply_shader(with_stroke, shader_type=shader_type)
        log_lines.append(f"3/3 Shader '{shader_type}' applique")

        # Sauvegarder
        output_dir = settings.outputs_dir("stickers")
        output_path = output_dir / f"{job_id}_sticker.png"
        cv2.imwrite(str(output_path), final)

        log_lines.append(f"\nTermine! -> {output_path.name}")
        return str(output_path), "\n".join(log_lines)

    except Exception as e:
        logger.exception("Sticker job={} | erreur", job_id)
        log_lines.append(f"\nERREUR : {e}")
        return None, "\n".join(log_lines)


def create_stickers_tab() -> None:
    """Cree le contenu de l'onglet Stickers."""
    settings = get_settings()

    gr.Markdown(
        "### Stickers\n"
        "Upload un PNG transparent. Le pipeline ajoute le fond perdu (stroke) "
        "et applique l'effet holographique ou lustre.\n\n"
        "*API distante : `POST /api/v1/stickers/process`*"
    )

    with gr.Row():
        with gr.Column(scale=1):
            image_input = gr.Image(
                label="Image PNG (fond transparent)",
                type="filepath",
                image_mode="RGBA",
            )

            gr.Markdown("#### Options")

            shader_type = gr.Radio(
                label="Effet",
                choices=["holographic", "glossy"],
                value=settings.stickers.shader.type,
            )
            stroke_color = gr.ColorPicker(
                label="Couleur du stroke (fond perdu)",
                value="#FFFFFF",
            )

            process_btn = gr.Button(
                "Generer le sticker",
                variant="primary",
                size="lg",
            )

        with gr.Column(scale=2):
            output_image = gr.Image(
                label="Resultat", type="filepath", interactive=False,
            )
            log_output = gr.Textbox(
                label="Log", lines=8, interactive=False,
            )

    process_btn.click(
        fn=_process_sticker,
        inputs=[image_input, shader_type, stroke_color],
        outputs=[output_image, log_output],
    )
