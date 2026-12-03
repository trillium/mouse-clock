"""Reverse in dense mode lands on the opposite side of the panel for bare and full moves."""

import sys
import types
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

POS = (777.0, 333.0)


_STATE = {"pos": POS}


@pytest.fixture
def h(monkeypatch):
    state = _STATE
    state["pos"] = POS
    talon = types.ModuleType("talon")
    talon.ctrl = SimpleNamespace(mouse_pos=lambda: _STATE["pos"])
    monkeypatch.setitem(sys.modules, "talon", talon)
    monkeypatch.delitem(sys.modules, "src.talon_integration.movement_helpers", raising=False)
    from src.talon_integration import movement_helpers
    state["mod"] = movement_helpers
    yield state
    sys.modules.pop("src.talon_integration.movement_helpers", None)


def _clock(state):
    core = SimpleNamespace(pending_letter=None, pending_color=None, last_move_was_partial=False,
                           last_dense_grid_delta=(0.0, 0.0), last_dense_grid_origin=None)

    def move(x, y):
        state["pos"] = (x, y)
    return SimpleNamespace(core=core, get_screen_rect=lambda: (0, 0, 1920, 1080), move_mouse=move)


def _bare(h, letters, colors):
    c = _clock(h)
    h["mod"]._resolve_partial_input(c, letters, colors, "dense_grid")
    return c


def test_bare_colour_reverse_mirrors_row(h):
    from src.features.dense_grid.config import get_dense_grid_colors
    c = _bare(h, [], [get_dense_grid_colors()[0]])
    after = h["pos"]
    assert after[0] == POS[0] and after[1] < POS[1]
    h["mod"].apply_dense_grid_delta(c, -1, "reverse")
    assert h["pos"] == pytest.approx((POS[0], 2 * POS[1] - after[1]))
    assert h["pos"][1] > POS[1]


def test_bare_letter_reverse_mirrors_column(h):
    from src.features.dense_grid.config import get_dense_grid_letters
    c = _bare(h, [get_dense_grid_letters()[0]], [])
    after = h["pos"]
    assert after[1] == POS[1] and after[0] < POS[0]
    h["mod"].apply_dense_grid_delta(c, -1, "reverse")
    assert h["pos"] == pytest.approx((2 * POS[0] - after[0], POS[1]))


def test_full_pair_reverse_mirrors_point(h):
    from src.features.dense_grid.targeting import get_dense_grid_target
    c = _clock(h)
    t = get_dense_grid_target(POS, "a", "red")
    h["mod"].record_dense_grid_move(c.core, POS, t)
    c.move_mouse(*t)
    h["mod"].apply_dense_grid_delta(c, -1, "reverse")
    assert h["pos"] == pytest.approx((2 * POS[0] - t[0], 2 * POS[1] - t[1]))


def test_repeat_still_adds_delta(h):
    c = _clock(h)
    h["mod"].record_dense_grid_move(c.core, POS, (POS[0] + 10, POS[1] + 5))
    c.move_mouse(POS[0] + 10, POS[1] + 5)
    h["mod"].apply_dense_grid_delta(c, 1, "repeat")
    assert h["pos"] == (POS[0] + 20, POS[1] + 10)


def test_reverse_without_move_is_noop(h):
    c = _clock(h)
    assert h["mod"].apply_dense_grid_delta(c, -1, "reverse") is False


def test_repeated_reverse_keeps_stepping(h):
    c = _clock(h)
    h["mod"].record_dense_grid_move(c.core, POS, (POS[0], POS[1] - 60))
    c.move_mouse(POS[0], POS[1] - 60)
    ys = []
    for _ in range(3):
        h["mod"].apply_dense_grid_delta(c, -1, "reverse")
        ys.append(h["pos"][1])
    assert ys == pytest.approx([POS[1] + 60, POS[1] + 120, POS[1] + 180])
    assert all(x == POS[0] for x in [h["pos"][0]])


def test_repeat_then_reverse_unchanged(h):
    c = _clock(h)
    h["mod"].record_dense_grid_move(c.core, POS, (POS[0], POS[1] - 60))
    c.move_mouse(POS[0], POS[1] - 60)
    h["mod"].apply_dense_grid_delta(c, 1, "repeat")
    h["mod"].apply_dense_grid_delta(c, 1, "repeat")
    h["mod"].apply_dense_grid_delta(c, -1, "reverse")
    assert h["pos"] == pytest.approx((POS[0], POS[1] + 60))
