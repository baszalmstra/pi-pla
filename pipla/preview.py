"""Build a self-contained web page that simulates the display."""

import base64
import io
import json
import random
from itertools import islice
from pathlib import Path

from PIL import Image

from .render import INKS, draw
from .solutions import load, shuffled
from .solver import BOARDS

# Real ink is much duller than the pure RGB values sent to the driver. These are
# estimates by eye, not measurements. Blue and green come from
# https://forums.pimoroni.com/t/27942, the rest was picked to match them.
ON_PAPER = {
    "black": (32, 32, 36),
    "white": (222, 224, 222),
    "yellow": (222, 200, 62),
    "red": (172, 56, 50),
    "blue": (80, 128, 184),
    "green": (96, 128, 80),
}


def as_printed(image: Image.Image) -> Image.Image:
    palette = Image.new("P", (1, 1))
    palette.putpalette([v for ink in INKS for v in INKS[ink]])
    printed = image.quantize(palette=palette, dither=Image.Dither.NONE)
    printed.putpalette([v for ink in INKS for v in ON_PAPER[ink]])
    return printed


def build(boards: list[str], count: int, size: tuple[int, int], rng: random.Random) -> str:
    """Embed `count` solutions of every board, opening on the first of `boards`."""
    frames: dict[str, list[dict]] = {}
    for board in [*boards, *(b for b in BOARDS if b not in boards)]:
        frames[board] = []
        for solution in islice(shuffled([board], rng), min(count, len(load(board)))):
            png = io.BytesIO()
            as_printed(draw(solution, size, rng=rng)).save(png, "PNG", optimize=True)
            frames[board].append({"number": solution.number, "png": base64.b64encode(png.getvalue()).decode()})
    template = Path(__file__).with_name("preview.template.html").read_text(encoding="utf-8")
    return template.replace("/*FRAMES*/{}", json.dumps(frames))
