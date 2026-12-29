"""Feed images to the real Inky drivers, up to the point where they need a Pi."""

import random

import pytest

pytest.importorskip("inky", reason="run with `pixi run -e test-pi test`")

import inky.inky_e640
import inky.inky_ssd2683
import inky.inky_uc8159

from pipla.display import fill_colours, inks_of, to_panel
from pipla.render import INKS, draw
from pipla.solutions import load


@pytest.mark.parametrize(
    ("module", "size"),
    [(inky.inky_e640, (600, 400)), (inky.inky_uc8159, (640, 400)), (inky.inky_ssd2683, (400, 300))],
    ids=["impression-4-spectra", "impression-4-7colour", "what-4.2"],
)
def test_driver_receives_the_exact_colours(module, size):
    panel = module.Inky(resolution=size)
    inks = inks_of(panel)
    image = draw(load("6x10")[0], size, fill_colours(inks), random.Random(1))
    panel.set_image(to_panel(image, inks))
    # The module constants are the numbers that go over the wire.
    for y in range(0, size[1], 3):
        for x in range(0, size[0], 3):
            expected = next(n for n, rgb in INKS.items() if rgb == image.getpixel((x, y)))
            assert panel.buf[y][x] == getattr(module, expected.upper())
