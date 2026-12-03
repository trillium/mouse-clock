"""Tests for the mouse-relative hat target layout."""

import math

import pytest

from core.constants import HAT_NAMES
from core.geometry.hats import (
    CLEAR_RADIUS,
    EDGE_MARGIN,
    HAT_TARGET_SHAPES,
    MIN_SPACING,
    hat_target_position,
    hat_target_positions,
)

RECT = (0, 0, 1920, 1080)
MOUSES = [(960, 540), (10, 10), (1910, 1070), (10, 540), (960, 5), (300, 900)]


def test_shapes_are_hat_names_minus_dot():
    assert set(HAT_TARGET_SHAPES) == {v for v in HAT_NAMES.values() if v != "dot"}
    assert len(HAT_TARGET_SHAPES) == 10


@pytest.mark.parametrize("mouse", MOUSES)
def test_clear_zone_around_cursor(mouse):
    for x, y in hat_target_positions(RECT, mouse).values():
        assert math.dist((x, y), mouse) >= CLEAR_RADIUS


@pytest.mark.parametrize("mouse", MOUSES)
def test_all_on_screen_and_distinct(mouse):
    pts = list(hat_target_positions(RECT, mouse).values())
    assert len(set(pts)) == 10
    for x, y in pts:
        assert EDGE_MARGIN - 1 <= x <= 1920 - EDGE_MARGIN + 1
        assert EDGE_MARGIN - 1 <= y <= 1080 - EDGE_MARGIN + 1


@pytest.mark.parametrize("mouse", MOUSES)
def test_neighbours_not_overlapping(mouse):
    pts = list(hat_target_positions(RECT, mouse).values())
    gap = min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[:i])
    assert gap >= MIN_SPACING * 0.9


def test_center_mouse_is_full_even_ring():
    pts = hat_target_positions(RECT, (960, 540)).values()
    radii = [math.dist(p, (960, 540)) for p in pts]
    assert max(radii) - min(radii) < 1e-6


def test_follows_the_mouse():
    a = hat_target_position(RECT, (400, 400), "bolt")
    b = hat_target_position(RECT, (1200, 700), "bolt")
    assert a != b


@pytest.mark.parametrize("shape", ["dot", "nope", ""])
def test_unknown_shape(shape):
    assert hat_target_position(RECT, (960, 540), shape) is None


from core.geometry.hats import hat_targets_average


def test_average_one_shape_is_its_point():
    m = (960, 540)
    assert hat_targets_average(RECT, m, ["fox"]) == hat_target_position(RECT, m, "fox")


def test_average_two_shapes_is_midpoint():
    m = (960, 540)
    a, b = hat_target_position(RECT, m, "bolt"), hat_target_position(RECT, m, "eye")
    got = hat_targets_average(RECT, m, ["bolt", "eye"])
    assert got == pytest.approx(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))


def test_average_three_shapes_weights_repeats():
    m = (400, 300)
    w = hat_target_position(RECT, m, "wing")
    f = hat_target_position(RECT, m, "frame")
    got = hat_targets_average(RECT, m, ["wing", "wing", "frame"])
    assert got == pytest.approx(((2 * w[0] + f[0]) / 3, (2 * w[1] + f[1]) / 3))


def test_average_unknown_or_empty():
    assert hat_targets_average(RECT, (960, 540), []) is None
    assert hat_targets_average(RECT, (960, 540), ["bolt", "dot"]) is None
