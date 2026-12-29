"""Everything that touches the Inky display. Only works in the `pi` environment."""

import time
from collections.abc import Iterator
from random import Random

from PIL import Image

from .render import FULL_COLOUR, INKS, draw
from .solutions import Solution


def inks_of(inky) -> dict[str, int]:
    """Map the ink colours this panel has to the driver's numbers for them."""
    return {name: getattr(inky, name.upper()) for name in INKS if hasattr(inky, name.upper())}


def fill_colours(inks: dict[str, int]) -> tuple[str, ...]:
    """Pick four colours for the pieces."""
    if all(c in inks for c in FULL_COLOUR):
        return FULL_COLOUR
    # Black/white/red/yellow panels need all four of their inks.
    if len(set(inks.values())) == 4:
        return tuple(inks)
    raise RuntimeError(f"This display has too few colours: {', '.join(inks)}")


def to_panel(image: Image.Image, inks: dict[str, int]) -> Image.Image:
    """Convert to a palette image in the driver's own colour order.

    Given an RGB image the driver would dither it to its muted palette, which
    turns the flat colours into speckles.
    """
    palette = [0] * (3 * (max(inks.values()) + 1))
    for name, index in inks.items():
        palette[3 * index : 3 * index + 3] = INKS[name]
    reference = Image.new("P", (1, 1))
    reference.putpalette(palette)
    return image.quantize(palette=reference, dither=Image.Dither.NONE)


def run(solutions: Iterator[Solution], interval: float, rng: Random) -> None:
    from inky.auto import auto

    inky = auto()
    inks = inks_of(inky)
    colours = fill_colours(inks)
    print(f"Found a {inky.width}x{inky.height} display with {', '.join(inks)}", flush=True)
    for solution in solutions:
        started = time.monotonic()
        image = draw(solution, (inky.width, inky.height), colours, rng)
        inky.set_image(to_panel(image, inks))
        inky.show()  # returns once the panel has finished refreshing
        took = time.monotonic() - started
        print(f"{solution.board} #{solution.number}, refreshed in {took:.0f} s", flush=True)
        time.sleep(max(0, interval - took))
