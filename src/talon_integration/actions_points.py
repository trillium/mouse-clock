"""
Mouse clock interaction point actions — record, recall, pin, show/hide.
"""

from talon import Module, actions
from .instance import get_mouse_clock_instance
from ..core.logger import log_info, log_warning

mod = Module()


@mod.action_class
class PointActions:
    def mouse_clock_record_interaction():
        """Record the current mouse position as an interaction point"""
        mouse_clock = get_mouse_clock_instance()
        mouse_clock.point_manager.record_current_position()

    def mouse_clock_goto_recent(index: int):
        """Move mouse to the Nth most recent interaction point"""
        mouse_clock = get_mouse_clock_instance()
        pos = mouse_clock.point_manager.goto_recent(index)
        if pos is None:
            return
        x, y = pos
        mouse_clock.move_mouse(x, y)
        # Close clock if active
        if mouse_clock.active:
            actions.user.mouse_clock_close()

    def mouse_clock_goto_symbol(shape: str, color: str = "default"):
        """Move mouse to a pin identified by shape and optional color"""
        mouse_clock = get_mouse_clock_instance()
        pos = mouse_clock.point_manager.goto_symbol(shape, color)
        if pos is None:
            return
        x, y = pos
        mouse_clock.move_mouse(x, y)
        if mouse_clock.active:
            actions.user.mouse_clock_close()

    def mouse_clock_pin_point(index: int):
        """Pin a recent interaction point with auto-assigned symbol"""
        mouse_clock = get_mouse_clock_instance()
        key = mouse_clock.point_manager.pin_point(index)
        if key is not None and mouse_clock.points_visible:
            mouse_clock.refresh_canvases()

    def mouse_clock_unpin_symbol(shape: str, color: str = "default"):
        """Remove a pin by its shape and optional color"""
        mouse_clock = get_mouse_clock_instance()
        mouse_clock.point_manager.unpin(shape, color)
        if mouse_clock.points_visible:
            mouse_clock.refresh_canvases()

    def mouse_clock_show_points():
        """Show interaction point labels on the overlay"""
        mouse_clock = get_mouse_clock_instance()
        mouse_clock.points_visible = True
        log_info("[points] Points overlay enabled")
        if mouse_clock.active:
            mouse_clock.refresh_canvases()
        else:
            mouse_clock.setup()
            mouse_clock.show()

    def mouse_clock_hide_points():
        """Hide interaction point labels from the overlay"""
        mouse_clock = get_mouse_clock_instance()
        mouse_clock.points_visible = False
        log_info("[points] Points overlay disabled")
        if mouse_clock.active:
            mouse_clock.refresh_canvases()
