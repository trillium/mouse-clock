"""Bare colour / letter commands move immediately (single axis or midpoint)."""

import sys
import types
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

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


def _x(color):
    from src.features.clock_letters.targeting import get_column_x
    return get_column_x(RECT, color)


def _y(letter):
    from src.features.clock_letters.targeting import get_row_y
    return get_row_y(RECT, letter)


@pytest.mark.parametrize("mode", ["clock_letters", "dense_grid"])
def test_bare_color_moves_x_now(helpers, clock, mode):
    assert helpers._resolve_partial_input(clock, [], ["pink"], mode) is None
    assert clock.moves == [(_x("pink"), POS[1])]
    assert clock.core.pending_color is None and clock.core.last_move_was_partial


def test_bare_letter_moves_y_now(helpers, clock):
    assert helpers._resolve_partial_input(clock, ["p"], [], "clock_letters") is None
    assert clock.moves == [(POS[0], _y("p"))]
    assert clock.core.pending_letter is None and clock.core.last_move_was_partial


def test_two_colors_midpoint(helpers, clock):
    helpers._resolve_partial_input(clock, [], ["gold", "green"], "clock_letters")
    assert clock.moves == [(pytest.approx((_x("gold") + _x("green")) / 2), POS[1])]


def test_full_pair_unchanged(helpers, clock):
    assert helpers._resolve_partial_input(clock, ["d"], ["gold"], "clock_letters") == (["d"], ["gold"])
    assert clock.moves == [] and not clock.core.last_move_was_partial


def test_pending_still_completes(helpers, clock):
    clock.core.pending_color = ["gold"]
    assert helpers._resolve_partial_input(clock, ["d"], [], "clock_letters") == (["d"], ["gold"])
    assert clock.moves == []
