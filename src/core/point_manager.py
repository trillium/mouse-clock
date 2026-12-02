"""
PointManager - Thin wrapper over PointStore for interaction point recording.

All coordinates are absolute screen positions. No window-relative transforms.
"""

from typing import List, Optional, Tuple

from talon import ctrl

from .point_store import PointStore
from .logger import log_info, log_warning


class PointManager:
    """Records interaction points and provides recall by index or symbol."""

    def __init__(self, store: PointStore):
        self._store = store

    # -- recording ----------------------------------------------------------

    def record_interaction(self, x: float, y: float):
        """Record an interaction at absolute screen coords."""
        self._store.record(x, y)
        log_info(f"[points] Recorded interaction at ({x:.0f}, {y:.0f})")

    def record_current_position(self):
        """Record the current mouse position as an interaction point."""
        x, y = ctrl.mouse_pos()
        self.record_interaction(x, y)

    # -- recall by recency --------------------------------------------------

    def goto_recent(self, index: int) -> Optional[Tuple[float, float]]:
        """Get absolute coords for the Nth most recent point (1-indexed)."""
        pos = self._store.get_by_index(index)
        if pos is None:
            log_warning(f"[points] No point at index {index}")
            return None
        log_info(f"[points] Recalled point {index} at ({pos[0]:.0f}, {pos[1]:.0f})")
        return pos

    # -- symbol pins --------------------------------------------------------

    def pin_point(self, index: int) -> Optional[str]:
        """Promote a recent point to a pin with auto-assigned symbol.

        Returns the symbol key, or None if no point or pool exhausted.
        """
        pos = self._store.get_by_index(index)
        if pos is None:
            log_warning(f"[points] No point at index {index} to pin")
            return None
        x, y = pos
        key = self._store.pin(x, y)
        if key is None:
            log_warning("[points] Symbol pool exhausted — cannot pin")
            return None
        log_info(f"[points] Pinned point {index} as '{key}' at ({x:.0f}, {y:.0f})")
        return key

    def goto_symbol(self, shape: str, color: str = "default") -> Optional[Tuple[float, float]]:
        """Get absolute coords for a pin by shape+color."""
        pos = self._store.get_pin(shape, color)
        if pos is None:
            label = f"{color} {shape}" if color != "default" else shape
            log_warning(f"[points] Pin '{label}' not found")
            return None
        log_info(f"[points] Recalled pin '{shape}' at ({pos[0]:.0f}, {pos[1]:.0f})")
        return pos

    def unpin(self, shape: str, color: str = "default") -> bool:
        """Remove a pin by shape+color."""
        result = self._store.unpin(shape, color)
        label = f"{color} {shape}" if color != "default" else shape
        if result:
            log_info(f"[points] Unpinned '{label}'")
        else:
            log_warning(f"[points] Pin '{label}' not found")
        return result

    # -- display ------------------------------------------------------------

    def get_display_points(self) -> List[Tuple[str, str, float, float]]:
        """Get points for overlay rendering.

        Returns [(shape, color, x, y), ...] for pins,
        plus [("N", "number", x, y), ...] for recent history.
        """
        result = []
        # Symbol pins
        for shape, color, x, y in self._store.get_all_pins():
            result.append((shape, color, x, y))
        # Recent history (numbered)
        recent = self._store.get_recent(10)
        for i, (x, y, _ts) in enumerate(recent, 1):
            result.append((str(i), "number", x, y))
        return result

    def get_point_count(self) -> int:
        """Total points: pins + history."""
        return self._store.pin_count() + self._store.history_count()
