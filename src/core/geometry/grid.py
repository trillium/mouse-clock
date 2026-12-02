"""Even point distribution over a rectangle (pure; no Talon imports)."""


def grid_points(cols, rows, left, top, width, height, margin=0.0):
    """Return rows x cols points at the centers of equal cells.

    Cells tile the rectangle (inset by ``margin``) so points are evenly
    spaced and cover the whole area. Result is ``points[row][col] = (x, y)``.
    """
    if cols < 1 or rows < 1:
        return []
    inner_w = width - 2 * margin
    inner_h = height - 2 * margin
    cell_w = inner_w / cols
    cell_h = inner_h / rows
    x0 = left + margin
    y0 = top + margin
    return [
        [(x0 + (c + 0.5) * cell_w, y0 + (r + 0.5) * cell_h) for c in range(cols)]
        for r in range(rows)
    ]
