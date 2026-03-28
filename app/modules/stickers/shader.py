"""
Massive IA - Shader pour stickers (effets holographique / lustre)
Applique un effet visuel sur le fond perdu (stroke) du sticker.

Effets disponibles :
- Holographic : bruit colore + gradient arc-en-ciel
- Glossy : reflet lumineux simule (fake 3D)
"""

from __future__ import annotations

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logger import logger


def _hex_to_bgr(hex_color: str) -> tuple[int, int, int]:
    """Convertit #RRGGBB en (B, G, R) pour OpenCV."""
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return (b, g, r)


def _generate_rainbow_gradient(h: int, w: int, angle: float = 45.0) -> np.ndarray:
    """Genere un gradient arc-en-ciel diagonal.

    Args:
        h, w: Dimensions.
        angle: Angle du gradient en degres.

    Returns:
        Image BGR uint8.
    """
    # Creer une rampe diagonale
    x = np.linspace(0, 1, w)
    y = np.linspace(0, 1, h)
    xv, yv = np.meshgrid(x, y)

    rad = np.radians(angle)
    ramp = (xv * np.cos(rad) + yv * np.sin(rad)) % 1.0

    # Convertir la rampe en teinte HSV
    hsv = np.zeros((h, w, 3), dtype=np.uint8)
    hsv[:, :, 0] = (ramp * 179).astype(np.uint8)  # Hue [0-179] pour OpenCV
    hsv[:, :, 1] = 200  # Saturation
    hsv[:, :, 2] = 230  # Value

    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def _generate_color_noise(
    h: int,
    w: int,
    scale: float = 0.05,
    colors: list[str] | None = None,
) -> np.ndarray:
    """Genere du bruit colore style holographique.

    Args:
        h, w: Dimensions.
        scale: Intensite du bruit (0-1).
        colors: Liste de couleurs hex pour le bruit.

    Returns:
        Image BGR uint8.
    """
    if colors is None:
        colors = ["#FF00FF", "#00FFFF", "#FFFF00"]

    bgr_colors = [_hex_to_bgr(c) for c in colors]

    # Bruit de base en niveaux de gris
    noise = np.random.rand(h, w).astype(np.float32)

    # Flouter le bruit pour un look organique
    blur_size = max(3, int(min(h, w) * 0.02)) | 1  # Force impair
    noise = cv2.GaussianBlur(noise, (blur_size, blur_size), 0)

    # Mapper le bruit sur les couleurs
    result = np.zeros((h, w, 3), dtype=np.float32)
    n_colors = len(bgr_colors)

    for i, color in enumerate(bgr_colors):
        # Chaque couleur domine une bande du spectre de bruit
        lower = i / n_colors
        upper = (i + 1) / n_colors
        mask = ((noise >= lower) & (noise < upper)).astype(np.float32)
        mask = cv2.GaussianBlur(mask, (blur_size, blur_size), 0)

        for c in range(3):
            result[:, :, c] += mask * color[c]

    result = np.clip(result, 0, 255).astype(np.uint8)
    return result


def shader_holographic(image_rgba: np.ndarray) -> np.ndarray:
    """Applique un effet holographique sur le stroke du sticker.

    Combine un gradient arc-en-ciel + bruit colore sur les zones
    opaques non-design (le fond perdu / stroke).

    Args:
        image_rgba: Image RGBA avec stroke deja applique.

    Returns:
        Image RGBA avec effet holographique.
    """
    settings = get_settings()
    cfg = settings.stickers.shader
    h, w = image_rgba.shape[:2]

    # Generer les couches de l'effet
    rainbow = _generate_rainbow_gradient(h, w, angle=45.0)
    noise = _generate_color_noise(h, w, scale=cfg.noise_scale, colors=cfg.gradient_colors)

    # Combiner rainbow + noise
    effect = cv2.addWeighted(rainbow, 0.6, noise, 0.4, 0)

    # Masque = zones opaques (stroke + design)
    alpha = image_rgba[:, :, 3]
    opaque_mask = (alpha > 10).astype(np.float32)

    # Appliquer l'effet seulement sur les zones opaques
    result = image_rgba.copy()
    for c in range(3):
        original = result[:, :, c].astype(np.float32)
        fx = effect[:, :, c].astype(np.float32)
        # Blend additif leger pour garder le design visible
        blended = original * 0.7 + fx * 0.3 * opaque_mask
        result[:, :, c] = np.clip(blended, 0, 255).astype(np.uint8)

    logger.info("Shader holographic applique | {}x{}", w, h)
    return result


def shader_glossy(image_rgba: np.ndarray) -> np.ndarray:
    """Applique un effet lustre (glossy/fake 3D) sur le sticker.

    Simule un reflet lumineux diagonal traversant le sticker.

    Args:
        image_rgba: Image RGBA avec stroke.

    Returns:
        Image RGBA avec effet lustre.
    """
    h, w = image_rgba.shape[:2]

    # Creer un reflet diagonal
    x = np.linspace(0, 1, w)
    y = np.linspace(0, 1, h)
    xv, yv = np.meshgrid(x, y)

    # Bande de lumiere diagonale
    diagonal = (xv + yv) / 2.0
    highlight = np.exp(-((diagonal - 0.4) ** 2) / 0.02)  # Gaussienne centree
    highlight = (highlight * 80).astype(np.float32)  # Intensite max = 80

    # Masque alpha
    alpha = image_rgba[:, :, 3]
    opaque_mask = (alpha > 10).astype(np.float32)
    highlight *= opaque_mask

    result = image_rgba.copy()
    for c in range(3):
        channel = result[:, :, c].astype(np.float32)
        channel += highlight
        result[:, :, c] = np.clip(channel, 0, 255).astype(np.uint8)

    logger.info("Shader glossy applique | {}x{}", w, h)
    return result


_SHADERS = {
    "holographic": shader_holographic,
    "glossy": shader_glossy,
}


def apply_shader(
    image_rgba: np.ndarray,
    shader_type: str | None = None,
) -> np.ndarray:
    """Applique le shader configure sur le sticker.

    Args:
        image_rgba: Image RGBA avec stroke.
        shader_type: "holographic" ou "glossy". Si None, utilise la config.

    Returns:
        Image RGBA avec effet applique.
    """
    if shader_type is None:
        settings = get_settings()
        shader_type = settings.stickers.shader.type

    func = _SHADERS.get(shader_type)
    if func is None:
        raise ValueError(
            f"Shader inconnu : '{shader_type}'. Choix : {list(_SHADERS.keys())}"
        )

    logger.info("Shader | type={}", shader_type)
    return func(image_rgba)
