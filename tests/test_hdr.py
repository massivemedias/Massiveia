"""Tests pour le module HDR pipeline."""

import numpy as np
import pytest
import cv2
from pathlib import Path

from app.modules.realestate.hdr_pipeline import (
    align_brackets,
    merge_mertens,
    load_brackets,
)


def _make_bracket(w: int, h: int, brightness: int) -> np.ndarray:
    """Cree une image test avec une luminosite donnee."""
    img = np.full((h, w, 3), brightness, dtype=np.uint8)
    # Ajouter un peu de bruit pour que l'alignement ait quelque chose a faire
    noise = np.random.randint(-20, 20, img.shape, dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def test_merge_mertens_returns_uint8():
    """Le resultat de la fusion Mertens doit etre uint8."""
    brackets = [_make_bracket(200, 150, b) for b in [60, 128, 220]]
    result = merge_mertens(brackets)
    assert result.dtype == np.uint8
    assert result.shape == (150, 200, 3)


def test_merge_mertens_3_brackets():
    """Fusion avec 3 brackets."""
    brackets = [_make_bracket(100, 80, b) for b in [50, 128, 200]]
    result = merge_mertens(brackets)
    assert result.shape[:2] == (80, 100)


def test_merge_mertens_5_brackets():
    """Fusion avec 5 brackets."""
    brackets = [_make_bracket(100, 80, b) for b in [30, 80, 128, 180, 230]]
    result = merge_mertens(brackets)
    assert result.shape[:2] == (80, 100)


def test_align_brackets_preserves_count():
    """L'alignement doit retourner le meme nombre d'images."""
    brackets = [_make_bracket(200, 150, b) for b in [60, 128, 220]]
    aligned = align_brackets(brackets)
    assert len(aligned) == 3


def test_load_brackets_rejects_too_few(tmp_path):
    """Doit refuser moins de 3 brackets."""
    paths = [tmp_path / f"img{i}.jpg" for i in range(2)]
    for p in paths:
        cv2.imwrite(str(p), _make_bracket(100, 80, 128))
    with pytest.raises(ValueError, match="3 a 5"):
        load_brackets(paths)


def test_load_brackets_rejects_too_many(tmp_path):
    """Doit refuser plus de 5 brackets."""
    paths = [tmp_path / f"img{i}.jpg" for i in range(6)]
    for p in paths:
        cv2.imwrite(str(p), _make_bracket(100, 80, 128))
    with pytest.raises(ValueError, match="3 a 5"):
        load_brackets(paths)
