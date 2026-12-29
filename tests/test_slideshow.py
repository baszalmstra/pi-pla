import random

import pytest

from pipla.slideshow import Slideshow, play
from pipla.solver import BOARDS


class Stop(Exception):
    pass


def run(script, interval=60, refresh=30, boards=("6x10",)):
    """Play a script of (seconds until pressed, buttons) and log what is shown.

    None means nobody presses anything until the wait is over.
    """
    now = 0.0
    log = []
    steps = iter(script)
    slideshow = Slideshow(list(boards), random.Random(1))

    def show(slide):
        nonlocal now
        log.append((now, slide))
        now += refresh

    def wait(timeout):
        nonlocal now
        step = next(steps, "end")
        if step == "end":
            raise Stop
        if step is None:
            assert timeout is not None, "would wait forever"
            now += timeout
            return []
        delay, buttons = step
        assert timeout is None or delay <= timeout
        now += delay
        return list(buttons)

    with pytest.raises(Stop):
        play(slideshow, interval, show, wait, lambda: now)
    return log


def test_advances_every_interval():
    log = run([None, None])
    assert [t for t, _ in log] == [0, 60, 120]
    assert len({s for _, s in log}) == 3


def test_interval_shorter_than_refresh():
    assert [t for t, _ in run([None, None], interval=15)] == [0, 30, 60]


def test_next_restarts_the_interval():
    assert [t for t, _ in run([(5, "A"), None])] == [0, 35, 95]


def test_previous_and_forward_show_the_same_slides():
    first, second, back, forward, new = [s for _, s in run([None, (0, "B"), (0, "A"), (0, "A")])]
    assert back is first and forward is second
    assert new not in (first, second)


def test_previous_at_the_start_does_not_refresh():
    assert len(run([(0, "B")])) == 1


def test_presses_during_a_refresh_cause_one_refresh():
    log = run([(0, "AA"), (0, "BB")])
    assert len(log) == 3
    assert log[2][1] is log[0][1]


def test_pause_waits_and_continue_moves_on():
    # A long time passes while paused, stepping still works, and C continues.
    log = run([(5, "C"), (1000, "A"), (1000, "C"), None])
    assert [t for t, _ in log] == [0, 1035, 2065]


def test_board_button_visits_every_board():
    boards = [s.solution.board for _, s in run([(0, "D")] * len(BOARDS), boards=["5x12"])]
    assert boards == ["5x12", "4x15", "3x20", "8x8", "6x10", "5x12"]


def test_board_button_with_a_mix():
    boards = [s.solution.board for _, s in run([(0, "D")] * 5, boards=["8x8", "3x20"])]
    assert boards[1:] == list(BOARDS)


def test_history_is_limited():
    slideshow = Slideshow(["6x10"], random.Random(1))
    for _ in range(500):
        slideshow.next()
    assert len(slideshow._history) == Slideshow.HISTORY
    assert slideshow.current is slideshow._history[-1]
