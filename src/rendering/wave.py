"""
Wave opacity animation for mouse-clock overlays.

Computes per-element alpha based on distance from a wave front
that sweeps outward from the cursor position. Used as an optional
fade style alongside the default uniform fade.
"""

import math
from dataclasses import dataclass
from typing import Optional


@dataclass
class WaveState:
    """Snapshot of wave animation state passed to renderers each frame.

    Attributes:
        progress: Overall animation progress 0.0-1.0
        origin_x: Wave origin X (cursor position at show time)
        origin_y: Wave origin Y (cursor position at show time)
        wave_width: Transition band as fraction of max distance (0.0-1.0)
        phase: "fade_out" or "fade_in"
    """
    progress: float
    origin_x: float
    origin_y: float
    wave_width: float = 0.3
    phase: str = "fade_out"


def wave_alpha_radial(
    elem_x: float,
    elem_y: float,
    state: WaveState,
    max_distance: float,
) -> float:
    """Compute per-element alpha multiplier for a radial wave.

    The wave ripples outward from (origin_x, origin_y). Elements closer
    to the origin are affected first.

    Args:
        elem_x: Element X position on screen
        elem_y: Element Y position on screen
        state: Current wave animation state
        max_distance: Maximum possible distance (screen diagonal)

    Returns:
        0.0-1.0 multiplier for this element's alpha
    """
    if max_distance <= 0:
        return 1.0

    dist = math.hypot(elem_x - state.origin_x, elem_y - state.origin_y)
    pos = dist / max_distance  # normalise to 0-1

    # Wave front position — extends beyond 0-1 to allow full sweep
    width = max(state.wave_width, 0.01)
    front = state.progress * (1.0 + width) - width

    dist_from_front = pos - front

    if state.phase == "fade_out":
        # Fading out: elements behind front become transparent
        if dist_from_front < 0:
            return 0.0  # already passed — transparent
        elif dist_from_front > width:
            return 1.0  # not yet reached — fully opaque
        else:
            return dist_from_front / width  # ramp within wave
    else:
        # Fading in: elements behind front become opaque
        if dist_from_front < 0:
            return 1.0  # already passed — opaque
        elif dist_from_front > width:
            return 0.0  # not yet reached — transparent
        else:
            return 1.0 - (dist_from_front / width)


def build_wave_state(
    alpha: int,
    target_alpha: int,
    pulse_min: int,
    pulse_max: int,
    origin_x: float,
    origin_y: float,
    wave_width: float = 0.3,
) -> WaveState:
    """Build a WaveState from current FadeAnimator values.

    Maps the scalar alpha position within the pulse range to a
    progress value and determines the phase direction.

    Args:
        alpha: Current alpha value (0-255)
        target_alpha: FadeAnimator's current target
        pulse_min: Pulse minimum alpha
        pulse_max: Pulse maximum alpha
        origin_x: Wave origin X (cursor pos at show time)
        origin_y: Wave origin Y (cursor pos at show time)
        wave_width: Transition band fraction (0.0-1.0)
    """
    span = pulse_max - pulse_min if pulse_max > pulse_min else 1
    if alpha >= pulse_max:
        progress = 0.0
        phase = "fade_out"
    elif alpha <= pulse_min:
        progress = 1.0
        phase = "fade_out"
    elif target_alpha <= pulse_min:
        progress = (pulse_max - alpha) / span
        phase = "fade_out"
    else:
        progress = (alpha - pulse_min) / span
        phase = "fade_in"
    return WaveState(
        progress=progress,
        origin_x=origin_x,
        origin_y=origin_y,
        wave_width=wave_width,
        phase=phase,
    )


def wave_alpha_cascade(
    elem_y: float,
    state: WaveState,
    grid_top: float,
    grid_height: float,
) -> float:
    """Compute per-element alpha multiplier for a vertical cascade wave.

    A smooth gradient sweeps from floor→full (top→bottom) and back, cycling
    continuously. Only a half cosine cycle spans the grid height at any moment,
    so the gradient is always monotonic — no alternating bright/dark bands.
    Minimum multiplier is 0.3 so all content stays readable.

    Args:
        elem_y: Element Y position on screen
        state: Current wave animation state (progress 0-1 drives the sweep)
        grid_top: Top Y coordinate of the grid
        grid_height: Total height of the grid
    """
    if grid_height <= 0:
        return 1.0
    FLOOR = 0.3
    y_norm = max(0.0, min(1.0, (elem_y - grid_top) / grid_height))
    # Complementary cosine: top and bottom sum to ≤ 1.0, so they can never
    # both exceed 0.5. At progress=0: top=1.0, bottom=FLOOR. At progress=0.5:
    # top=FLOOR, bottom=1.0. Crossover (progress=0.25/0.75) lands both at
    # exactly 0.5 for one frame — never simultaneously above 0.5.
    phase = math.cos(2 * math.pi * state.progress)
    top_val = max(FLOOR, 0.5 + 0.5 * phase)
    bottom_val = max(FLOOR, 0.5 - 0.5 * phase)
    return top_val + (bottom_val - top_val) * y_norm


def compute_element_alpha(
    base_alpha: int,
    elem_x: float,
    elem_y: float,
    wave_state: Optional[WaveState],
    max_distance: float,
) -> int:
    """Convenience: multiply base_alpha by wave multiplier.

    If wave_state is None (uniform mode), returns base_alpha unchanged.
    """
    if wave_state is None:
        return base_alpha
    multiplier = wave_alpha_radial(elem_x, elem_y, wave_state, max_distance)
    return int(base_alpha * multiplier)


def compute_element_alpha_cascade(
    base_alpha: int,
    elem_y: float,
    wave_state: Optional[WaveState],
    grid_top: float,
    grid_height: float,
) -> int:
    """Cascade variant: alpha varies by Y position only, scrolling top-to-bottom."""
    if wave_state is None:
        return base_alpha
    multiplier = wave_alpha_cascade(elem_y, wave_state, grid_top, grid_height)
    return int(base_alpha * multiplier)
