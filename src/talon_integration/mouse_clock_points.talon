tag: user.use_mouse_clock
-
# Recall by recency (1 = most recent)
point <number_small>:
    user.mouse_clock_goto_recent(number_small)

# Pin a recent point (auto-assigns next symbol)
name point <number_small>:
    user.mouse_clock_pin_point(number_small)

# Go to pin by shape (default color)
point {user.pin_shape}:
    user.mouse_clock_goto_symbol(pin_shape)

# Go to pin by color + shape
point {user.pin_color} {user.pin_shape}:
    user.mouse_clock_goto_symbol(pin_shape, pin_color)

# Remove pin by shape (default color)
unpin {user.pin_shape}:
    user.mouse_clock_unpin_symbol(pin_shape)

# Remove pin by color + shape
unpin {user.pin_color} {user.pin_shape}:
    user.mouse_clock_unpin_symbol(pin_shape, pin_color)

# Show/hide point overlay
clock points:
    user.mouse_clock_show_points()

clock points close:
    user.mouse_clock_hide_points()
