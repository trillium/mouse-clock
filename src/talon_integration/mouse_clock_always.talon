tag: user.use_mouse_clock
-
^mouse clock$:
    # user.mouse_clock_select_screen(1)
    user.mouse_clock_close()
    sleep(50ms)
    user.mouse_clock_activate()

^mouse dense$:
    user.mouse_clock_close()
    sleep(50ms)
    user.mouse_clock_activate()
    user.mouse_clock_mode_dense_grid()

^clock dense$:
    user.mouse_clock_close()
    sleep(50ms)
    user.mouse_clock_activate()
    user.mouse_clock_mode_dense_grid()

key(cmd-ctrl-alt-shift-q):
    user.mouse_clock_toggle()

clock win:
    user.mouse_clock_place_window()
    user.mouse_clock_activate()

clock screen [<number>]:
    user.mouse_clock_select_screen(number or 1)
    user.mouse_clock_activate()

clock off:
    user.mouse_clock_close()

^<user.letter>+ clock off$:
    user.mouse_clock_close()

clock debug:
    user.mouse_clock_debug_position()

clock log:
    user.mouse_clock_show_log_location()

clock position:
    user.mouse_clock_log_position()

clock mark <user.text>:
    user.mouse_clock_log_marker(text)

# One-shot jump commands (no overlay activation)
^clock <user.letters_colors>+$:
    user.mouse_clock_jump("clock_letters", letters_colors)

^dense <user.letters_colors>+$:
    user.mouse_clock_jump("dense_grid", letters_colors)

# Activate clock with optional targeting (when clock is currently off)
# Supports full (letter+color), partial (letter-only or color-only), or no targeting
^<user.letters_colors>+ clock$:
    user.mouse_clock_activate_with_pending(letters_colors)

# Clock letters layout settings (persist to settings.json, take effect immediately)
clock letters margin <number>:
    user.mouse_clock_letters_set_margin(number)
clock letters margin x <number>:
    user.mouse_clock_letters_set_margin_x(number)
clock letters margin y <number>:
    user.mouse_clock_letters_set_margin_y(number)
clock letters box <number>:
    user.mouse_clock_letters_set_box_size(number)
clock letters font <number>:
    user.mouse_clock_letters_set_font_size(number)
clock letters layout reset:
    user.mouse_clock_letters_reset_layout()
clock letters layout show:
    user.mouse_clock_letters_show_layout()

# mouse update screenshot:
#     user.centroid_update_screenshot()
