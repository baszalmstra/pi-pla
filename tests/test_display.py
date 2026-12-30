"""Feed images to the real Inky drivers, up to the point where they need a Pi."""

import random
from importlib.util import find_spec

import pytest

# Not importorskip: that would also hide an installed but broken driver.
if find_spec("inky") is None:
    pytest.skip("run with `pixi run -e test-pi test`", allow_module_level=True)

import inky.inky_e640
import inky.inky_ssd2683
import inky.inky_uc8159

from pipla.display import fill_colours, inks_of, set_speed, to_panel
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


@pytest.mark.parametrize("speed", ["normal", "medium", "fast"])
def test_speed_reaches_the_panel(monkeypatch, speed):
    module = inky.inky_e640
    panel = module.Inky(resolution=(600, 400))
    sent = {}
    panel._gpio_setup = True
    panel._gpio = type("Gpio", (), {"set_value": lambda *_: None})()
    monkeypatch.setattr(panel, "_busy_wait", lambda timeout: None)
    monkeypatch.setattr(panel, "_send_command", lambda command, data=None: sent.update({command: data}))
    set_speed(panel, speed)
    panel.show()
    assert sent[module.EL640_PLL] == [getattr(module.Inky, speed.upper())]


def test_speed_on_a_panel_without_it():
    panel = inky.inky_uc8159.Inky(resolution=(640, 400))
    set_speed(panel, "normal")
    with pytest.raises(RuntimeError):
        set_speed(panel, "fast")


def test_buttons(monkeypatch):
    import gpiodevice

    from pipla.display import Buttons

    class Event:
        def __init__(self, line_offset):
            self.line_offset = line_offset

    class Lines:
        pending = [Event(105), Event(124)]

        def wait_edge_events(self, timeout):
            return bool(self.pending)

        def read_edge_events(self):
            events, self.pending = self.pending, []
            return events

    class Chip:
        def line_offset_from_id(self, pin):
            return pin + 100

        def request_lines(self, consumer, config):
            assert sorted(config) == [105, 106, 116, 124]
            return Lines()

    monkeypatch.setattr(gpiodevice, "find_chip_by_platform", Chip)
    buttons = Buttons()
    assert buttons.wait(1) == ["A", "D"]
    assert buttons.wait(0) == []
