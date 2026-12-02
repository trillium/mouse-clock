"""
Talon screen and mouse position helpers.

Thin functional wrappers around `talon.ctrl` and `talon.ui` that the
adapter uses for screen-rect resolution and mouse-cursor reads.
Extracted so adapter.py stays focused on orchestration and so these
Talon-coupled bits live in one place we can stub in tests.

This module imports only from `talon` and `..core.config`; it must
not import from `adapter.py`.
"""

from typing import Optional, Tuple

from talon import ctrl, ui

from ..core import config


# Screen rectangle as (x0, y0, x1, y1) in screen coordinates.
ScreenRect = Tuple[float, float, float, float]


def resolve_screen(current: Optional[object]) -> Optional[object]:
    """Return a Talon screen object, falling back to the primary screen.

    Args:
        current: A previously cached Talon screen, or None to re-resolve.

    Returns:
        The cached screen if non-None; otherwise the first available screen
        from `ui.screens()`, or None if no screens are available.
    """
    if current is not None:
        return current
    screens = ui.screens()
    return screens[0] if screens else None


def screen_rect(screen: Optional[object]) -> ScreenRect:
    """Return the bounds of a Talon screen as (x0, y0, x1, y1).

    Falls back to (0, 0, DEFAULT_SCREEN_WIDTH, DEFAULT_SCREEN_HEIGHT)
    when no screen is available — matches the legacy adapter.py behavior.

    Args:
        screen: A Talon screen object (anything with a `.rect` exposing
            `x`, `y`, `width`, `height`), or None for the fallback.
    """
    if screen is None:
        return (0.0, 0.0, float(config.DEFAULT_SCREEN_WIDTH), float(config.DEFAULT_SCREEN_HEIGHT))
    rect = screen.rect
    return (rect.x, rect.y, rect.x + rect.width, rect.y + rect.height)


def mouse_position() -> Tuple[float, float]:
    """Return the current mouse cursor position as (x, y).

    Pure passthrough to `talon.ctrl.mouse_pos()` — centralized so the
    adapter doesn't have to import `ctrl` just for this one call.
    """
    return ctrl.mouse_pos()
