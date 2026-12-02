tag: user.use_mouse_clock
and tag: user.mouse_clock_showing
-
[clock] widen [clock]:
    user.mouse_clock_widen()

[clock] narrow [clock]:
    user.mouse_clock_narrow()

reset:
    user.mouse_clock_set_radius(300)

radius <number>:
    user.mouse_clock_set_radius(number)

recenter:
    user.mouse_clock_recenter()

clock it <user.letters_colors>+:
    user.mouse_clock_recenter_and_move(letters_colors)

^<user.letters_colors>+$:
    user.mouse_clock_move_and_advance(letters_colors)

^clock <user.letters_colors>+$:
    user.mouse_clock_move_multiple(letters_colors)
    user.mouse_clock_close()
    user.mouse_clock_activate()

^<user.letters_colors>+ clock$:
    user.mouse_clock_move_multiple(letters_colors)
    user.mouse_clock_close()
    user.mouse_clock_activate()

# Reverse command - moves opposite direction of last command
reverse:
    user.mouse_clock_move_reverse_last_direction()

# Back command - undo last move, return to previous position
back:
    user.mouse_clock_go_back()

# Touch commands
^touch <user.letters_colors>+$:
    user.mouse_clock_move_multiple(letters_colors)
    user.mouse_clock_close()
    mouse_click(0)

^<user.letters_colors>+ touch$:
    user.mouse_clock_move_multiple(letters_colors)
    user.mouse_clock_close()
    mouse_click(0)

touch:
    mouse_click(0)
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()
    # End dragging if on
    user.mouse_drag_end()

righty:
    mouse_click(1)
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

mid click:
    mouse_click(2)
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

<user.modifiers> touch:
    key("{modifiers}:down")
    mouse_click(0)
    key("{modifiers}:up")
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

<user.modifiers> righty:
    key("{modifiers}:down")
    mouse_click(1)
    key("{modifiers}:up")
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

(dub click | duke):
    mouse_click()
    mouse_click()
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

(trip click | trip lick):
    mouse_click()
    mouse_click()
    mouse_click()
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

left drag | drag | drag start:
    user.mouse_drag(0)
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

right drag | righty drag:
    user.mouse_drag(1)
    user.mouse_clock_record_interaction()
    # Close the mouse clock if active
    user.mouse_clock_close()

# Display mode switching (only when clock is showing)
clock circles: user.mouse_clock_mode_circles()
clock letters: user.mouse_clock_mode_clock_letters()
# `clock dense` lives in mouse_clock_always.talon so it also works when the clock is closed.
key(cmd-ctrl-alt-shift-e):
    user.mouse_clock_mode_clock_letters()

clock columns full: user.mouse_clock_column_preset("full")
clock columns reference: user.mouse_clock_column_preset("reference")
clock columns next: user.mouse_clock_column_preset_cycle()

clock display next: user.mouse_clock_cycle_mode()
clock display (previous | last): user.mouse_clock_cycle_mode_previous()

clock fade uniform: user.mouse_clock_set_fade_style("uniform")
clock fade wave: user.mouse_clock_set_fade_style("wave")
clock fade cascade: user.mouse_clock_set_fade_style("cascade")
clock fade ticker: user.mouse_clock_set_fade_style("ticker")
clock fade box contained: user.mouse_clock_set_fade_style("box_contained")

clock column <user.color> letters:
    user.mouse_clock_letters_set_column_type(color, "letters")
clock column <user.color> line:
    user.mouse_clock_letters_set_column_type(color, "line")

clock row <user.color> letters:
    user.mouse_clock_dense_set_row_type(color, "letters")
clock row <user.color> line:
    user.mouse_clock_dense_set_row_type(color, "line")
