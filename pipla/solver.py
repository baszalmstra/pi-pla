"""Find every way to tile a board with the twelve pentominoes."""

from collections.abc import Iterator

# A board is a list of strings; "#" is a cell to fill, "." is a hole.
BOARDS = {
    "6x10": ["#" * 10] * 6,
    "5x12": ["#" * 12] * 5,
    "4x15": ["#" * 15] * 4,
    "3x20": ["#" * 20] * 3,
    "8x8": ["########"] * 3 + ["###..###"] * 2 + ["########"] * 3,
}

PIECES = {
    "F": [".##", "##.", ".#."],
    "I": ["#####"],
    "L": ["####", "#..."],
    "N": [".###", "##.."],
    "P": ["##", "##", "#."],
    "T": ["###", ".#.", ".#."],
    "U": ["#.#", "###"],
    "V": ["#..", "#..", "###"],
    "W": ["#..", "##.", ".##"],
    "X": [".#.", "###", ".#."],
    "Y": ["####", ".#.."],
    "Z": ["##.", ".#.", ".##"],
}


def symmetries(grid: list[str]) -> Iterator[list[str]]:
    """Yield the eight rotations and reflections of a grid."""
    for _ in range(4):
        yield grid
        yield [row[::-1] for row in grid]
        grid = ["".join(row) for row in zip(*grid[::-1])]


def off_centre(cells: list[tuple[int, int]], height: int, width: int) -> tuple[int, int]:
    """How far a piece's centre of mass is below and right of the board's centre.

    Measured in tenths of a cell, to stay with whole numbers.
    """
    rows, columns = zip(*cells)
    return 2 * sum(rows) - 5 * (height - 1), 2 * sum(columns) - 5 * (width - 1)


def u_is_in_place(cells: list[tuple[int, int]], height: int, width: int) -> bool:
    """Is the U in the top left quarter, or at most halfway over the edge of it?

    Rotating or reflecting a solution gives another solution. Fixing where the
    U goes keeps one of each group. A square board can also be flipped over its
    diagonal, so there the U must be wider than it is tall as well.
    """
    down, right = off_centre(cells, height, width)
    rows, columns = zip(*cells)
    wide = max(columns) - min(columns) > max(rows) - min(rows)
    return down <= 0 and right <= 0 and (wide or height != width)


def solve(board: list[str]) -> list[str]:
    """Return all solutions, leaving out rotations and reflections.

    A solution is the rows of the board joined together, with each cell holding
    the letter of the piece that covers it.
    """
    width = len(board[0])
    # Numbered column by column. The search fills cells in this order, and on a
    # wide board short columns make dead ends show up much sooner than long rows.
    cells = [(r, c) for c in range(width) for r in range(len(board)) if board[r][c] == "#"]
    bit = {cell: 1 << i for i, cell in enumerate(cells)}
    full = (1 << len(cells)) - 1

    # placements[i][piece]: masks whose lowest cell is i. The search always
    # fills the lowest empty cell, so these are the only ones it has to try.
    placements: list[dict[str, list[int]]] = [{p: [] for p in PIECES} for _ in cells]
    for piece, shape in PIECES.items():
        for variant in {tuple(s) for s in symmetries(shape)}:
            offsets = [(r, c) for r, row in enumerate(variant) for c, v in enumerate(row) if v == "#"]
            for r0 in range(len(board)):
                for c0 in range(width):
                    covered = [(r0 + r, c0 + c) for r, c in offsets]
                    if piece == "U" and not u_is_in_place(covered, len(board), width):
                        continue
                    if all(cell in bit for cell in covered):
                        mask = sum(bit[cell] for cell in covered)
                        placements[(mask & -mask).bit_length() - 1][piece].append(mask)

    neighbours = [
        sum(bit.get((r + dr, c + dc), 0) for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)))
        for r, c in cells
    ]

    def has_dead_region(filled: int) -> bool:
        """Is there an empty region whose size is not a multiple of five?"""
        empty = full & ~filled
        while empty:
            region = frontier = empty & -empty
            while frontier:
                low = frontier & -frontier
                frontier ^= low
                new = neighbours[low.bit_length() - 1] & empty & ~region
                region |= new
                frontier |= new
            if region.bit_count() % 5:
                return True
            empty &= ~region
        return False

    found: list[str] = []
    chosen: list[tuple[str, int]] = []

    def search(filled: int, left: str) -> None:
        if not left:
            if not is_mirrored():
                found.append(as_text())
            return
        lowest = (~filled & (filled + 1)).bit_length() - 1
        for piece in left:
            for mask in placements[lowest][piece]:
                if mask & filled or has_dead_region(filled | mask):
                    continue
                chosen.append((piece, mask))
                search(filled | mask, left.replace(piece, ""))
                chosen.pop()

    def is_mirrored() -> bool:
        """With the U exactly on a middle line, is this the reflection to skip?

        The N decides then: its centre of mass is never on a middle line.
        """
        masks = dict(chosen)
        u, n = (
            off_centre([cell for cell, b in bit.items() if masks[piece] & b], len(board), width) for piece in "UN"
        )
        return any(u_offset == 0 and n_offset > 0 for u_offset, n_offset in zip(u, n))

    def as_text() -> str:
        rows = [["."] * width for _ in board]
        for piece, mask in chosen:
            for cell, b in bit.items():
                if mask & b:
                    rows[cell[0]][cell[1]] = piece
        return "".join("".join(row) for row in rows)

    search(0, "".join(PIECES))
    return sorted(found)
