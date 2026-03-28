"""
Massive IA - Dashboard principal (Gradio multi-onglets)
Interface admin locale avec un onglet par service installe.

Chaque onglet est defini dans son propre fichier UI et monte ici.
L'acces distant aux services se fait via l'API FastAPI + Cloudflare.
"""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

import cv2
import gradio as gr
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger
from app.modules.realestate.hdr_pipeline import process_hdr, load_brackets
from app.modules.realestate.perspective import correct_perspective
from app.modules.realestate.white_balance import correct_white_balance
from app.modules.realestate.window_pull import process_window_pull
from app.modules.realestate.sky_replacement import process_sky_replacement
from app.modules.realestate.export import export_centris
from app.ui.chat_ui import create_chat_tab
from app.ui.stickers_ui import create_stickers_tab
from app.ui.prints_ui import create_prints_tab
from app.ui.theme import get_massive_theme, MASSIVE_CSS


# =============================================
#  Pipeline Forge (logique metier)
# =============================================

async def _process_realestate_pipeline(
    files: list[str],
    enable_perspective: bool,
    enable_wb: bool,
    enable_window_pull: bool,
    enable_sky_replace: bool,
    wb_algorithm: str,
    progress: gr.Progress = gr.Progress(),
) -> tuple[str | None, str]:
    """Pipeline de traitement HDR complet."""
    if not files or len(files) < 3:
        return None, "Erreur : il faut au minimum 3 brackets (3 a 5 photos)."

    if len(files) > 5:
        return None, "Erreur : maximum 5 brackets acceptes."

    job_id = uuid.uuid4().hex[:8]
    log_lines = [f"Job {job_id} | {len(files)} brackets"]

    try:
        paths = [Path(f) for f in files]

        progress(0.1, desc="Fusion HDR...")
        log_lines.append("1/6 Fusion HDR (Mertens)...")
        hdr_image = process_hdr(paths)
        log_lines.append(f"   HDR OK | {hdr_image.shape[1]}x{hdr_image.shape[0]}")

        brackets = load_brackets(paths)
        current = hdr_image

        if enable_perspective:
            progress(0.25, desc="Correction perspective...")
            log_lines.append("2/6 Correction perspective...")
            current = correct_perspective(current)
            log_lines.append("   Perspective OK")
        else:
            log_lines.append("2/6 Perspective : skip")

        if enable_wb:
            progress(0.4, desc="Balance des blancs...")
            log_lines.append(f"3/6 White Balance ({wb_algorithm})...")
            current = correct_white_balance(current, algorithm=wb_algorithm)
            log_lines.append("   WB OK")
        else:
            log_lines.append("3/6 White Balance : skip")

        if enable_window_pull:
            progress(0.55, desc="Window Pull (SAM)...")
            log_lines.append("4/6 Window Pull (SAM)...")
            current = await process_window_pull(current, brackets)
            log_lines.append("   Window Pull OK")
        else:
            log_lines.append("4/6 Window Pull : skip")

        if enable_sky_replace:
            progress(0.7, desc="Sky Replacement (SDXL)...")
            log_lines.append("5/6 Sky Replacement (SDXL)...")
            current = await process_sky_replacement(current)
            log_lines.append("   Sky Replacement OK")
        else:
            log_lines.append("5/6 Sky Replacement : skip")

        progress(0.9, desc="Export Centris...")
        log_lines.append("6/6 Export Centris (3500px, JPEG < 9 Mo)...")

        settings = get_settings()
        output_dir = settings.outputs_dir("realestate")
        output_path = output_dir / f"{job_id}_centris.jpg"

        jpeg_bytes = export_centris(current, output_path=output_path)
        size_mb = len(jpeg_bytes) / (1024 * 1024)
        log_lines.append(f"   Export OK | {size_mb:.2f} Mo | {output_path.name}")

        progress(1.0, desc="Termine!")
        log_lines.append(f"\nTermine! Fichier : {output_path}")

        return str(output_path), "\n".join(log_lines)

    except Exception as e:
        logger.exception("Erreur pipeline immobilier | job={}", job_id)
        log_lines.append(f"\nERREUR : {e}")
        return None, "\n".join(log_lines)


