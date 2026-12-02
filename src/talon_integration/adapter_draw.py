"""
Draw dispatch for MouseClockTalonAdapter.

Routes canvas draw calls to the correct mode renderer.
No Talon registrations — pure utility.
"""

from talon import cron, ctrl

from ..core import config
from ..core.config import get_fade_style_for_mode
from ..core.mode_config import get_mode_config
from ..rendering.colors import get_color
from ..rendering.canvas import draw_mouse_clock
from ..rendering.drawing.point_labels import draw_point_labels
from ..features.clock_letters import draw_clock_letters_overlay
from ..features.dense_grid import draw_dense_grid_overlay
from ..core.constants import DISPLAY_MODE_CLOCK_LETTERS, DISPLAY_MODE_DENSE_GRID


def draw_dispatch(adapter, canvas_obj):
    """Draw callback dispatcher. Mode determines what is drawn.

    Args:
        adapter: MouseClockTalonAdapter instance
        canvas_obj: Talon canvas object being drawn
    """
    # Interpolate radius toward target for smooth animation
    still_animating = adapter.core.update_radius_animation()

    # Draw based on current mode - single source of truth
    if adapter._display_mode == DISPLAY_MODE_CLOCK_LETTERS:
        rect = canvas_obj.rect
        screen_rect = (rect.x, rect.y, rect.x + rect.width, rect.y + rect.height)
        draw_clock_letters_overlay(
            canvas_obj, screen_rect,
            alpha=adapter._alpha,
            pending_letter=adapter.core.pending_letter,
            pending_color=adapter.core.pending_color,
            pending_shape=getattr(adapter.core, "pending_shape", None),
            wave_state=adapter._wave_state,
        )
    elif adapter._display_mode == DISPLAY_MODE_DENSE_GRID:
        mx, my = ctrl.mouse_pos()
        draw_dense_grid_overlay(
            canvas_obj,
            mx,
            my,
            alpha=adapter._alpha,
            wave_state=adapter._wave_state,
        )
    else:
        # Default: circles
        draw_mouse_clock(
            canvas_obj,
            adapter.core.center_x,
            adapter.core.center_y,
            adapter.core.radius,
            [get_color(c) for c in get_mode_config("circles", "colors")],
            config.COLOR_ACTIVE,
            config.COLOR_TEXT
        )

    # Draw point labels if visible (recent history + named pins)
    if adapter.points_visible:
        display_points = adapter.point_manager.get_display_points()
        if display_points:
            draw_point_labels(canvas_obj, display_points, adapter._alpha)

    # Schedule next frame if animating (~30fps; 16ms was too demanding for Talon canvas)
    if still_animating and adapter.active_canvas:
        cron.after("33ms", lambda: adapter.active_canvas.freeze())

    # Ticker fade mode: keep canvas live at 10Hz independent of FadeAnimator.
    # The ticker drives per-row opacity over wall-clock time, so we need a
    # refresh loop even when nothing else is animating.
    if (not still_animating
            and adapter.active_canvas
            and get_fade_style_for_mode(adapter._display_mode) == "ticker"):
        cron.after(
            "100ms",
            lambda: adapter.active_canvas and adapter.active_canvas.freeze(),
        )
