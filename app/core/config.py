"""
Massive IA - Configuration centralisee
Charge settings.yaml + variables .env avec priorite aux env vars.
"""

from __future__ import annotations

import os
from pathlib import Path
from functools import lru_cache
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv


# --- Chemins de base ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"


def _load_yaml(path: Path) -> dict[str, Any]:
    """Charge un fichier YAML et retourne un dict."""
    if not path.exists():
        raise FileNotFoundError(f"Fichier de config introuvable : {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# --- Sous-modeles Pydantic ---

class FastAPIConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1


class GradioConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 7860
    auth_user: str = "admin"
    auth_pass: str = "changeme"


class ComfyUIConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8188
    timeout: int = 300

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class HDRConfig(BaseModel):
    exposure_weight: float = 1.0
    contrast_weight: float = 1.0
    saturation_weight: float = 1.0


class PerspectiveConfig(BaseModel):
    max_correction_degrees: int = 15


class WhiteBalanceConfig(BaseModel):
    algorithm: str = "grey_world"


class WindowPullConfig(BaseModel):
    sam_model: str = "vit_h"
    feather_radius: int = 5


class SkyReplacementConfig(BaseModel):
    sam_model: str = "vit_h"
    sdxl_steps: int = 25
    sdxl_cfg: float = 7.5


class ExportConfig(BaseModel):
    long_edge_px: int = 3500
    max_size_mb: int = 9
    initial_quality: int = 95
    min_quality: int = 75


class RealEstateConfig(BaseModel):
    hdr: HDRConfig = HDRConfig()
    perspective: PerspectiveConfig = PerspectiveConfig()
    white_balance: WhiteBalanceConfig = WhiteBalanceConfig()
    window_pull: WindowPullConfig = WindowPullConfig()
    sky_replacement: SkyReplacementConfig = SkyReplacementConfig()
    export: ExportConfig = ExportConfig()


class ShaderConfig(BaseModel):
    type: str = "holographic"
    noise_scale: float = 0.05
    gradient_colors: list[str] = ["#FF00FF", "#00FFFF", "#FFFF00"]


class StickersConfig(BaseModel):
    stroke_mm: float = 3.0
    stroke_dpi: int = 300
    shader: ShaderConfig = ShaderConfig()

    @property
    def stroke_px(self) -> int:
        """Convertit le stroke de mm en pixels selon le DPI."""
        return round(self.stroke_mm * self.stroke_dpi / 25.4)


class ControlNetConfig(BaseModel):
    model: str = "depth"
    strength: float = 0.85


class SDXLConfig(BaseModel):
    steps: int = 30
    cfg: float = 7.5
    sampler: str = "euler_a"


class MockupConfig(BaseModel):
    scene: str = "cozy_living_room"
    resolution: list[int] = [1920, 1080]


class PrintsConfig(BaseModel):
    controlnet: ControlNetConfig = ControlNetConfig()
    sdxl: SDXLConfig = SDXLConfig()
    mockup: MockupConfig = MockupConfig()


class OllamaConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 11434
    model: str = "mistral:7b-instruct-q4_K_M"
    timeout: int = 120
    gpu_layers: int = 0  # 0 = full CPU, pas de VRAM utilisee

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


# --- Config principale ---

class Settings(BaseSettings):
    """Configuration globale de Massive IA.

    Priorite : variables d'environnement > .env > settings.yaml > defauts Pydantic
    """

    # Serveur
    fastapi: FastAPIConfig = FastAPIConfig()
    gradio: GradioConfig = GradioConfig()
    comfyui: ComfyUIConfig = ComfyUIConfig()

    # Modules metier
    realestate: RealEstateConfig = RealEstateConfig()
    stickers: StickersConfig = StickersConfig()
    prints: PrintsConfig = PrintsConfig()
    ollama: OllamaConfig = OllamaConfig()

    # Chemins
    data_dir: Path = DATA_DIR
    log_level: str = "INFO"

    # API
    api_secret_key: str = "changeme-generate-a-real-key"

    model_config = {
        "env_prefix": "",
        "env_file": str(BASE_DIR / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def uploads_dir(self) -> Path:
        path = self.data_dir / "uploads"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def temp_dir(self) -> Path:
        path = self.data_dir / "temp"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def outputs_dir(self, module: str) -> Path:
        path = self.data_dir / "outputs" / module
        path.mkdir(parents=True, exist_ok=True)
        return path


def _merge_yaml_into_settings() -> dict[str, Any]:
    """Charge le YAML et le fusionne comme base pour Pydantic."""
    yaml_path = CONFIG_DIR / "settings.yaml"
    if yaml_path.exists():
        raw = _load_yaml(yaml_path)
        # Aplatir la structure server.fastapi -> fastapi, etc.
        server = raw.pop("server", {})
        raw.update(server)
        return raw
    return {}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton : retourne l'instance Settings cachee.

    Usage :
        from app.core.config import get_settings
        settings = get_settings()
        print(settings.comfyui.base_url)
    """
    load_dotenv(BASE_DIR / ".env")

    yaml_data = _merge_yaml_into_settings()

    # Les env vars ecrasent le YAML via Pydantic
    # On passe le YAML comme valeurs initiales
    env_overrides = {}

    # Override depuis .env pour les champs plats
    for key in ["log_level", "api_secret_key"]:
        env_val = os.getenv(key.upper())
        if env_val:
            env_overrides[key] = env_val

    # Override Gradio auth depuis .env
    gradio_user = os.getenv("GRADIO_AUTH_USER")
    gradio_pass = os.getenv("GRADIO_AUTH_PASS")
    if gradio_user or gradio_pass:
        gdata = yaml_data.get("gradio", {})
        if gradio_user:
            gdata["auth_user"] = gradio_user
        if gradio_pass:
            gdata["auth_pass"] = gradio_pass
        yaml_data["gradio"] = gdata

    # ComfyUI overrides
    comfyui_host = os.getenv("COMFYUI_HOST")
    comfyui_port = os.getenv("COMFYUI_PORT")
    if comfyui_host or comfyui_port:
        cdata = yaml_data.get("comfyui", {})
        if comfyui_host:
            cdata["host"] = comfyui_host
        if comfyui_port:
            cdata["port"] = int(comfyui_port)
        yaml_data["comfyui"] = cdata

    # Ollama overrides
    ollama_host = os.getenv("OLLAMA_HOST")
    ollama_port = os.getenv("OLLAMA_PORT")
    if ollama_host or ollama_port:
        odata = yaml_data.get("ollama", {})
        if ollama_host:
            odata["host"] = ollama_host
        if ollama_port:
            odata["port"] = int(ollama_port)
        yaml_data["ollama"] = odata

    merged = {**yaml_data, **env_overrides}
    return Settings(**merged)
