"""
Shared color utilities for feature modules.

Extracted from clock_letters/render.py and dense_grid/render.py so the
"is this color dark enough to need a light background?" check has a single
definition. Pure delegation to rendering.colors primitives — no Talon imports.
"""

from ...rendering.colors import parse_hex_color, relative_luminance


def is_dark_color(color_hex: str) -> bool:
    """Return True if color is very dark (luminance < 0.05 — needs light background for readability)."""
    try:
        r, g, b, _ = parse_hex_color(color_hex)
        return relative_luminance(r, g, b) < 0.05
    except (ValueError, IndexError):
        return False
