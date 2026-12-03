"""Tests for the hat target layout (bare shape -> one unambiguous spot)."""

from core.constants import DISPLAY_COLORS, HAT_NAMES
from core.geometry.hats import (
    DEFAULT_HAT_COLOR, HAT_MARGIN, hat_points, hat_position, hat_shape_order,
)

RECT = (0, 0, 1920, 1080)


def test_every_hat_name_is_a_column():
    assert sorted(hat_shape_order()) == sorted(HAT_NAMES.values())


def test_default_color_is_top_row():
    assert DEFAULT_HAT_COLOR == DISPLAY_COLORS[0] == "black"


def test_bare_shape_resolves_to_default_color_row():
    for shape in HAT_NAMES.values():
        assert hat_position(RECT, shape) == hat_position(RECT, shape, DEFAULT_HAT_COLOR)
        assert hat_position(RECT, shape, "") == hat_position(RECT, shape)


def test_bare_shapes_are_distinct_spots():
    spots = {hat_position(RECT, s) for s in HAT_NAMES.values()}
    assert len(spots) == len(HAT_NAMES)


def test_bare_shapes_evenly_spread_across_whole_screen():
    xs = sorted(hat_position(RECT, s)[0] for s in HAT_NAMES.values())
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    assert max(gaps) - min(gaps) < 1e-6
    assert xs[0] > HAT_MARGIN and xs[-1] < RECT[2] - HAT_MARGIN
    # spans nearly the whole width, not a small cluster
    assert xs[-1] - xs[0] > RECT[2] * 0.8


def test_color_and_shape_still_selects_that_hat():
    pts = hat_points(RECT)
    for r, color in enumerate(DISPLAY_COLORS):
        for c, shape in enumerate(hat_shape_order()):
            assert hat_position(RECT, shape, color) == pts[r][c]


def test_unknown_shape_or_color_is_none():
    assert hat_position(RECT, "nope") is None
    assert hat_position(RECT, "dot", "nocolor") is None


def test_offset_screen_rect():
    left = hat_position((1920, 0, 1920, 1080), "bolt")
    right_origin = hat_position(RECT, "bolt")
    assert left[0] == right_origin[0] + 1920 and left[1] == right_origin[1]
