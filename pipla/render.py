"""Draw a solution as an image that uses only the ink colours of the display."""

import random
from collections import Counter

from PIL import Image, ImageDraw

from .solutions import Solution

# The colours an e-ink panel can print, as the pure RGB values the Inky driver
# expects. Images are drawn with exactly these, so nothing gets dithered.
INKS = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "yellow": (255, 255, 0),
    "red": (255, 0, 0),
    "blue": (0, 0, 255),
    "green": (0, 255, 0),
}
FULL_COLOUR = ("red", "yellow", "blue", "green")


def assign_colours(solution: Solution, colours: tuple[str, ...], rng: random.Random) -> dict[str, str]:
    """Give touching pieces different colours, using each one about equally often.

    Four colours are always enough (the four colour theorem).
    """
    rows = solution.rows
    touching: dict[str, set[str]] = {p: set() for p in "".join(rows) if p != "."}
    for a_row, b_row in [*zip(rows, rows[1:]), *((r[:-1], r[1:]) for r in rows)]:
        for a, b in zip(a_row, b_row):
            if a != b and "." not in (a, b):
                touching[a].add(b)
                touching[b].add(a)
    pieces = sorted(touching, key=lambda p: -len(touching[p]))
    palette = rng.sample(colours, len(colours))

    def fill(assigned: dict[str, str], limit: int) -> dict[str, str] | None:
        if len(assigned) == len(pieces):
            return assigned
        piece = pieces[len(assigned)]
        used = Counter(assigned.values())
        for colour in sorted(palette, key=lambda c: used[c]):
            if used[colour] < limit and all(assigned.get(n) != colour for n in touching[piece]):
                if result := fill({**assigned, piece: colour}, limit):
                    return result
        return None

    for limit in range(-(-len(pieces) // len(colours)), len(pieces) + 1):
        if result := fill({}, limit):
            return result
    raise ValueError(f"{len(colours)} colours are not enough for this solution")


def draw(
    solution: Solution,
    size: tuple[int, int] = (600, 400),
    colours: tuple[str, ...] = FULL_COLOUR,
    rng: random.Random | None = None,
) -> Image.Image:
    rows = solution.rows
    n_rows, n_cols = len(rows), len(rows[0])
    colour_of = assign_colours(solution, colours, rng or random.Random())
    width, height = size
    line = max(2, round(min(size) / 80))
    cell = min((width - 4 * line) // n_cols, (height - 4 * line) // n_rows)
    left = (width - cell * n_cols) // 2
    top = (height - cell * n_rows) // 2

    def at(r: int, c: int) -> str:
        return rows[r][c] if 0 <= r < n_rows and 0 <= c < n_cols else "."

    image = Image.new("RGB", size, INKS["white"])
    canvas = ImageDraw.Draw(image)
    for r in range(n_rows):
        for c in range(n_cols):
            if at(r, c) != ".":
                x, y = left + c * cell, top + r * cell
                canvas.rectangle((x, y, x + cell - 1, y + cell - 1), INKS[colour_of[at(r, c)]])

    # Lines go on top, wherever two neighbouring cells belong to different pieces.
    before, after = line // 2, line - line // 2 - 1
    for r in range(n_rows + 1):
        for c in range(n_cols + 1):
            x, y = left + c * cell, top + r * cell
            if at(r, c) != at(r - 1, c):
                canvas.rectangle((x - before, y - before, x + cell + after, y + after), INKS["black"])
            if at(r, c) != at(r, c - 1):
                canvas.rectangle((x - before, y - before, x + after, y + cell + after), INKS["black"])
    return image
