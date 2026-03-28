"""Tests pour le module white balance."""

import numpy as np
import pytest

from app.modules.realestate.white_balance import correct_white_balance


def _make_tinted_image(tint_bgr: tuple[int, int, int]) -> np.ndarray:
    """Cree une image avec une dominante de couleur."""
    img = np.full((100, 100, 3), 128, dtype=np.uint8)
    img[:, :, 0] = tint_bgr[0]  # B
    img[:, :, 1] = tint_bgr[1]  # G
    img[:, :, 2] = tint_bgr[2]  # R
    return img


def test_grey_world_returns_same_shape():
    """Le resultat doit avoir la meme forme que l'entree."""
    img = _make_tinted_image((180, 100, 100))
    result = correct_white_balance(img, algorithm="grey_world")
    assert result.shape == img.shape
    assert result.dtype == np.uint8


def test_grey_world_reduces_tint():
    """Grey World doit reduire la dominante bleue."""
    img = _make_tinted_image((200, 100, 100))  # Forte dominante bleue
    result = correct_white_balance(img, algorithm="grey_world")
    # Les moyennes des canaux doivent etre plus proches apres correction
    b_mean = result[:, :, 0].mean()
    g_mean = result[:, :, 1].mean()
    r_mean = result[:, :, 2].mean()
    spread = max(b_mean, g_mean, r_mean) - min(b_mean, g_mean, r_mean)
    assert spread < 50  # Beaucoup moins que le spread original de 100


def test_max_white_returns_same_shape():
    """Max White doit retourner la meme forme."""
    img = _make_tinted_image((150, 120, 100))
    result = correct_white_balance(img, algorithm="max_white")
    assert result.shape == img.shape


def test_invalid_algorithm_raises():
    """Un algorithme inconnu doit lever une erreur."""
    img = _make_tinted_image((128, 128, 128))
    with pytest.raises(ValueError, match="Algorithme WB inconnu"):
        correct_white_balance(img, algorithm="not_a_real_algo")
