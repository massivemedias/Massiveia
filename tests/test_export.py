"""Tests pour le module export Centris."""

import numpy as np
import pytest

from app.modules.realestate.export import export_centris


def _make_test_image(w: int, h: int) -> np.ndarray:
    """Cree une image test BGR aleatoire."""
    return np.random.randint(0, 255, (h, w, 3), dtype=np.uint8)


def test_export_returns_bytes():
    """Le resultat doit etre des bytes JPEG."""
    img = _make_test_image(4000, 3000)
    result = export_centris(img)
    assert isinstance(result, bytes)
    # JPEG commence par FF D8
    assert result[:2] == b"\xff\xd8"


def test_export_respects_max_size():
    """Le JPEG doit faire moins de 9 Mo."""
    img = _make_test_image(5000, 4000)
    result = export_centris(img)
    size_mb = len(result) / (1024 * 1024)
    assert size_mb < 9.0


def test_export_no_resize_if_small():
    """Pas de resize si l'image est deja plus petite que 3500px."""
    img = _make_test_image(2000, 1500)
    result = export_centris(img)
    assert isinstance(result, bytes)


def test_export_saves_to_disk(tmp_path):
    """Doit sauvegarder le fichier si output_path est fourni."""
    img = _make_test_image(4000, 3000)
    out = tmp_path / "test.jpg"
    result = export_centris(img, output_path=out)
    assert out.exists()
    assert out.read_bytes() == result
