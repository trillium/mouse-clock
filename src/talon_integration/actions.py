"""
Talon captures and actions for mouse clock voice commands.

This module defines the Talon captures that extract clock face letters,
colors, and ordinal multipliers from voice input.
"""

from typing import Any
from talon import Context, Module
from ..core.logger import log_debug

mod = Module()
ctx = Context()

mod.list("clock_face", desc="Clock face positions (a-l)")
mod.list("color", desc="Colors for mouse clock navigation")
mod.list("mouse", desc="The word mouse")
mod.list("line_style", desc="Line styles (solid, dashed, dotted)")
mod.list("direction", desc="Directional offsets (top, bottom, left, right)")
mod.list("row_shape", desc="Sub-row vertical position modifiers (Cursorless hat shapes)")
ctx.lists["user.mouse"] = ["mouse"]

# Set of row_shape spoken forms — used by styled_target to classify match parts.
# Mirrors row_shape.talon-list. Kept here so the Python classifier doesn't have to
# parse the .talon-list file at runtime.
_ROW_SHAPE_VALUES = frozenset({
    "bolt", "curve", "ex", "eye", "fox", "frame", "hole", "play", "wing",
})


@mod.capture(rule="{user.clock_face}")
def clock_face(match) -> str:
    """Capture a single clock face letter"""
    log_debug(f"[clock_face] {match.clock_face}")
    return match.clock_face


@mod.capture(rule="{user.color}")
def color(match) -> str:
    """Capture a color"""
    return match.color


@mod.capture(rule="{user.mouse}")
def mouse(match) -> str:
    """Capture the word mouse"""
    return match.mouse


@mod.capture(rule="{user.line_style}")
def line_style(match) -> str:
    """Capture a line style (solid, dashed, dotted)"""
    return match.line_style


@mod.capture(rule="[{user.line_style}] [{user.row_shape}] ({user.clock_face} | {user.color}) [{user.direction}]")
def styled_target(match) -> str:
    """Capture an optional line style, optional row shape, a letter or color, and optional direction.

    Returns format: "[shape~][style:][target][@direction]"

    Encoding layers (outer -> inner):
      - shape~  : row_shape modifier (e.g. "curve") — sub-row vertical offset.
      - style:  : line_style sub-column modifier ("dash"/"dot") OR full line style.
      - target  : the captured letter or color value.
      - @dir    : optional direction suffix.

    Examples:
      "v"                -> just letter v
      "curve~v"          -> shape "curve" applied to letter v
      "dash:v"           -> sub-column "dash" applied to letter v
      "curve~dash:v"     -> shape "curve" + sub-column "dash" applied to letter v
      "solid:red@top"    -> style "solid" applied to color red with top direction

    parse_voice_inputs decodes these layers in the same order: shape, style, target, direction.
    """
    parts = list(match)

    style = None
    sub_column = None  # "dash" or "dot" appearing before a letter/color
    shape = None       # row_shape spoken value (e.g. "curve")
    target = None
    direction = None

    for part in parts:
        part_str = str(part)
        if part_str in _ROW_SHAPE_VALUES:
            shape = part_str
        elif part_str in ('dash', 'dot'):
            sub_column = part_str
        elif part_str in ('solid', 'dashed', 'dotted'):
            style = part_str
        elif part_str in ('top', 'bottom', 'left', 'right'):
            direction = part_str
        else:
            target = part_str

    # Build inner-most encoding first: [style:]target
    if sub_column and target:
        inner = f"{sub_column}:{target}"  # e.g. "dash:v" — decoded by parse_voice_inputs
    elif style and target:
        inner = f"{style}:{target}"
    else:
        inner = target or ""

    # Wrap with shape~ prefix if present
    if shape and inner:
        result = f"{shape}~{inner}"
    else:
        result = inner

    if direction:
        result = f"{result}@{direction}"

    return result


@mod.capture(rule="<user.styled_target>+ [dash] [dot]")
def letters_colors(match) -> list[str]:
    """Capture any number of styled targets, with optional 'dash' or 'dot' suffix.

    'dash' at the end targets the dash marker to the right of the last color.
    'dot' at the end targets the dot marker to the left of the last color.
    Example: "air red dash" -> ["a", "red", "dash"]
    Example: "air red dot"  -> ["a", "red", "dot"]
    """
    result = list(match.styled_target_list)
    try:
        if match.dash:
            result.append("dash")
    except AttributeError:
        pass
    try:
        if match.dot:
            result.append("dot")
    except AttributeError:
        pass
    return result
