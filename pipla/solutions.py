"""The pre-computed solutions, so the Pi never has to run the solver."""

import random
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .solver import BOARDS, solve

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Solution:
    board: str
    number: int  # 1-based position in the solution file
    rows: tuple[str, ...]


def load(board: str) -> list[Solution]:
    width = len(BOARDS[board][0])
    return [
        Solution(board, i, tuple(line[j : j + width] for j in range(0, len(line), width)))
        for i, line in enumerate((DATA / f"{board}.txt").read_text().split(), start=1)
    ]


def shuffled(boards: list[str], rng: random.Random) -> Iterator[Solution]:
    """Yield solutions forever, showing all of them before any repeats."""
    solutions = [s for board in boards for s in load(board)]
    while True:
        rng.shuffle(solutions)
        yield from solutions


def regenerate() -> None:
    DATA.mkdir(exist_ok=True)
    with ProcessPoolExecutor() as pool:
        for name, found in zip(BOARDS, pool.map(solve, BOARDS.values())):
            (DATA / f"{name}.txt").write_text("\n".join(found) + "\n", newline="\n")
            print(f"{name}: {len(found)} solutions", flush=True)
