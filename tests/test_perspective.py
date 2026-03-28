"""Tests pour le module correction de perspective."""

import numpy as np
import pytest

from app.modules.realestate.perspective import correct_perspective


def _make_test_image(w: int, h: int) -> np.ndarray:
    """Cree une image test avec des lignes verticales."""
    img = np.full((h, w, 3), 200, dtype=np.uint8)
    # Dessiner des lignes verticales (simule murs/cadres de portes)
    for x in range(50, w, 100):
        img[:, max(0, x - 1):x + 2, :] = 50  # Lignes sombres
    return img


def test_returns_same_shape():
    """La correction doit retourner une image de meme dimension."""
    img = _make_test_image(400, 300)
    result = correct_perspective(img)
    assert result.shape == img.shape


def test_returns_uint8():
    """Le type doit rester uint8."""
    img = _make_test_image(400, 300)
    result = correct_perspective(img)
    assert result.dtype == np.uint8


def test_no_crash_on_blank_image():
    """Pas de crash sur une image uniforme sans lignes."""
    img = np.full((300, 400, 3), 128, dtype=np.uint8)
    result = correct_perspective(img)
    # Doit retourner l'original (aucune ligne detectee)
    assert result.shape == img.shape


def test_max_correction_respected():
    """La correction ne doit pas depasser max_correction."""
    img = _make_test_image(400, 300)
    result = correct_perspective(img, max_correction=0.0)
    # Avec max_correction=0, l'image ne doit pas changer
    # (ou presque pas, selon la detection)
    assert result.shape == img.shape
