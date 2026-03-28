"""
Massive IA - Modeles Pydantic pour l'API REST
Request/Response schemas pour les endpoints stickers et prints.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# === Stickers ===

class StickerRequest(BaseModel):
    """Parametres optionnels pour le traitement sticker."""
    shader_type: str | None = Field(
        None,
        description="Type de shader : 'holographic' ou 'glossy'. Defaut: config.",
        pattern="^(holographic|glossy)$",
    )
    stroke_color_hex: str = Field(
        "#FFFFFF",
        description="Couleur du stroke en hex (#RRGGBB).",
        pattern="^#[0-9a-fA-F]{6}$",
    )


class StickerResponse(BaseModel):
    """Reponse du pipeline sticker."""
    status: str = "ok"
    message: str
    file_url: str | None = None
    size_bytes: int | None = None


# === Prints / Mockup ===

class MockupRequest(BaseModel):
    """Parametres optionnels pour la generation de mockup."""
    scene_prompt: str | None = Field(
        None,
        description="Description de la scene. Defaut: cozy living room.",
    )


class MockupResponse(BaseModel):
    """Reponse du pipeline mockup."""
    status: str = "ok"
    message: str
    file_url: str | None = None
    size_bytes: int | None = None


# === Chat (Module 3 - Ollama) ===

class ChatMessage(BaseModel):
    """Un message dans la conversation."""
    role: str = Field(..., description="'user', 'assistant', ou 'system'")
    content: str = Field(..., description="Contenu du message")


class ChatRequest(BaseModel):
    """Requete pour le endpoint /api/chat."""
    messages: list[ChatMessage] = Field(
        ..., description="Historique de la conversation"
    )
    model: str = Field(
        "mistral:7b-instruct-q4_K_M",
        description="Modele Ollama a utiliser",
    )
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(1024, ge=1, le=4096)
    stream: bool = Field(False, description="Reponse en streaming SSE")


class ChatResponse(BaseModel):
    """Reponse du endpoint /api/chat."""
    status: str = "ok"
    model: str
    message: ChatMessage
    usage: dict | None = None
