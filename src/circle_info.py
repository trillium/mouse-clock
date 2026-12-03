"""Circle info panel - renders hat shapes in a large screen-centered circular layout.

Same ring distribution as clock_ring (ring 1 = 1 shape/color, ring 2 = 2/color, etc.)
but scaled to fill 80% of screen height for easy reference.

This module is the thin coordinator: it owns the Talon ``Module``, ``Context``,
and ``@mod.action_class`` surface plus the canvas lifecycle (``_show`` / ``_hide``
/ ``_select``). All shared mutable state lives in :mod:`circle_info_state`; the
game logic lives in :mod:`circle_info_game`; the drawing lives in
:mod:`circle_info_draw`.
"""

from talon import Context, Module, actions, app, registry, ui, cron
from talon.canvas import Canvas

from .core.config import get_setting

from . import circle_info_state as state
from . import circle_info_game as game
from . import circle_info_draw as draw


mod = Module()
_ctx_tags = Context()
_ctx_override = Context()
_ctx_override.matches = r"""
tag: user.clock_ring_showing
"""


def _override_symbol_keys():
    """Remove hat shape names from symbol_key when circle game is active."""
    sym_list = (registry.lists.get("user.symbol_key") or [{}])[0]
    hat_list = (registry.lists.get("user.hat_shape") or [{}])[0]
    hat_words = set(hat_list.keys())
    _ctx_override.lists["user.symbol_key"] = {
        k: v for k, v in sym_list.items() if k not in hat_words
    }


app.register("ready", _override_symbol_keys)


@mod.capture(rule="<user.color> <user.hat_shape> | <user.color> | <user.hat_shape>")
def circle_answer(m) -> tuple:
    """Capture color, shape, or both for circle game answers."""
    color = ""
    shape = ""
    try:
        color = m.color
    except AttributeError:
        pass
    try:
        shape = m.hat_shape
    except AttributeError:
        pass
    return (color, shape)


# --- Canvas lifecycle ------------------------------------------------------

def _poll_mouse():
    if state._canvas:
        state._canvas.freeze()


def _show(mode="game"):
    _hide()
    state._mode = mode
    state._phase = "colors" if mode == "learn" else "game"
    state._streak = 0
    state._done = False
    state._learn_queue = game._build_phase_queue("colors") if mode == "learn" else []
    state._highlight = (None, None)
    state._last_answer = ""
    state._last_answer_correct = None
    game._pick_target()
    screen = ui.main_screen()
    state._canvas = Canvas.from_screen(screen)
    state._canvas.register("draw", draw._on_draw)
    state._canvas.freeze()
    state._poll_job = cron.interval(
        f"{int(get_setting('poll_interval_ms', 16))}ms", _poll_mouse
    )
    _ctx_tags.tags = ["user.clock_ring_showing"]


def _hide():
    _ctx_tags.tags = []
    if state._dismiss_job:
        cron.cancel(state._dismiss_job)
        state._dismiss_job = None
    if state._correct_job:
        cron.cancel(state._correct_job)
        state._correct_job = None
    state._show_correct = False
    if state._error_job:
        cron.cancel(state._error_job)
        state._error_job = None
    state._show_error = False
    if state._prompt_job:
        cron.cancel(state._prompt_job)
        state._prompt_job = None
    if state._poll_job:
        cron.cancel(state._poll_job)
        state._poll_job = None
    if state._canvas:
        try:
            state._canvas.unregister("draw", draw._on_draw)
        except Exception:
            pass
        state._canvas.close()
        state._canvas = None


def _auto_dismiss():
    state._dismiss_job = None
    if state._mode == "learn":
        _show("game")  # graduate to game mode
    else:
        _hide()


def _select(color: str, shape: str):
    """Highlight a color+shape combo, or advance if it matches the target."""
    if not state._canvas or state._done:
        return False
    # Record what was spoken for feedback display
    parts = []
    if color:
        parts.append(draw._get_spoken_color(color))
    if shape:
        parts.append(shape)
    state._last_answer = " ".join(parts)
    state._last_answer_correct = game._is_correct(color, shape)
    if state._last_answer_correct:
        if state._show_error:
            game._clear_error()  # was in error state — correct answer clears it
        elif not state._show_prompt:
            game._adjust_weight(state._current_target, -0.3)
        # Track streak in quiz and game phases
        if state._phase == "quiz":
            state._streak += 1
            target = state._LEARN_STREAK_TARGET
        elif state._mode == "game":
            state._streak += 1
            target = state._GAME_STREAK_TARGET
        else:
            target = None
        if target and state._streak >= target:
            state._done = True
            state._dismiss_job = cron.after("5s", _auto_dismiss)
            if state._canvas:
                state._canvas.freeze()
            return True
        game._flash_correct()
        game._pick_target()
        game._set_highlight(None, None)
    else:
        # Wrong — boost target weight, penalize streak, stay on same target
        if state._current_target:
            game._adjust_weight(state._current_target, 0.5)
        if state._phase in ("colors", "shapes", "combos"):
            # Re-queue current target so they must get it right eventually
            pass
        else:
            state._streak = max(0, state._streak - 3)
        game._show_error_persistent()
        game._set_highlight(color, shape)
    return True


@mod.action_class
class Actions:
    def circle_info_show():
        """Show the circle info game panel"""
        _show("game")

    def circle_info_learn():
        """Show the circle info learn panel"""
        _show("learn")

    def circle_info_hide():
        """Hide the circle info panel"""
        _hide()

    def circle_game_answer(answer: tuple):
        """Handle a circle game answer — color, shape, or both."""
        color, shape = answer
        if state._canvas and state._current_target:
            # Game is active — all answers go to the game
            _select(color, shape)
        elif color and shape:
            actions.user.clock_ring_select(color, shape)
        elif color:
            game._set_highlight(color=color)
        elif shape:
            # Bare shape: move straight to that shape's hat (default color)
            actions.user.clock_ring_select("", shape)
