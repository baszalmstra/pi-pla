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

# Real ink is duller than the pure RGB values sent to the driver. These are
# halfway between the two palettes in Pimoroni's Spectra 6 driver.
ON_PAPER = {
    "black": (0, 0, 0),
    "white": (208, 209, 210),
    "yellow": (231, 222, 35),
    "red": (205, 36, 37),
    "blue": (30, 29, 174),
    "green": (29, 173, 35),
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
