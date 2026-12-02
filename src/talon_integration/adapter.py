"""
MouseClockTalonAdapter - Talon-specific wrapper around core mouse clock logic.

Handles mode management, mouse control, show/close, and delegates canvas
setup to adapter_canvas and draw dispatch to adapter_draw.
"""

from typing import List, Optional
from talon import ctrl

from ..core.config import get_setting, set_setting
from ..core.mouse_clock import MouseClockCore
from ..core.point_store import PointStore
from ..core.point_manager import PointManager
from ..core.logger import log_info, log_mode_change, log_tags, initialize_logger
from ..rendering.animation import FadeAnimator
from ..rendering.wave import WaveState
from ..core.constants import DISPLAY_MODE_CIRCLES, DISPLAY_MODE_CLOCK_LETTERS, DISPLAY_MODE_DENSE_GRID
from .fade_state import build_view_wave_state
from .screen import resolve_screen, screen_rect, mouse_position

# Map modes to their required tags
MODE_TAGS = {
    DISPLAY_MODE_CIRCLES: ["user.mouse_clock_showing"],
    DISPLAY_MODE_CLOCK_LETTERS: ["user.mouse_clock_showing"],
    DISPLAY_MODE_DENSE_GRID: ["user.mouse_clock_showing"],
}


class MouseClockTalonAdapter:
    """Talon-specific adapter wrapping MouseClockCore with canvas, mouse, and screen handling."""

    def __init__(self):
        # Initialize a new log file for this instance
        log_file = initialize_logger()
        log_info(f"MouseClockTalonAdapter instance created")
        log_info(f"Logging to: {log_file}")

        self.core = MouseClockCore()
        self.point_manager = PointManager(PointStore())
        self.points_visible = False
        self.screen = None
        self.active_canvas = None
        self.canvases = []
        self.active = False
        self._display_mode = get_setting("display_mode", DISPLAY_MODE_CLOCK_LETTERS)
        self._alpha = 255  # Current overlay alpha (0-255)
        self._fade_animator = FadeAnimator(
            on_update=self._on_fade_update,
            on_complete=None,
            frame_interval_ms=int(get_setting("poll_interval_ms", 16))
        )
        # Wave/cascade fade state — built each tick when the active view's
        # fade style is "wave" or "cascade"; None when uniform.
        self._wave_state = None  # type: Optional[WaveState]
        self._wave_origin_x = 0.0
        self._wave_origin_y = 0.0
        # Fallback redraw cron handle for views with `<mode>_animation`
        # disabled but that still need mouse-tracked redraws (dense_grid).
        # Owned by adapter_lifecycle's _start_static_redraw / _stop_static_redraw.
        self._static_redraw_job = None

    def get_display_mode(self) -> str:
        """Get current display mode."""
        return self._display_mode

    def refresh_canvases(self):
        """Trigger a redraw on all canvases."""
        if self.active:
            for canvas_obj in self.canvases:
                canvas_obj.freeze()

    def set_mode(self, mode: str, set_tags_fn=None):
        """Set display mode and update tags."""
        if mode not in MODE_TAGS:
            log_info(f"Unknown mode: {mode}")
            return

        old_mode = self._display_mode
        self._display_mode = mode
        set_setting("display_mode", mode, persist=True)

        log_mode_change(old_mode, mode)

        # Update tags if function provided
        if set_tags_fn:
            set_tags_fn(MODE_TAGS[mode])
            log_tags(MODE_TAGS[mode])

        # Re-resolve fade state for the new mode so the first frame after a
        # mode switch matches the new view's policy. Without this, a switch
        # from a wave/cascade view to a uniform view (or the reverse) would
        # paint one stale frame before the next fade tick rebuilds state.
        self._reconcile_wave_state_for_mode()

        # Restart the fade animator (or static-redraw fallback) for the new
        # view's animation setting. Without this, switching between views
        # with different `<mode>_animation` values would leave the previous
        # view's pulse / static-redraw running.
        if self.active:
            from . import adapter_lifecycle
            adapter_lifecycle.reconfigure_fade(self)

        # Refresh display
        self.refresh_canvases()

    def get_mouse_position(self) -> tuple[float, float]:
        """Get current mouse position from Talon and update core."""
        mouse_x, mouse_y = mouse_position()
        self.core.update_center(mouse_x, mouse_y)
        return mouse_x, mouse_y

    def get_screen_rect(self) -> tuple[float, float, float, float]:
        """Get the screen rectangle bounds for the current screen."""
        self.screen = resolve_screen(self.screen)
        return screen_rect(self.screen)

    def calculate_mouse_position(
        self,
        letter_list: List[str],
        color_list: List[str],
        is_repeat: bool = False
    ) -> tuple[float, float]:
        """Calculate mouse position using core logic with Talon screen info."""
        screen_rect = self.get_screen_rect()
        return self.core.calculate_mouse_position(
            letter_list,
            color_list,
            is_repeat=is_repeat,
            screen_rect=screen_rect,
            clock_active=self.active
        )

    def setup(self, update_position: bool = True):
        """Set up canvases for all screens."""
        from .adapter_canvas import setup_canvases
        setup_canvases(self, update_position)

    def _reconcile_wave_state_for_mode(self):
        """Sync _wave_state with the active view's fade policy.

        Called after a mode switch so the next draw uses the right policy
        without waiting for the next fade tick. Uses the current _alpha
        (no animator state mutation) so the visible frame is consistent
        with what the animator is already doing.
        """
        self._wave_state = build_view_wave_state(
            display_mode=self._display_mode,
            alpha=self._alpha,
            fade_animator=self._fade_animator,
            origin_x=self._wave_origin_x,
            origin_y=self._wave_origin_y,
        )

    def _on_fade_update(self, alpha: int):
        """Called when fade animation updates alpha.

        Builds a WaveState whenever the active view's fade style needs one.
        Both "wave" (radial) and "cascade" (vertical scroll) read from the
        same WaveState — they just consume different fields. The renderer
        decides which sampler to invoke based on its own per-view setting.
        Uniform mode leaves _wave_state as None so renderers fall through
        to the cheap base-alpha path.
        """
        from .adapter_lifecycle import reconfigure_fade
        from ..core.config import get_fade_style_for_mode
        if get_fade_style_for_mode(self._display_mode) == "ticker":
            # Ticker owns opacity — FadeAnimator should have been stopped already.
            # Guard here catches any rogue tick that fires after stop().
            reconfigure_fade(self)
            return
        self._alpha = alpha
        self._wave_state = build_view_wave_state(
            display_mode=self._display_mode,
            alpha=alpha,
            fade_animator=self._fade_animator,
            origin_x=self._wave_origin_x,
            origin_y=self._wave_origin_y,
        )
        # Trigger redraw on all canvases
        self.refresh_canvases()

    def _on_fade_out_complete(self):
        """Called when fade out animation completes."""
        from . import adapter_lifecycle
        adapter_lifecycle.on_fade_out_complete(self)

    def show(self):
        """Show the mouse clock on all canvases with fade in."""
        from . import adapter_lifecycle
        adapter_lifecycle.show(self)

    def close(self):
        """Close the mouse clock instantly."""
        from . import adapter_lifecycle
        adapter_lifecycle.close(self)

    def draw(self, canvas_obj):
        """Draw callback for Talon canvas. Mode determines what is drawn."""
        from .adapter_draw import draw_dispatch
        draw_dispatch(self, canvas_obj)

    def move_mouse(self, x: float, y: float):
        """Move the mouse to the specified position, saving previous position for undo."""
        current = ctrl.mouse_pos()
        self.core.add_to_history(current[0], current[1])
        ctrl.mouse_move(x, y)
        # Auto-capture interaction point
        self.point_manager.record_interaction(x, y)

    def go_back(self):
        """Revert to the previous mouse position and recenter clock."""
        position = self.core.pop_from_history()
        if position:
            x, y = position
            ctrl.mouse_move(x, y)
            self.core.update_center(x, y)
            self.refresh_canvases()

    def widen_radius(self):
        """Increase the radius of the circle."""
        self.core.widen_radius()
        if self.active and self.active_canvas:
            self.active_canvas.freeze()

    def narrow_radius(self):
        """Decrease the radius of the circle."""
        self.core.narrow_radius()
        if self.active and self.active_canvas:
            self.active_canvas.freeze()

    def set_radius(self, num: int):
        """Set the radius to a specific value and refresh the canvas if active."""
        self.core.set_radius(num)
        if self.active and self.active_canvas:
            self.active_canvas.freeze()

    def clear_state(self):
        """Clear the command state."""
        self.core.clear_state()

    def recenter(self):
        """Recenter the clock at the current mouse position and redraw."""
        self.get_mouse_position()

        # If there was a last command, recalculate and move to the same relative position
        if self.core.last_command and (self.core.last_command[0] or self.core.last_command[1]):
            letters, colors = self.core.last_command
            x, y = self.calculate_mouse_position(letters, colors)
            self.move_mouse(x, y)

        # Redraw all canvases with the new center
        self.refresh_canvases()
