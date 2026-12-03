"""Hat target layout around the mouse (pure; no Talon imports).

Ten hat shapes are targets for correcting a mouse that landed in the wrong
place. They are spread evenly on a ring around the current mouse position,
leaving a clear zone (the ring's inside) so the cursor stays visible. The
layout is recomputed from the mouse position, so it follows the cursor.

Near a screen edge the part of the ring that is off screen is dropped and
the shapes are spread evenly over the remaining arc; if that arc is too
short for comfortable spacing the ring grows.
"""

import math

from .averaging import average_coordinates

# Slot order, clockwise from the top of the ring.
HAT_TARGET_SHAPES = (
    "bolt", "cross", "curve", "ex", "eye",
    "fox", "frame", "hole", "play", "wing",
)
CLEAR_RADIUS = 160  # nothing is placed closer than this to the cursor
RING_RADII = (200, 280, 360, 440, 540, 640, 760)  # tried in order, smallest that fits
MIN_SPACING = 90  # minimum distance between neighbouring shapes
EDGE_MARGIN = 50  # keep shape centers this far inside the screen
_ANGLE_STEPS = 720


def _on_screen(x, y, rect):
    left, top, width, height = rect
    return (
        left + EDGE_MARGIN <= x <= left + width - EDGE_MARGIN
        and top + EDGE_MARGIN <= y <= top + height - EDGE_MARGIN
    )


def _allowed_angles(mx, my, radius, rect):
    """Angles (radians, 0 = up, clockwise) whose ring point is on screen."""
    out = []
    for i in range(_ANGLE_STEPS):
        a = 2 * math.pi * i / _ANGLE_STEPS
        if _on_screen(mx + radius * math.sin(a), my - radius * math.cos(a), rect):
            out.append(a)
    return out


def _spread(angles, n):
    """Pick n angles evenly by index from the allowed (sorted) angles.

    A full ring is spread around the circle; a partial arc (or several
    arcs) spreads end to end so the first and last slot are the extremes.
    """
    if len(angles) == _ANGLE_STEPS:
        return [angles[(k * _ANGLE_STEPS) // n] for k in range(n)]
    # Rotate so the arc starts after its largest gap (handles wrap past 0).
    m = len(angles)
    cut = max(range(m), key=lambda i: (angles[i] - angles[i - 1]) % (2 * math.pi))
    angles = angles[cut:] + angles[:cut]
    return [angles[round(k * (m - 1) / (n - 1))] for k in range(n)]


def hat_target_positions(rect, mouse):
    """Return ``{shape: (x, y)}`` for screen rect ``(left, top, width, height)``
    and mouse position ``(x, y)``."""
    mx, my = mouse
    n = len(HAT_TARGET_SHAPES)
    best = None
    best_gap = 0
    for radius in RING_RADII:
        angles = _allowed_angles(mx, my, radius, rect)
        if len(angles) < n:
            continue
        picked = _spread(angles, n)
        pts = [
            (mx + radius * math.sin(a), my - radius * math.cos(a)) for a in picked
        ]
        gap = min(
            math.dist(pts[i], pts[j]) for i in range(n) for j in range(i)
        )
        if best is None or gap > best_gap:
            best, best_gap = pts, gap
        if gap >= MIN_SPACING:
            break
    if best is None:
        # Cursor boxed in (tiny screen): fall back to an even grid.
        left, top, width, height = rect
        best = [
            (left + (i % 5 + 0.5) * width / 5, top + (i // 5 + 0.5) * height / 2)
            for i in range(n)
        ]
    return dict(zip(HAT_TARGET_SHAPES, best))


def hat_target_position(rect, mouse, shape):
    """Absolute (x, y) of a shape's current target, or None if unknown."""
    return hat_target_positions(rect, mouse).get(shape)


def hat_targets_average(rect, mouse, shapes):
    """Average of the current points of one or more shapes (1 shape = its point).

    Layout is computed once for the current mouse, so repeated shapes
    (wing wing frame) weight that shape twice. Returns None if ``shapes``
    is empty or contains an unknown shape.
    """
    positions = hat_target_positions(rect, mouse)
    if not shapes or any(s not in positions for s in shapes):
        return None
    return average_coordinates([positions[s] for s in shapes])
