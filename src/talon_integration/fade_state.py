"""
View-level wave/cascade fade state construction.

Centralizes the logic that turns the active view's fade policy
(uniform vs. wave vs. cascade) into either a WaveState instance
(passed to renderers each frame) or None (uniform — renderers fall
through to the cheap base-alpha path).

Both `wave` and `cascade` styles share the same WaveState — they
just consume different fields downstream. The renderer decides
which sampler (radial vs. vertical scroll) to invoke based on its
own per-view setting.

This module imports only from `..rendering.wave` and `..core.config`;
it must not import from `adapter.py` (which depends on it).
"""

from typing import Optional

from ..core.config import get_setting, get_fade_style_for_mode
from ..rendering.wave import WaveState, build_wave_state


# Fade styles that require a WaveState; all others are treated as uniform.
_WAVE_STYLES = ("wave", "cascade")

# Defaults mirror the historical inline `getattr(...)` fallbacks in
# adapter.py so behavior is preserved exactly when the animator hasn't
# initialized its pulse fields yet.
_DEFAULT_PULSE_MIN = 80
_DEFAULT_PULSE_MAX = 255
_DEFAULT_WAVE_WIDTH = 0.3


def build_view_wave_state(
    display_mode: str,
    alpha: int,
    fade_animator,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> Optional[WaveState]:
    """Build a WaveState for the active view, or None if the view is uniform.

    Args:
        display_mode: The current display mode identifier (drives fade style).
        alpha: The current overlay alpha (0-255).
        fade_animator: The FadeAnimator instance; read for pulse target/min/max.
            Uses `getattr` with defaults so partially-initialized animators
            don't blow up callers (matches adapter.py's prior behavior).
        origin_x: Wave origin X in screen coordinates.
        origin_y: Wave origin Y in screen coordinates.

    Returns:
        A WaveState instance when the active view's fade style is "wave" or
        "cascade"; otherwise None (uniform fade — renderers use base alpha).
    """
    style = get_fade_style_for_mode(display_mode)
    if style not in _WAVE_STYLES:
        return None

    return build_wave_state(
        alpha=alpha,
        target_alpha=getattr(fade_animator, "_target_alpha", alpha),
        pulse_min=getattr(fade_animator, "_pulse_min", _DEFAULT_PULSE_MIN),
        pulse_max=getattr(fade_animator, "_pulse_max", _DEFAULT_PULSE_MAX),
        origin_x=origin_x,
        origin_y=origin_y,
        wave_width=get_setting("wave_width", _DEFAULT_WAVE_WIDTH),
    )
