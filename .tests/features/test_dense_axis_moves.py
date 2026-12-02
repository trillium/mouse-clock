"""Dense-grid bare colour / letter / midpoint moves use the dense panel, not the screen."""

import sys
import types
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

POS = (777.0, 333.0)
RECT = (0, 0, 1920, 1080)


@pytest.fixture
def helpers(monkeypatch):
    talon = types.ModuleType("talon")
    talon.ctrl = SimpleNamespace(mouse_pos=lambda: POS)
    monkeypatch.setitem(sys.modules, "talon", talon)
    monkeypatch.delitem(sys.modules, "src.talon_integration.movement_helpers", raising=False)
    from src.talon_integration import movement_helpers
    yield movement_helpers
    sys.modules.pop("src.talon_integration.movement_helpers", None)


@pytest.fixture
def clock():
    moves = []
    core = SimpleNamespace(pending_letter=None, pending_color=None, last_move_was_partial=False)
    return SimpleNamespace(core=core, moves=moves, get_screen_rect=lambda: RECT,
                           move_mouse=lambda x, y: moves.append((x, y)))


def _panel():
    """(left, top, right, bottom) of the dense panel centred on POS, as drawn."""
    from src.features.dense_grid.config import (
        get_dense_grid_colors, get_dense_grid_letters,
        get_dense_grid_spacing_x, get_dense_grid_spacing_y)
    w = (len(get_dense_grid_letters()) - 1) * get_dense_grid_spacing_x()
    h = (len(get_dense_grid_colors()) - 1) * get_dense_grid_spacing_y()
    return POS[0] - w / 2, POS[1] - h / 2, POS[0] + w / 2, POS[1] + h / 2


def _line(letter=None, color=None):
    from src.features.dense_grid.targeting import get_dense_grid_target
    from src.features.dense_grid.config import get_dense_grid_colors, get_dense_grid_letters
    x, y = get_dense_grid_target(POS, letter or get_dense_grid_letters()[0],
                                 color or get_dense_grid_colors()[0])
    return x, y


def _inside(pt):
    l, t, r, b = _panel()
    return l <= pt[0] <= r and t <= pt[1] <= b


def test_bare_color_uses_panel_row(helpers, clock):
    assert helpers._resolve_partial_input(clock, [], ["pink"], "dense_grid") is None
    (x, y), = clock.moves
    assert (x, y) == (POS[0], _line(color="pink")[1])
    assert _inside((x, y))
    assert clock.core.last_move_was_partial


def test_bare_letter_uses_panel_column(helpers, clock):
    assert helpers._resolve_partial_input(clock, ["p"], [], "dense_grid") is None
    (x, y), = clock.moves
    assert (x, y) == (_line(letter="p")[0], POS[1])
    assert _inside((x, y))


def test_two_colors_midpoint_inside_panel(helpers, clock):
    helpers._resolve_partial_input(clock, [], ["yellow", "green"], "dense_grid")
    (x, y), = clock.moves
    assert x == POS[0]
    assert y == pytest.approx((_line(color="yellow")[1] + _line(color="green")[1]) / 2)
    assert _inside((x, y))


def test_two_letters_midpoint_inside_panel(helpers, clock):
    helpers._resolve_partial_input(clock, ["a", "e"], [], "dense_grid")
    (x, y), = clock.moves
    assert y == POS[1]
    assert x == pytest.approx((_line(letter="a")[0] + _line(letter="e")[0]) / 2)
    assert _inside((x, y))


def test_not_main_screen_layout(helpers, clock):
    from src.features.clock_letters.targeting import get_column_x, get_row_y
    helpers._resolve_partial_input(clock, [], ["pink"], "dense_grid")
    helpers._resolve_partial_input(clock, ["p"], [], "dense_grid")
    assert all(_inside(m) for m in clock.moves)
    assert clock.moves[0][1] != get_column_x(RECT, "pink")
    assert clock.moves[1][0] != get_row_y(RECT, "p")


def test_full_pair_still_unchanged(helpers, clock):
    assert helpers._resolve_partial_input(clock, ["d"], ["pink"], "dense_grid") == (["d"], ["pink"])
    assert clock.moves == []
