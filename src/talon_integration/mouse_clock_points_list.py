"""
Register Talon lists for interaction point pin shapes and colors.

Provides:
  - user.pin_shape: hat shape names for targeting pins
  - user.pin_color: color names for colored pin variants
"""

from talon import Module, Context

from ..core.constants import HAT_SHAPES
from ..core.point_store import PIN_COLORS

mod = Module()
mod.list("pin_shape", desc="Pin shape names for interaction points")
mod.list("pin_color", desc="Pin color names for colored pin variants")

ctx = Context()
ctx.lists["user.pin_shape"] = {s: s for s in HAT_SHAPES}
ctx.lists["user.pin_color"] = {c: c for c in PIN_COLORS}
