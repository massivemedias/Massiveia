"""
Massive IA - Module Stickers
Pipeline : contour -> stroke (fond perdu) -> shader (effet visuel).
"""

from app.modules.stickers.contour import extract_alpha_contour, contour_to_mask
from app.modules.stickers.stroke import generate_stroke, generate_die_cut_path
from app.modules.stickers.shader import apply_shader

__all__ = [
    "extract_alpha_contour",
    "contour_to_mask",
    "generate_stroke",
    "generate_die_cut_path",
    "apply_shader",
]
