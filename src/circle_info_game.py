"""Game / learn logic for the circle info panel.

Owns target selection, phase progression, spaced-repetition weighting, and the
state-mutation helpers (highlight, error/correct flashes, prompt reveal) that
the coordinator wires into the canvas event loop. Pure logic — no drawing.

All shared state lives in ``circle_info_state``; this module reads and writes
attributes via the imported module object so every other circle_info_* module
sees the same authoritative value.
"""

import random

from talon import cron

from .rendering.svg_loader import load_svg_paths

from . import circle_info_state as state


# --- Canvas helpers --------------------------------------------------------

def _refresh_canvas():
    """Force a redraw if a canvas is currently mounted."""
    if state._canvas:
        state._canvas.freeze()


# --- Cron-driven flash / reveal helpers ------------------------------------

def _reveal_prompt():
    """Cron callback: reveal the center prompt text after the answer delay."""
    state._show_prompt = True
    state._prompt_job = None
    _refresh_canvas()


def _clear_error():
    """Drop the red error ring and cancel its pending job."""
    state._show_error = False
    state._error_job = None
    _refresh_canvas()


def _clear_correct():
    """Drop the green correct flash and cancel its pending job."""
    state._show_correct = False
    state._correct_job = None
    _refresh_canvas()


def _flash_correct():
    """Show the green correct flash for 400ms."""
    state._show_correct = True
    if state._correct_job:
        cron.cancel(state._correct_job)
    state._correct_job = cron.after("400ms", _clear_correct)
    _refresh_canvas()


def _show_error_persistent():
    """Show red error state — stays until user says the correct answer."""
    state._show_error = True
    state._show_prompt = True  # reveal the answer so they can correct
    if state._error_job:
        cron.cancel(state._error_job)
        state._error_job = None
    _refresh_canvas()


def _set_highlight(color=None, shape=None):
    """Update the highlight tuple and repaint."""
    state._highlight = (color, shape)
    _refresh_canvas()


# --- Spaced repetition -----------------------------------------------------

def _adjust_weight(combo, delta):
    """Adjust spaced repetition weight for a combo. Min 0.1."""
    state._weights[combo] = max(0.1, state._weights.get(combo, 1.0) + delta)


# --- Answer checking -------------------------------------------------------

def _is_correct(color, shape):
    """Check if the user's answer matches the current target for this phase."""
    if not state._current_target:
        return False
    tc, ts = state._current_target
    if state._phase == "colors":
        return color == tc
    elif state._phase == "shapes":
        return shape == ts
    else:
        return (color, shape) == state._current_target


# --- Phase queue construction ---------------------------------------------

def _build_phase_queue(phase):
    """Build the queue for a given learn phase."""
    from .rendering.colors import DISPLAY_COLORS
    shape_names = [s[0] for s in load_svg_paths(default_first=True)]
    if not DISPLAY_COLORS or not shape_names:
        return []

    colors = list(DISPLAY_COLORS)
    shapes = list(shape_names)

    if phase == "colors":
        # One item per color, random shape each
        random.shuffle(colors)
        return [(c, random.choice(shapes)) for c in colors]
    elif phase == "shapes":
        # One item per shape, random color each
        random.shuffle(shapes)
        return [(random.choice(colors), s) for s in shapes]
    elif phase == "combos":
        # Mix of color+shape combos covering both
        random.shuffle(colors)
        random.shuffle(shapes)
        queue = []
        for i in range(state._LEARN_COMBO_COUNT):
            queue.append((colors[i % len(colors)], shapes[i % len(shapes)]))
        random.shuffle(queue)
        return queue
    return []


def _advance_phase():
    """Move to the next learn phase and build its queue."""
    order = ["colors", "shapes", "combos", "quiz"]
    idx = order.index(state._phase)
    if idx < len(order) - 1:
        state._phase = order[idx + 1]
        state._learn_queue = _build_phase_queue(state._phase)


# --- Target selection ------------------------------------------------------

def _pick_target():
    """Choose the next target. Learn mode pulls from queue, quiz/game weighted."""
    if state._prompt_job:
        cron.cancel(state._prompt_job)
    state._show_prompt = False

    # Learn mode: pull from phase queue, advance phase when empty
    if state._mode == "learn":
        if not state._learn_queue and state._phase in ("colors", "shapes", "combos"):
            _advance_phase()
        if state._learn_queue:
            state._current_target = state._learn_queue.pop(0)
            state._show_prompt = True
            return

    # Quiz / game mode: weighted random selection (never repeat same combo)
    from .rendering.colors import DISPLAY_COLORS
    svg_paths = load_svg_paths(default_first=True)
    if not svg_paths or not DISPLAY_COLORS:
        return
    shape_names = [s[0] for s in svg_paths]
    prev = state._current_target
    combos = [(col, sh) for col in DISPLAY_COLORS for sh in shape_names
              if (col, sh) != prev]
    weights = [state._weights.get(k, 1.0) for k in combos]
    state._current_target = random.choices(combos, weights=weights, k=1)[0]
    state._prompt_job = cron.after("3s", _reveal_prompt)
