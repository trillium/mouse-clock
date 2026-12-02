"""
PointStore - Ring buffer of interaction points + symbol-assigned pins.

Auto-captures absolute screen coordinates. Users recall by recency
(1-indexed) or by symbol (shape + optional color). Persists via talon.storage.
"""

import time

from talon import storage

from .constants import HAT_SHAPES

HISTORY_KEY = "mouse-clock.interaction-history"
PINS_KEY = "mouse-clock.interaction-pins"
MAX_HISTORY = 50
DEDUP_DISTANCE_PX = 5

# Color pool for pin variants (beyond the first 10 shape-only pins)
PIN_COLORS = ["blue", "red", "green", "yellow", "purple"]

# Color hex values for rendering (8-digit RGBA)
PIN_COLOR_HEX = {
    "default": "ffffffff",  # White — shape-only pins
    "blue": "089ad3ff",
    "red": "e02d28ff",
    "green": "36b33fff",
    "yellow": "e5c02cff",
    "purple": "8e44adff",
}


def _symbol_key(shape: str, color: str = "default") -> str:
    """Build a canonical key for a shape+color combo."""
    return f"{color}:{shape}" if color != "default" else shape


def _parse_symbol_key(key: str) -> tuple:
    """Parse a symbol key back to (shape, color)."""
    if ":" in key:
        color, shape = key.split(":", 1)
        return shape, color
    return key, "default"


class PointStore:
    """Ring buffer of recent interaction points plus symbol-assigned pins.

    History entries: {"x": float, "y": float, "ts": float}
    Pins:           {symbol_key: {"x": float, "y": float, "ts": float,
                                   "shape": str, "color": str}}
    """

    def __init__(self):
        self._history: list = storage.get(HISTORY_KEY, [])
        self._pins: dict = storage.get(PINS_KEY, {})
        self._migrate_pins()

    # -- persistence --------------------------------------------------------

    def _persist_history(self):
        storage.set(HISTORY_KEY, self._history)

    def _persist_pins(self):
        storage.set(PINS_KEY, self._pins)

    # -- migration ----------------------------------------------------------

    def _migrate_pins(self):
        """Migrate old text-name pins to symbol-assigned pins."""
        migrated = False
        new_pins = {}
        for key, data in list(self._pins.items()):
            if "shape" not in data:
                # Old-style pin — assign a symbol
                shape, color = self._next_available_symbol(new_pins)
                if shape is None:
                    continue  # Pool exhausted, drop pin
                sym_key = _symbol_key(shape, color)
                new_pins[sym_key] = {
                    "x": data["x"], "y": data["y"],
                    "ts": data.get("ts", time.time()),
                    "shape": shape, "color": color,
                }
                migrated = True
            else:
                new_pins[key] = data
        if migrated:
            self._pins = new_pins
            self._persist_pins()

    # -- symbol assignment --------------------------------------------------

    def _used_symbols(self, exclude_pins=None) -> set:
        """Return set of symbol keys currently in use."""
        pins = exclude_pins if exclude_pins is not None else self._pins
        return set(pins.keys())

    def _next_available_symbol(self, existing_pins=None) -> tuple:
        """Pick the next unused (shape, color) pair.

        Order: all shapes in default color first, then cycle through
        colors for each shape.

        Returns (shape, color) or (None, None) if pool is exhausted.
        """
        used = self._used_symbols(existing_pins)
        # Phase 1: default-color shapes
        for shape in HAT_SHAPES:
            key = _symbol_key(shape, "default")
            if key not in used:
                return shape, "default"
        # Phase 2: colored shapes
        for color in PIN_COLORS:
            for shape in HAT_SHAPES:
                key = _symbol_key(shape, color)
                if key not in used:
                    return shape, color
        return None, None

    # -- recording ----------------------------------------------------------

    def record(self, x: float, y: float):
        """Prepend a position to history. Dedup within DEDUP_DISTANCE_PX."""
        if self._history:
            last = self._history[0]
            dx = abs(x - last["x"])
            dy = abs(y - last["y"])
            if dx <= DEDUP_DISTANCE_PX and dy <= DEDUP_DISTANCE_PX:
                return
        entry = {"x": x, "y": y, "ts": time.time()}
        self._history.insert(0, entry)
        if len(self._history) > MAX_HISTORY:
            self._history = self._history[:MAX_HISTORY]
        self._persist_history()

    # -- recency lookup -----------------------------------------------------

    def get_by_index(self, n: int):
        """1-indexed recency lookup. Returns (x, y) or None."""
        idx = n - 1
        if 0 <= idx < len(self._history):
            e = self._history[idx]
            return (e["x"], e["y"])
        return None

    def get_recent(self, n: int = 10) -> list:
        """Return last N entries as [(x, y, ts), ...]."""
        return [
            (e["x"], e["y"], e["ts"])
            for e in self._history[:n]
        ]

    def history_count(self) -> int:
        return len(self._history)

    def clear_history(self):
        self._history = []
        self._persist_history()

    # -- symbol pins --------------------------------------------------------

    def pin(self, x: float, y: float, shape: str = None,
            color: str = "default") -> str | None:
        """Create a pin with auto-assigned or specified symbol.

        Returns the symbol key, or None if pool exhausted.
        """
        if shape is None:
            shape, color = self._next_available_symbol()
            if shape is None:
                return None
        key = _symbol_key(shape, color)
        self._pins[key] = {
            "x": x, "y": y, "ts": time.time(),
            "shape": shape, "color": color,
        }
        self._persist_pins()
        return key

    def unpin(self, shape: str, color: str = "default") -> bool:
        """Remove a pin by shape+color. Returns True if it existed."""
        key = _symbol_key(shape, color)
        if key in self._pins:
            del self._pins[key]
            self._persist_pins()
            return True
        return False

    def get_pin(self, shape: str, color: str = "default"):
        """Lookup pin by shape+color. Returns (x, y) or None."""
        key = _symbol_key(shape, color)
        p = self._pins.get(key)
        if p:
            return (p["x"], p["y"])
        return None

    def get_all_pins(self) -> list:
        """Return [(shape, color, x, y), ...] for all pins."""
        result = []
        for key, p in self._pins.items():
            shape = p.get("shape", key)
            color = p.get("color", "default")
            result.append((shape, color, p["x"], p["y"]))
        return result

    def pin_count(self) -> int:
        return len(self._pins)
