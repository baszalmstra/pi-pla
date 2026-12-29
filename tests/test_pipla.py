import random
from collections import Counter

import pytest

from pipla.render import FULL_COLOUR, INKS, assign_colours, draw
from pipla.solutions import load
from pipla.solver import BOARDS, PIECES, solve, symmetries

# Well-known totals, see https://en.wikipedia.org/wiki/Pentomino
COUNTS = {"6x10": 2339, "5x12": 1010, "4x15": 368, "3x20": 2, "8x8": 65}


def normalise(cells):
    top, left = min(r for r, _ in cells), min(c for _, c in cells)
    return frozenset((r - top, c - left) for r, c in cells)


def cells_of(rows, value):
    return [(r, c) for r, row in enumerate(rows) for c, v in enumerate(row) if v == value]


@pytest.mark.parametrize("board", BOARDS)
def test_stored_solutions_are_complete_and_valid(board):
    shapes = {p: {normalise(cells_of(s, "#")) for s in symmetries(shape)} for p, shape in PIECES.items()}
    solutions = load(board)
    assert len(solutions) == COUNTS[board]
    seen = set()
    for solution in solutions:
        assert cells_of(solution.rows, ".") == cells_of(BOARDS[board], ".")
        assert [len(r) for r in solution.rows] == [len(r) for r in BOARDS[board]]
        for piece, allowed in shapes.items():
            assert normalise(cells_of(solution.rows, piece)) in allowed
        assert not seen & {tuple(s) for s in symmetries(list(solution.rows))}
        seen.add(solution.rows)


@pytest.mark.parametrize("board", BOARDS)
def test_u_is_in_the_top_left_quarter(board):
    for solution in load(board):
        cells = cells_of(solution.rows, "U")
        assert sum(r for r, _ in cells) / 5 <= (len(solution.rows) - 1) / 2
        assert sum(c for _, c in cells) / 5 <= (len(solution.rows[0]) - 1) / 2


def test_solver():
    assert solve(BOARDS["3x20"]) == ["".join(s.rows) for s in load("3x20")]


@pytest.mark.parametrize("board", BOARDS)
def test_touching_pieces_get_different_colours(board):
    for solution in load(board)[::25]:
        colours = assign_colours(solution, FULL_COLOUR, random.Random(1))
        rows = solution.rows
        for r, row in enumerate(rows):
            for c, piece in enumerate(row):
                for other in (rows[r - 1][c] if r else piece, row[c - 1] if c else piece):
                    if piece != other and "." not in (piece, other):
                        assert colours[piece] != colours[other]
        assert max(Counter(colours.values()).values()) <= 5


@pytest.mark.parametrize("size", [(600, 400), (640, 400), (400, 300), (800, 480)])
def test_drawing_uses_only_ink_colours(size):
    image = draw(load("6x10")[0], size, rng=random.Random(1))
    assert image.size == size
    assert {colour for _, colour in image.getcolors()} == set(INKS.values())
