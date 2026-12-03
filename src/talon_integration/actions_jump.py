"""
Mouse clock one-shot jump actions - jump to coordinates without activating overlay.
"""

from typing import List

from talon import Module, ctrl
from .instance import get_mouse_clock_instance
from .movement_helpers import record_dense_grid_move
from ..core.voice_parsing import parse_voice_inputs
from ..core.logger import log_info, log_warning
from ..features.clock_letters.targeting import get_clock_letters_target
from ..features.dense_grid.targeting import get_dense_grid_target
from ..core.constants import DISPLAY_MODE_CLOCK_LETTERS, DISPLAY_MODE_DENSE_GRID

mod = Module()


@mod.action_class
class JumpActions:
    def mouse_clock_jump(mode: str, letters_colors: List[str]):
        """Jump to letter+color coordinate using the specified display mode's targeting (one-shot, no overlay)."""
        typed_expressions = parse_voice_inputs(letters_colors)
        letters = typed_expressions['letters']
        colors = typed_expressions['colors']
        directions = typed_expressions.get('directions', [])
        styles = typed_expressions.get('styles', [])
        shapes = typed_expressions.get('shapes', [])
        target_dash = 'dash' in styles
        target_dot = 'dot' in styles
        # Only the first shape applies — sub-row offsets don't compose meaningfully.
        shape = shapes[0] if shapes else None

        if not letters or not colors:
            log_warning(f"[mouse_clock_jump] Need both letters and colors, got letters={letters} colors={colors}")
            return

        mouse_clock = get_mouse_clock_instance()
        points = []
        for letter in letters:
            for color in colors:
                if mode == DISPLAY_MODE_DENSE_GRID:
                    center = ctrl.mouse_pos()
                    x, y = get_dense_grid_target(center, letter, color, directions)
                elif mode == DISPLAY_MODE_CLOCK_LETTERS:
                    screen_rect = mouse_clock.get_screen_rect()
                    x, y = get_clock_letters_target(
                        screen_rect, letter, color, directions,
                        target_dash, target_dot, shape=shape,
                    )
                else:
                    log_warning(f"[mouse_clock_jump] Unknown mode: {mode}")
                    return
                points.append((x, y))

        if not points:
            log_warning("[mouse_clock_jump] No valid target points")
            return

        avg_x = sum(p[0] for p in points) / len(points)
        avg_y = sum(p[1] for p in points) / len(points)

        if mode == DISPLAY_MODE_DENSE_GRID:
            cur_x, cur_y = ctrl.mouse_pos()
            record_dense_grid_move(mouse_clock.core, (cur_x, cur_y), (avg_x, avg_y))

        mouse_clock.core.original_command = (letters, colors)
        mouse_clock.core.last_command = (letters, colors)
        mouse_clock.move_mouse(avg_x, avg_y)
        dir_str = f" {' '.join(directions)}" if directions else ""
        log_info(f"[mouse_clock_jump] {mode} {len(points)} pt(s) ({letters} x {colors}){dir_str} -> ({avg_x:.0f}, {avg_y:.0f})")
