"""
Pure-Python helpers for mouse clock movement actions.

Extracted from actions_move.py — no Talon Module/Context registrations here.
"""

from talon import ctrl

from ..core.logger import log_info, log_warning


def apply_dense_grid_delta(mouse_clock, sign: int, label: str) -> bool:
    """Apply (or reverse) the last dense-grid move delta. sign=+1 repeats, -1 reverses.

    Returns True if a move was performed. False means no delta was recorded.
    """
    dx, dy = mouse_clock.core.last_dense_grid_delta
    if dx == 0.0 and dy == 0.0:
        log_warning(f"[{label}] No dense grid delta to apply")
        return False
    cur_x, cur_y = ctrl.mouse_pos()
    new_x, new_y = cur_x + sign * dx, cur_y + sign * dy
    mouse_clock.move_mouse(new_x, new_y)
    log_info(f"[{label}] Dense grid delta ({sign*dx:.0f}, {sign*dy:.0f}) -> ({new_x:.0f}, {new_y:.0f})")
    return True


def _check_repeat_and_recenter(mouse_clock, letters, colors, label="mouse_clock",
                               require_both=False):
    """Check if (letters, colors) matches last command; if so, recenter. Returns True if repeat."""
    if require_both and not (letters and colors):
        return False
    command = (letters, colors)
    if mouse_clock.core.last_command == command:
        log_info(f"[{label}] Repeat detected - recentering")
        mouse_clock.get_mouse_position()
        mouse_clock.refresh_canvases()
        return True
    return False


def _resolve_partial_input(core, letters, colors, display_mode, refresh_fn):
    """Resolve partial letter/color input. Returns (letters, colors) or None for early return."""
    def _complete(l, c):
        core.pending_letter = core.pending_color = None
        core.last_move_was_partial = False
        return l, c

    def _store_pending(which, value):
        core.pending_letter = value if which == 'letter' else None
        core.pending_color = value if which == 'color' else None
        core.last_move_was_partial = True
        log_info(f"[{display_mode}] Stored pending {which}: {value}")
        refresh_fn()
        return None

    if letters and colors:
        return _complete(letters, colors)
    if letters:
        if core.pending_color is not None:
            return _complete(letters, core.pending_color)
        return _store_pending('letter', letters)
    if colors:
        if core.pending_letter is not None:
            return _complete(core.pending_letter, colors)
        return _store_pending('color', colors)
    log_warning("[clock_letters] Need at least a letter or color for targeting")
    return None
