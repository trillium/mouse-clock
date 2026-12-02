"""Tests for single-axis and midpoint targeting."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pytest

from src.features.clock_letters.axis_targeting import get_axis_target
from src.features.clock_letters.targeting import (
    get_clock_letters_target, get_column_x, get_row_y,
)

RECT = (0, 0, 1920, 1080)
POS = (777.0, 333.0)


def test_color_only_moves_x_keeps_y():
    x, y = get_axis_target(RECT, POS, colors=["gold"])
    assert x == get_column_x(RECT, "gold")
    assert y == POS[1]


def test_letter_only_moves_y_keeps_x():
    x, y = get_axis_target(RECT, POS, letters=["d"])
    assert y == get_row_y(RECT, "d")
    assert x == POS[0]


def test_two_colors_midpoint_x():
    x, y = get_axis_target(RECT, POS, colors=["gold", "green"])
    assert x == pytest.approx((get_column_x(RECT, "gold") + get_column_x(RECT, "green")) / 2)
    assert y == POS[1]


def test_two_letters_midpoint_y():
    x, y = get_axis_target(RECT, POS, letters=["a", "e"])
    assert y == pytest.approx((get_row_y(RECT, "a") + get_row_y(RECT, "e")) / 2)
    assert x == POS[0]


def test_full_targeting_unchanged():
    assert get_axis_target(RECT, POS, letters=["d"], colors=["gold"]) == \
        get_clock_letters_target(RECT, "d", "gold")


def test_empty_returns_none():
    assert get_axis_target(RECT, POS) is None
