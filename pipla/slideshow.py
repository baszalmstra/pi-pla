"""Decides what is on screen, independent of the display and the buttons."""

import random
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from .solutions import Solution, shuffled
from .solver import BOARDS


@dataclass(frozen=True, eq=False)
class Slide:
    solution: Solution
    colour_seed: int  # so that going back shows the same colours again


class Slideshow:
    HISTORY = 100

    def __init__(self, boards: list[str], rng: random.Random):
        self.paused = False
        self._rng = rng
        singles = [[name] for name in BOARDS]
        # What button D cycles through: every single board, starting at the
        # chosen one. A chosen mix of boards becomes an extra stop.
        self._choices = singles if boards in singles else [boards, *singles]
        self._choice = self._choices.index(boards)
        self._streams: dict[int, Iterator[Solution]] = {}
        self._history: deque[Slide] = deque(maxlen=self.HISTORY)
        self._position = -1
        self.next()

    @property
    def current(self) -> Slide:
        return self._history[self._position]

    def next(self) -> None:
        if self._position < len(self._history) - 1:
            self._position += 1
        else:
            self._add_new()

    def previous(self) -> None:
        self._position = max(0, self._position - 1)

    def toggle_pause(self) -> None:
        self.paused = not self.paused

    def next_board(self) -> None:
        self._choice = (self._choice + 1) % len(self._choices)
        self._add_new()

    def _add_new(self) -> None:
        if self._choice not in self._streams:
            self._streams[self._choice] = shuffled(self._choices[self._choice], self._rng)
        solution = next(self._streams[self._choice])
        self._history.append(Slide(solution, self._rng.getrandbits(32)))
        self._position = len(self._history) - 1


ACTIONS: dict[str, Callable[[Slideshow], None]] = {
    "A": Slideshow.next,
    "B": Slideshow.previous,
    "C": Slideshow.toggle_pause,
    "D": Slideshow.next_board,
}


def play(
    slideshow: Slideshow,
    interval: float,
    show: Callable[[Slide], None],
    wait_for_buttons: Callable[[float | None], list[str]],
    clock: Callable[[], float],
) -> None:
    """Run forever.

    `wait_for_buttons` returns the buttons pressed since the last call, waiting
    at most the given number of seconds for one (None: as long as it takes).
    Presses during a refresh are handled together afterwards, so pressing A
    twice skips a solution instead of refreshing the slow panel twice.
    """
    shown = None
    due = 0.0
    while True:
        if slideshow.current is not shown:
            due = clock() + interval
            shown = slideshow.current
            show(shown)
        pressed = wait_for_buttons(None if slideshow.paused else max(0.0, due - clock()))
        for button in pressed:
            ACTIONS[button](slideshow)
        if not pressed and not slideshow.paused:
            slideshow.next()
