"""Shared module-level state for the circle info panel.

This module holds every mutable global the circle info feature reads or writes.
Other circle_info_* modules import this module (``from . import circle_info_state as state``)
and mutate attributes via ``state.NAME = value`` so all modules observe the
same authoritative values. Do NOT use ``from circle_info_state import _foo``
for any mutable name — that creates a stale local binding.

No logic, no drawing, no Talon imports live here.
"""

# --- Runtime handles -------------------------------------------------------

_canvas = None
_poll_job = None
_prompt_job = None
_error_job = None
_correct_job = None
_dismiss_job = None

# --- Display state ---------------------------------------------------------

# {(color_name, shape_spoken_name): (dx, dy) from mouse} — populated by the
# game-mode draw pass so callers can later resolve a position by name.
_shape_positions = {}

# (color_name, shape_name) — the prompt the user is asked to find. ``None``
# means no active prompt.
_current_target = None

# (color_or_none, shape_or_none) — the user's currently-spoken highlight.
_highlight = (None, None)

# Reveal center text after the cron delay fires.
_show_prompt = False

# Flash red ring on wrong answer; clears when user gives the correct answer.
_show_error = False

# Brief green flash on correct answer.
_show_correct = False

# --- Mode / phase ----------------------------------------------------------

# "game" or "learn"
_mode = "game"

# Learn phases: "colors", "shapes", "combos", "quiz". Game mode uses "game".
_phase = "colors"

# Queue of (color, shape) pairs for the current learn phase.
_learn_queue = []

# {(color, shape): float} — spaced repetition weights for quiz/game.
_weights = {}

# --- Scoring ---------------------------------------------------------------

_LEARN_COMBO_COUNT = 10
_LEARN_STREAK_TARGET = 20
_GAME_STREAK_TARGET = 20

# Consecutive correct answers after intro.
_streak = 0

# User completed the session — done screen is showing.
_done = False

# Text of last spoken answer, displayed as feedback above the content area.
_last_answer = ""

# True/False/None — colors the feedback green/red, or hides it.
_last_answer_correct = None

# --- Base drawing dimensions (match clock_ring proportions) ----------------

_BASE_SC = 0.75
_BASE_SVG_H = 9
_BASE_SVG_W = 12
_BASE_SHAPE_H = _BASE_SVG_H * _BASE_SC       # 6.75
_BASE_RING_GAP = _BASE_SHAPE_H + 6            # 12.75
_BASE_FIRST_DIST = _BASE_SHAPE_H + 4          # 10.75
