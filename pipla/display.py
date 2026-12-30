"""Everything that touches the Inky display. Only works in the `pi` environment."""

import time
from datetime import timedelta
from random import Random

from PIL import Image

from .render import FULL_COLOUR, INKS, draw
from .slideshow import Slide, Slideshow, play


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


def set_speed(inky, speed: str) -> None:
    """Choose the refresh speed: normal, medium or fast."""
    if speed == "normal":
        return
    if not hasattr(inky, speed.upper()):
        raise RuntimeError(f"This display has no {speed} refresh")
    inky.speed = getattr(inky, speed.upper())


class Buttons:
    """The four buttons on the back of an Inky Impression."""

    # BCM GPIO numbers, see examples/spectra6/buttons.py in Pimoroni's inky
    # repository. On the 13.3" model C is on 25 instead.
    PINS = {"A": 5, "B": 6, "C": 16, "D": 24}

    def __init__(self):
        import gpiod
        import gpiodevice
        from gpiod.line import Bias, Direction, Edge

        chip = gpiodevice.find_chip_by_platform()
        self._names = {chip.line_offset_from_id(pin): name for name, pin in self.PINS.items()}
        settings = gpiod.LineSettings(
            direction=Direction.INPUT,
            bias=Bias.PULL_UP,
            edge_detection=Edge.FALLING,
            debounce_period=timedelta(milliseconds=30),
        )
        self._lines = chip.request_lines(consumer="pi-pla", config=dict.fromkeys(self._names, settings))

    def wait(self, timeout: float | None) -> list[str]:
        if not self._lines.wait_edge_events(timeout):
            return []
        pressed = [self._names[event.line_offset] for event in self._lines.read_edge_events()]
        print(f"Pressed {', '.join(pressed)}", flush=True)
        return pressed


def run(slideshow: Slideshow, interval: float, speed: str = "normal") -> None:
    from inky.auto import auto

    inky = auto()
    set_speed(inky, speed)
    inks = inks_of(inky)
    colours = fill_colours(inks)
    print(f"Found a {inky.width}x{inky.height} display with {', '.join(inks)}, refresh speed {speed}", flush=True)
    buttons = Buttons()

    def show(slide: Slide) -> None:
        started = time.monotonic()
        image = draw(slide.solution, (inky.width, inky.height), colours, Random(slide.colour_seed))
        inky.set_image(to_panel(image, inks))
        inky.show()  # returns once the panel has finished refreshing
        took = time.monotonic() - started
        print(f"{slide.solution.board} #{slide.solution.number}, refreshed in {took:.0f} s", flush=True)

    play(slideshow, interval, show, buttons.wait, time.monotonic)
