# Pi-Pla

Shows [pentomino](https://en.wikipedia.org/wiki/Pentomino) solutions on a colour e-ink display: twelve pieces, one of the 2339 ways to fit them in a 6x10 rectangle, then the next one.

![A solution as it is sent to the display](docs/example.png)

## Try it without hardware

With [pixi](https://pixi.sh) installed:

```sh
pixi run preview   # writes preview.html, a simulated display for the browser
pixi run render    # writes a single solution to solution.png
pixi run test
```

Add `--board 8x8` (or `6x10`, `5x12`, `4x15`, `3x20`, `all`) for other boards and `--size 400x300` for another display size.

## On the Raspberry Pi

> Not yet tried on real hardware. The tests only check that Pimoroni's driver receives the right colours.

This needs a 64-bit Raspberry Pi OS, because pixi and conda-forge have no 32-bit ARM packages. Enable the interfaces the display uses and reboot:

```sh
sudo raspi-config nonint do_spi 0
sudo raspi-config nonint do_i2c 0
echo "dtoverlay=spi0-0cs" | sudo tee -a /boot/firmware/config.txt
```

Then, in a checkout of this repository:

```sh
pixi run -e pi show --interval 60
```

The display type is detected automatically. The interval is a minimum: a full refresh takes about [20 to 35 seconds](https://shop.pimoroni.com/en-eu/products/inky-impression) on a colour panel, so the default of 15 seconds simply means "as fast as the panel can". Waveshare advises [at least 180 seconds](https://www.waveshare.com/wiki/4inch_e-Paper_HAT+_(E)_Manual) between refreshes for its own panel of the same type.

### Buttons

| Button | Action |
| --- | --- |
| A | Next solution |
| B | Previous solution |
| C | Pause or continue |
| D | Switch to the next board |

The panel cannot react during a refresh. Buttons pressed in the meantime are handled right after it. Pausing itself changes nothing on screen.

## How it works

- `pipla/solver.py` finds all solutions. Rotations and reflections are left out by always putting the N piece in the top left quarter. They are stored in `pipla/data`, so the Pi never runs the solver. `pixi run solve` regenerates them.
- `pipla/render.py` draws a solution with only the inks the panel has, and gives touching pieces different colours.
- `pipla/slideshow.py` decides what to show next and what the buttons do.
- `pipla/preview.py` and `pipla/display.py` show the same images in the browser and on the Inky.
