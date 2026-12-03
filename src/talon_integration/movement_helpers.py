"""
Pure-Python helpers for mouse clock movement actions.

Extracted from actions_move.py — no Talon Module/Context registrations here.
"""

from talon import ctrl

from ..core.logger import log_info, log_warning
from ..core.constants import DISPLAY_MODE_DENSE_GRID
from ..features.clock_letters.axis_targeting import get_axis_target
from ..features.dense_grid.targeting import get_dense_grid_axis_target


def record_dense_grid_move(core, origin, target):
    """Remember a dense-grid move so repeat/reverse can act on it.

    origin is the pointer position (panel centre) the move started from.
    """
    core.last_dense_grid_origin = (origin[0], origin[1])
    core.last_dense_grid_delta = (target[0] - origin[0], target[1] - origin[1])


def apply_dense_grid_delta(mouse_clock, sign: int, label: str) -> bool:
    """Repeat (+1) or reverse (-1) the last dense-grid move.

    Repeat adds the delta to the pointer. Reverse lands on the mirror image of the
    last target about the panel centre the move started from (origin - delta), so
    the pointer ends up on the opposite side of the panel, not back where it began.
    After a reverse the origin is rebased onto the new position, so a repeated reverse
    keeps stepping by the delta, like repeat does, instead of landing on the same spot.

    Returns True if a move was performed. False means no delta was recorded.
    """
    dx, dy = mouse_clock.core.last_dense_grid_delta
    if dx == 0.0 and dy == 0.0:
        log_warning(f"[{label}] No dense grid delta to apply")
        return False
    origin = getattr(mouse_clock.core, "last_dense_grid_origin", None)
    if sign < 0 and origin is not None:
        new_x, new_y = origin[0] - dx, origin[1] - dy
    else:
        cur_x, cur_y = ctrl.mouse_pos()
        new_x, new_y = cur_x + sign * dx, cur_y + sign * dy
    mouse_clock.move_mouse(new_x, new_y)
    if sign < 0:
        mouse_clock.core.last_dense_grid_origin = (new_x, new_y)
    log_info(f"[{label}] Dense grid -> ({new_x:.0f}, {new_y:.0f})")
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


def _resolve_partial_input(mouse_clock, letters, colors, display_mode,
                           directions=None, target_dash=False):
    """Resolve letter-only / color-only input. Returns (letters, colors), or None when handled.

    A bare axis word moves the mouse at once along that axis (several words on one
    axis go to their midpoint) and is flagged partial so the pipeline does not advance.
    A pending value stored by activate_with_pending still completes with the other axis.
    """
    core = mouse_clock.core

    def _complete(l, c):
        core.pending_letter = core.pending_color = None
        core.last_move_was_partial = False
        return l, c

    if letters and colors:
        return _complete(letters, colors)
    if letters and core.pending_color is not None:
        return _complete(letters, core.pending_color)
    if colors and core.pending_letter is not None:
        return _complete(core.pending_letter, colors)
    if not (letters or colors):
        log_warning("[clock_letters] Need at least a letter or color for targeting")
        return None

    if display_mode == DISPLAY_MODE_DENSE_GRID:
        # Dense panel is centred on the pointer: use its own geometry, not the screen's
        target = get_dense_grid_axis_target(ctrl.mouse_pos(), letters, colors)
    else:
        target = get_axis_target(mouse_clock.get_screen_rect(), ctrl.mouse_pos(),
                                 letters, colors, directions, target_dash)
    core.pending_letter = core.pending_color = None
    core.last_move_was_partial = True
    if display_mode == DISPLAY_MODE_DENSE_GRID:
        record_dense_grid_move(core, ctrl.mouse_pos(), target)
    mouse_clock.move_mouse(*target)
    log_info(f"[{display_mode}] Axis move {letters} x {colors} -> ({target[0]:.0f}, {target[1]:.0f})")
    return None
