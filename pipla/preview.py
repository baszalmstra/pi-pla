"""Build a self-contained web page that simulates the display."""

import base64
import io
import json
import random
from collections.abc import Iterator
from itertools import islice
from pathlib import Path

from PIL import Image

from .render import INKS, draw
from .solutions import Solution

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


def build(solutions: Iterator[Solution], count: int, size: tuple[int, int], rng: random.Random) -> str:
    frames = []
    for solution in islice(solutions, count):
        png = io.BytesIO()
        as_printed(draw(solution, size, rng=rng)).save(png, "PNG", optimize=True)
        data = base64.b64encode(png.getvalue()).decode()
        frames.append({"name": f"{solution.board}, solution {solution.number}", "png": data})
    template = Path(__file__).with_name("preview.template.html").read_text(encoding="utf-8")
    return template.replace("/*FRAMES*/[]", json.dumps(frames))
