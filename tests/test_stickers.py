"""Tests pour le module stickers (contour + stroke + shader)."""

import numpy as np
import pytest

from app.modules.stickers.contour import extract_alpha_contour, contour_to_mask
from app.modules.stickers.stroke import generate_stroke
from app.modules.stickers.shader import apply_shader


def _make_rgba_circle(size: int = 200) -> np.ndarray:
    """Cree une image RGBA avec un cercle opaque sur fond transparent."""
    img = np.zeros((size, size, 4), dtype=np.uint8)
    center = size // 2
    radius = size // 4
    for y in range(size):
        for x in range(size):
            if (x - center) ** 2 + (y - center) ** 2 < radius ** 2:
                img[y, x] = [255, 0, 0, 255]  # Cercle rouge opaque
    return img


# === Contour ===

def test_contour_detects_circle():
    """Doit detecter au moins un contour pour un cercle."""
    img = _make_rgba_circle()
    contours = extract_alpha_contour(img)
    assert len(contours) >= 1


def test_contour_rejects_rgb():
    """Doit refuser une image sans canal alpha."""
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="RGBA"):
        extract_alpha_contour(img)


def test_contour_to_mask_shape():
    """Le masque doit avoir la bonne taille."""
    img = _make_rgba_circle()
    contours = extract_alpha_contour(img)
    mask = contour_to_mask(contours, (200, 200))
    assert mask.shape == (200, 200)
    assert mask.dtype == np.uint8


# === Stroke ===

def test_stroke_enlarges_image():
    """Le stroke doit agrandir la zone opaque."""
    img = _make_rgba_circle()
    original_opaque = (img[:, :, 3] > 0).sum()
    result = generate_stroke(img, stroke_px=10)
    result_opaque = (result[:, :, 3] > 0).sum()
    assert result_opaque > original_opaque


def test_stroke_preserves_shape():
    """Le resultat doit avoir la meme dimension."""
    img = _make_rgba_circle()
    result = generate_stroke(img, stroke_px=10)
    assert result.shape == img.shape


def test_stroke_rgba_output():
    """Le resultat doit etre RGBA."""
    img = _make_rgba_circle()
    result = generate_stroke(img, stroke_px=5)
    assert result.shape[2] == 4


# === Shader ===

def test_shader_holographic():
    """Le shader holographic ne doit pas crasher."""
    img = _make_rgba_circle()
    stroked = generate_stroke(img, stroke_px=10)
    result = apply_shader(stroked, shader_type="holographic")
    assert result.shape == stroked.shape


def test_shader_glossy():
    """Le shader glossy ne doit pas crasher."""
    img = _make_rgba_circle()
    stroked = generate_stroke(img, stroke_px=10)
    result = apply_shader(stroked, shader_type="glossy")
    assert result.shape == stroked.shape


def test_shader_invalid_type():
    """Un type de shader inconnu doit lever une erreur."""
    img = _make_rgba_circle()
    with pytest.raises(ValueError, match="Shader inconnu"):
        apply_shader(img, shader_type="not_a_shader")
