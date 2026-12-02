"""Tests for the even point distribution used by the hats info panel."""

import math

from core.geometry.grid import grid_points

W, H = 1920, 1080


def _flat(pts):
    return [p for row in pts for p in row]


def test_shape_and_count():
    pts = grid_points(11, 9, 0, 0, W, H)
    assert len(pts) == 9
    assert all(len(r) == 11 for r in pts)
    assert len(set(_flat(pts))) == 99


def test_even_spacing():
    pts = grid_points(11, 9, 0, 0, W, H, margin=60)
    xs = [p[0] for p in pts[0]]
    ys = [r[0][1] for r in pts]
    assert {round(b - a, 6) for a, b in zip(xs, xs[1:])} == {round((W - 120) / 11, 6)}
    assert {round(b - a, 6) for a, b in zip(ys, ys[1:])} == {round((H - 120) / 9, 6)}


def test_covers_screen_and_stays_inside_margin():
    pts = _flat(grid_points(11, 9, 0, 0, W, H, margin=60))
    assert all(60 <= x <= W - 60 and 60 <= y <= H - 60 for x, y in pts)
    # outer points sit half a cell from the inset edge: whole screen covered
    cell_w, cell_h = (W - 120) / 11, (H - 120) / 9
    assert math.isclose(min(x for x, _ in pts), 60 + cell_w / 2)
    assert math.isclose(max(y for _, y in pts), H - 60 - cell_h / 2)


def test_centered_on_screen():
    pts = _flat(grid_points(11, 9, 0, 0, W, H, margin=60))
    assert math.isclose(sum(x for x, _ in pts) / len(pts), W / 2)
    assert math.isclose(sum(y for _, y in pts) / len(pts), H / 2)


def test_screen_offset_respected():
    a = grid_points(3, 2, 0, 0, 300, 200)
    b = grid_points(3, 2, 1000, 50, 300, 200)
    assert b[1][2] == (a[1][2][0] + 1000, a[1][2][1] + 50)


def test_degenerate():
    assert grid_points(0, 3, 0, 0, W, H) == []
    assert grid_points(1, 1, 0, 0, 100, 100) == [[(50.0, 50.0)]]