def _sync_process_realestate(*args, **kwargs):
    """Wrapper sync pour le pipeline async."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_process_realestate_pipeline(*args, **kwargs))
    finally:
        loop.close()


# =============================================
#  Onglet Forge
# =============================================

def _create_realestate_tab() -> None:
    """Contenu de l'onglet Lens (photo immobiliere)."""
    settings = get_settings()

    gr.Markdown(
        "### Lens - Pipeline Photo Immobiliere\n"
        "Upload 3 a 5 brackets d'exposition pour generer une image HDR "
        "optimisee Centris (3500px, JPEG < 9 Mo)."
    )

    with gr.Row():
        with gr.Column(scale=1):
            files_input = gr.File(
                label="Brackets (3 a 5 photos)",
                file_count="multiple",
                file_types=["image"],
                type="filepath",
            )

            gr.Markdown("#### Options")

            enable_perspective = gr.Checkbox(
                label="Correction perspective", value=True,
            )
            enable_wb = gr.Checkbox(
                label="Balance des blancs", value=True,
            )
            wb_algo = gr.Dropdown(
                label="Algorithme WB",
                choices=["grey_world", "max_white", "learning_based"],
                value=settings.realestate.white_balance.algorithm,
            )
            enable_window_pull = gr.Checkbox(
                label="Window Pull (SAM)",
                value=True,
                info="Necessite ComfyUI",
            )
            enable_sky = gr.Checkbox(
                label="Sky Replacement (SDXL)",
                value=False,
                info="Necessite ComfyUI + SDXL",
            )

            process_btn = gr.Button(
                "Lancer le traitement",
                variant="primary",
                size="lg",
            )

        with gr.Column(scale=2):
            output_image = gr.Image(
                label="Resultat", type="filepath", interactive=False,
            )
            log_output = gr.Textbox(
                label="Log", lines=12, interactive=False,
            )

    process_btn.click(
        fn=_sync_process_realestate,
        inputs=[
            files_input, enable_perspective, enable_wb,
            enable_window_pull, enable_sky, wb_algo,
        ],
        outputs=[output_image, log_output],
        show_progress="full",
    )


# =============================================
#  Onglet Status
# =============================================

def _create_status_tab() -> None:
    """Onglet de monitoring des services."""
    gr.Markdown("### Statut des services Massive IA")

    status_output = gr.JSON(label="Services")
    refresh_btn = gr.Button("Rafraichir", variant="secondary")

    def check_status():
        import httpx as _httpx

        settings = get_settings()
        result = {"fastapi": "running", "version": "0.1.0"}

        # ComfyUI
        try:
            r = _httpx.get(f"{settings.comfyui.base_url}/system_stats", timeout=3.0)
            result["comfyui"] = "connected" if r.status_code == 200 else "error"
        except Exception:
            result["comfyui"] = "disconnected"

        # Ollama
        try:
            r = _httpx.get(f"{settings.ollama.base_url}/api/tags", timeout=3.0)
            if r.status_code == 200:
                models = [m["name"] for m in r.json().get("models", [])]
                result["ollama"] = f"connected ({len(models)} modeles)"
                result["ollama_models"] = models
            else:
                result["ollama"] = "error"
        except Exception:
            result["ollama"] = "disconnected"

        # RAM / config
        result["config"] = {
            "comfyui_url": settings.comfyui.base_url,
            "ollama_url": settings.ollama.base_url,
            "ollama_gpu_layers": settings.ollama.gpu_layers,
        }

        return result

    refresh_btn.click(fn=check_status, outputs=[status_output])
    # Auto-refresh au chargement
    status_output.value = check_status()


# =============================================
#  Dashboard principal
# =============================================

def create_gradio_app() -> gr.Blocks:
    """Cree le dashboard Gradio multi-onglets."""

    with gr.Blocks(
        title="Massive IA - Dashboard",
        theme=get_massive_theme(),
        css=MASSIVE_CSS,
    ) as app:
        gr.Markdown("# ASSIVE IA")

        with gr.Tabs():
            with gr.Tab("Massive IA", id="chat"):
                create_chat_tab()

            with gr.Tab("Forge", id="forge"):
                with gr.Tabs():
                    with gr.Tab("Lens", id="lens"):
                        _create_realestate_tab()

                    with gr.Tab("Stickers", id="stickers"):
                        create_stickers_tab()

                    with gr.Tab("Prints", id="prints"):
                        create_prints_tab()

            with gr.Tab("Status", id="status"):
                _create_status_tab()

    return app
