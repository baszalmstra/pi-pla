import argparse
import random
from pathlib import Path

from . import preview
from .render import draw
from .slideshow import Slideshow
from .solutions import regenerate, shuffled
from .solver import BOARDS


def size(text: str) -> tuple[int, int]:
    width, height = text.lower().split("x")
    return int(width), int(height)


def main() -> None:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--board", action="append", choices=[*BOARDS, "all"], help="board to show, can be repeated (default: 6x10)"
    )
    common.add_argument("--seed", type=int, help="make the order and colours repeatable")
    sized = argparse.ArgumentParser(add_help=False)
    sized.add_argument("--size", type=size, default=(600, 400), help="display size (default: 600x400)")

    parser = argparse.ArgumentParser(prog="pipla", description="Pentomino solutions on a colour e-ink display")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("preview", parents=[common, sized], help="write a web page that simulates the display")
    p.add_argument("--count", type=int, default=30, help="number of solutions per board in the page")
    p.add_argument("--output", type=Path, default=Path("preview.html"))
    p = commands.add_parser("render", parents=[common, sized], help="write one solution as a PNG")
    p.add_argument("--output", type=Path, default=Path("solution.png"))
    p = commands.add_parser("show", parents=[common], help="run the slideshow on the Inky display")
    p.add_argument("--interval", type=float, default=15, help="seconds from one solution to the next, if the panel can keep up")
    p.add_argument(
        "--speed",
        choices=["normal", "medium", "fast"],
        default="normal",
        help="refresh speed; medium and fast are experimental and change the colours (default: normal)",
    )
    commands.add_parser("solve", help="regenerate the solution files")
    args = parser.parse_args()

    if args.command == "solve":
        return regenerate()

    boards = args.board or ["6x10"]
    rng = random.Random(args.seed)
    if "all" in boards:
        boards = list(BOARDS)
    if args.command == "show":
        from . import display

        try:
            display.run(Slideshow(boards, rng), args.interval, args.speed)
        except KeyboardInterrupt:
            pass
        return
    if args.command == "preview":
        args.output.write_text(preview.build(boards, args.count, args.size, rng), encoding="utf-8")
    else:
        draw(next(shuffled(boards, rng)), args.size, rng=rng).save(args.output)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
