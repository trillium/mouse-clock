"""
Canvas show/close lifecycle for MouseClockTalonAdapter.

Pulled out of adapter.py so that file can stay focused on orchestration
(mode management, mouse control, fade-state reconciliation) rather than
the mechanics of registering/unregistering draw callbacks and starting
the right pulse animation per fade style.

Follows the same convention as adapter_canvas.py and adapter_draw.py:
module-level functions that take the adapter instance as the first
argument and mutate its state directly.
"""

from talon import cron, ctrl

from ..core.config import get_setting, get_fade_style_for_mode
from ..core.constants import DISPLAY_MODE_CLOCK_LETTERS, DISPLAY_MODE_DENSE_GRID
from ..core.logger import log_info, log_debug, log_state
from ..input.guards import set_overlay_active, set_overlay_inactive


# Fallback redraw cadence used when a mouse-tracked view (dense_grid) has
# animation disabled. Without the FadeAnimator pulse driving canvas freezes,
# we need a separate ~30fps redraw loop so the grid keeps re-centering on
# the cursor. Matches the cron.after("33ms") rhythm in adapter_draw.py.
_STATIC_REDRAW_INTERVAL = "33ms"


def _animation_enabled(mode: str) -> bool:
    """Return True iff this view's `<mode>_animation` setting is enabled.
    Defaults to True so views opt OUT rather than opt IN — preserves prior
    pulse behavior for any view that hasn't been explicitly toggled."""
    return bool(get_setting(f"{mode}_animation", True))


def _start_static_redraw(adapter):
    """Begin a ~30fps redraw cron so dense_grid still tracks the mouse when
    its FadeAnimator pulse is disabled. Idempotent."""
    if getattr(adapter, "_static_redraw_job", None) is None:
        adapter._static_redraw_job = cron.interval(
            _STATIC_REDRAW_INTERVAL,
            lambda: adapter.active and adapter.refresh_canvases(),
        )


def _stop_static_redraw(adapter):
    """Cancel the fallback redraw cron. Idempotent."""
    job = getattr(adapter, "_static_redraw_job", None)
    if job is not None:
        cron.cancel(job)
        adapter._static_redraw_job = None


def reconfigure_fade(adapter):
    """Apply the correct FadeAnimator config for the current fade style.

    Safe to call whether the overlay is showing or not. Stops any existing
    pulse before applying the new config so callers never end up with two
    opacity systems (e.g. cascade pulse + ticker per-row fade) running at
    the same time.
    """
    adapter._fade_animator.stop()
    _stop_static_redraw(adapter)
    mode = adapter._display_mode
    fade_style = get_fade_style_for_mode(mode)

    # Per-view opt-out via `<mode>_animation`. False => static 255 alpha,
    # no pulse, no wave sweep. For mouse-tracked views (dense_grid) we
    # also start a fallback redraw cron so the grid still tracks the cursor.
    if not _animation_enabled(mode):
        adapter._alpha = 255
        adapter._fade_animator.alpha = 255
        adapter._wave_state = None
        if mode == DISPLAY_MODE_DENSE_GRID:
            _start_static_redraw(adapter)
        return

    if fade_style == "ticker":
        # Ticker controls per-row opacity itself; the base alpha must stay
        # at 255 so the FadeAnimator doesn't fight the per-row fade.
        adapter._alpha = 255
        adapter._wave_state = None
    elif fade_style == "cascade":
        adapter._fade_animator.pulse(
            min_alpha=int(get_setting("cascade_min_alpha", 100)),
            max_alpha=255,
            fade_out_ms=int(get_setting("cascade_sweep_ms", 2500)),
            fade_in_ms=int(get_setting("cascade_sweep_ms", 2500)),
            delay_at_min_ms=0,
        )
    else:
        adapter._fade_animator.pulse(
            min_alpha=80,
            max_alpha=255,
            fade_out_ms=4000,
            fade_in_ms=1000,
            delay_at_min_ms=2000,
        )


def on_fade_out_complete(adapter):
    """Tear down the canvases after a fade-out animation finishes.

    Unregisters the draw callback on every canvas, closes it, resets the
    adapter's canvas bookkeeping, and clears the overlay-active flag.
    """
    for canvas_obj in adapter.canvases:
        canvas_obj.unregister("draw", adapter.draw)
        canvas_obj.close()
    adapter.canvases = []
    adapter.active_canvas = None
    adapter.active = False
    set_overlay_inactive("mouse_clock")
    log_debug("Canvases closed")


def show(adapter):
    """Show the mouse clock on all canvases with a fade-in pulse.

    No-op when the adapter is already active. Captures the cursor
    position as the wave origin so later wave/cascade fades sweep
    outward from where the user invoked the overlay.
    """
    log_state("show", active=adapter.active, canvases=len(adapter.canvases))
    if adapter.active:
        return
    # Capture cursor position as wave origin
    mx, my = ctrl.mouse_pos()
    adapter._wave_origin_x = mx
    adapter._wave_origin_y = my
    # Start at full opacity, then pulse down
    adapter._alpha = 255
    for canvas_obj in adapter.canvases:
        canvas_obj.register("draw", adapter.draw)
        canvas_obj.freeze()
    adapter.active = True
    set_overlay_active("mouse_clock")
    # Start pulsing animation — cascade mode uses symmetric timing so the
    # wave sweeps at the same speed in both directions.
    adapter._fade_animator.alpha = 255
    reconfigure_fade(adapter)
    log_info(f"Clock shown, mode={adapter._display_mode}")


def close(adapter):
    """Close the mouse clock instantly.

    Stops any in-flight pulse animation, clears the wave state, and
    tears down the canvases immediately (no fade-out for `close()` — the
    fade-out path is for animated transitions, not user-requested closes).
    """
    log_state("close", active=adapter.active, canvases=len(adapter.canvases))
    # Stop any animations
    adapter._fade_animator.stop_pulse()
    _stop_static_redraw(adapter)
    adapter._wave_state = None

    # If we have canvases, close them immediately
    if adapter.canvases:
        on_fade_out_complete(adapter)
    else:
        adapter.active = False
    log_info("Clock closed")
