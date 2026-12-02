"""
Typeface loading and caching for the clock letters overlay.

Resolves the configured monospace font family (via get_font_family()) to a
platform-specific font file path, loads it through skia, and memoizes both
successful loads and negative results so per-frame draw calls stay cheap.
"""

import os
import platform

from .config import get_font_family


# Monospace font path lookup by family name, per-platform. Used by _get_typeface()
# to resolve get_font_family() (e.g. "Menlo") to an actual font file that
# Typeface.from_file can load. Add entries here when supporting new font families.
_FONT_PATHS_DARWIN: dict = {
    "Menlo": "/System/Library/Fonts/Menlo.ttc",
    "Monaco": "/System/Library/Fonts/Monaco.ttf",
}

# Module-level cache of {family_name: skia.Typeface or None}. Typeface.from_file
# is non-trivial; we only want to call it once per family across all frames.
# A None value is cached as a negative result so we don't retry a missing file
# 26 * 9 times per frame.
_typeface_cache: dict = {}


def _get_typeface():
    """Return a skia Typeface for the configured monospace font, or None.

    Resolves get_font_family() to a font file path via _FONT_PATHS_<platform>
    and loads it with Typeface.from_file. Result is cached at module scope —
    both successful loads and negative results (missing file, import failure)
    are memoized so per-frame draw calls stay cheap.
    """
    family = get_font_family()
    if family in _typeface_cache:
        return _typeface_cache[family]

    try:
        from talon.skia.typeface import Typeface
    except ImportError:
        _typeface_cache[family] = None
        return None

    if platform.system() == "Darwin":
        path = _FONT_PATHS_DARWIN.get(family)
    else:
        path = None

    if not path or not os.path.exists(path):
        _typeface_cache[family] = None
        return None

    try:
        _typeface_cache[family] = Typeface.from_file(path, 0)
    except Exception:
        _typeface_cache[family] = None
    return _typeface_cache[family]
