"""
Massive IA - Routes API FastAPI
Endpoints pour stickers, prints (mockups) et chat (Ollama).

Authentifie via API_SECRET_KEY dans le header X-API-Key.
"""

from __future__ import annotations

import io
import uuid

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse

from app.core.config import get_settings
from app.core.logger import logger
from app.api.models import (
    StickerResponse,
    MockupResponse,
    ChatRequest,
    ChatResponse,
    ChatMessage,
)
from app.modules.stickers.contour import extract_alpha_contour
from app.modules.stickers.stroke import generate_stroke
from app.modules.stickers.shader import apply_shader
from app.modules.prints.mockup_generator import generate_mockup

router = APIRouter()


def _verify_api_key(x_api_key: str | None) -> None:
    """Verifie la cle API."""
    settings = get_settings()
    if not x_api_key or x_api_key != settings.api_secret_key:
        raise HTTPException(status_code=401, detail="Cle API invalide")


# =============================================
#  STICKERS
# =============================================

@router.post(
    "/stickers/process",
    response_model=StickerResponse,
    summary="Traitement complet d'un sticker",
)
async def process_sticker(
    image: UploadFile = File(..., description="Image PNG transparente"),
    shader_type: str | None = Form(None, description="holographic ou glossy"),
    stroke_color_hex: str = Form("#FFFFFF", description="Couleur stroke #RRGGBB"),
    x_api_key: str | None = Header(None),
):
    """Pipeline sticker : contour -> stroke -> shader -> PNG final."""
    _verify_api_key(x_api_key)

    if not image.content_type or "png" not in image.content_type:
        raise HTTPException(400, "L'image doit etre au format PNG (transparence requise)")

    job_id = uuid.uuid4().hex[:8]
    logger.info("Sticker job={} | debut", job_id)

    try:
        # Lire l'image uploadee
        raw = await image.read()
        nparr = np.frombuffer(raw, np.uint8)
        img_rgba = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)

        if img_rgba is None or img_rgba.shape[2] != 4:
            raise HTTPException(400, "Image invalide ou sans canal alpha")

        # Pipeline
        # 1. Contour detection (validation)
        contours = extract_alpha_contour(img_rgba)
        if not contours:
            raise HTTPException(400, "Aucun sujet detecte dans l'image")

        # 2. Stroke (fond perdu)
        hex_clean = stroke_color_hex.lstrip("#")
        r, g, b = int(hex_clean[:2], 16), int(hex_clean[2:4], 16), int(hex_clean[4:6], 16)
        stroke_color = (r, g, b, 255)

        with_stroke = generate_stroke(img_rgba, stroke_color=stroke_color)

        # 3. Shader
        final = apply_shader(with_stroke, shader_type=shader_type)

        # Encoder en PNG
        _, png_bytes = cv2.imencode(".png", final)
        png_data = png_bytes.tobytes()

        logger.info("Sticker job={} | termine | size={} bytes", job_id, len(png_data))

        return Response(
            content=png_data,
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="sticker_{job_id}.png"',
                "X-Job-Id": job_id,
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Sticker job={} | erreur", job_id)
        raise HTTPException(500, f"Erreur traitement sticker : {e}")


# =============================================
#  PRINTS / MOCKUP
# =============================================

@router.post(
    "/prints/mockup",
    summary="Genere un mockup d'affiche dans un salon",
)
async def create_mockup(
    image: UploadFile = File(..., description="Image PNG de l'affiche"),
    scene_prompt: str | None = Form(None, description="Description de la scene"),
    x_api_key: str | None = Header(None),
):
    """Incrustation d'une affiche dans un mockup via ControlNet + SDXL."""
    _verify_api_key(x_api_key)

    job_id = uuid.uuid4().hex[:8]
    logger.info("Mockup job={} | debut", job_id)

    try:
        raw = await image.read()

        result_bytes = await generate_mockup(raw, scene_prompt=scene_prompt)

        logger.info("Mockup job={} | termine | size={}", job_id, len(result_bytes))

        return Response(
            content=result_bytes,
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="mockup_{job_id}.png"',
                "X-Job-Id": job_id,
            },
        )

    except Exception as e:
        logger.exception("Mockup job={} | erreur", job_id)
        raise HTTPException(500, f"Erreur generation mockup : {e}")


# =============================================
#  CHAT (Module 3 - Ollama / Mistral)
# =============================================

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat avec Mistral via Ollama (CPU-only)",
)
async def chat(
    request: ChatRequest,
    x_api_key: str | None = Header(None),
):
    """Endpoint conversationnel. Interroge Mistral 7B via Ollama en local."""
    _verify_api_key(x_api_key)

    import httpx

    settings = get_settings()
    ollama_url = f"http://{settings.ollama.host}:{settings.ollama.port}"

    payload = {
        "model": request.model,
        "messages": [m.model_dump() for m in request.messages],
        "stream": False,
        "options": {
            "temperature": request.temperature,
            "num_predict": request.max_tokens,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{ollama_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()

    except httpx.ConnectError:
        raise HTTPException(
            503,
            "Ollama non disponible. Verifie qu'il tourne sur "
            f"{ollama_url} (ollama serve)"
        )
    except httpx.TimeoutException:
        raise HTTPException(504, "Timeout Ollama - la generation a pris trop de temps")
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Erreur Ollama : {e.response.text}")

    assistant_msg = data.get("message", {})

    return ChatResponse(
        model=request.model,
        message=ChatMessage(
            role=assistant_msg.get("role", "assistant"),
            content=assistant_msg.get("content", ""),
        ),
        usage={
            "prompt_tokens": data.get("prompt_eval_count"),
            "completion_tokens": data.get("eval_count"),
            "total_duration_ms": data.get("total_duration", 0) / 1_000_000,
        },
    )


@router.post(
    "/chat/stream",
    summary="Chat streaming avec Mistral via Ollama (SSE)",
)
async def chat_stream(
    request: ChatRequest,
    x_api_key: str | None = Header(None),
):
    """Endpoint conversationnel en streaming (Server-Sent Events)."""
    _verify_api_key(x_api_key)

    import httpx
    import json

    settings = get_settings()
    ollama_url = f"http://{settings.ollama.host}:{settings.ollama.port}"

    payload = {
        "model": request.model,
        "messages": [m.model_dump() for m in request.messages],
        "stream": True,
        "options": {
            "temperature": request.temperature,
            "num_predict": request.max_tokens,
        },
    }

    async def event_generator():
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST", f"{ollama_url}/api/chat", json=payload
                ) as resp:
                    async for line in resp.aiter_lines():
                        if line.strip():
                            chunk = json.loads(line)
                            msg = chunk.get("message", {})
                            content = msg.get("content", "")
                            if content:
                                yield f"data: {json.dumps({'content': content})}\n\n"
                            if chunk.get("done", False):
                                yield f"data: {json.dumps({'done': True})}\n\n"
                                break
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
