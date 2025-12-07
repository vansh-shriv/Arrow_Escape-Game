# utils.py

from collections import deque

def load_level(grid_path, dir_path):
    """Load grid and piece directions from ASCII files."""
    with open(grid_path, "r") as f:
        grid_lines = [line.strip() for line in f.readlines() if line.strip()]

    with open(dir_path, "r") as f:
        dir_lines = [line.strip() for line in f.readlines() if line.strip()]

    grid = [row.split() for row in grid_lines]
    dir_grid = [row.split() for row in dir_lines]

    rows = len(grid)
    cols = len(grid[0])

    assert len(dir_grid) == rows
    assert all(len(r) == cols for r in dir_grid), "Direction file size mismatch"

    pieces = {}

    seen = [[False] * cols for _ in range(rows)]
    dirs = {}

    for r in range(rows):
        for c in range(cols):
            cell = grid[r][c]
            if cell == "." or seen[r][c]:
                continue

            pid = cell
            # BFS to collect all connected cells of this piece
            q = deque([(r, c)])
            seen[r][c] = True
            cells = []

            while q:
                cr, cc = q.popleft()
                cells.append((cr, cc))

                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols:
                        if not seen[nr][nc] and grid[nr][nc] == pid:
                            seen[nr][nc] = True
                            q.append((nr, nc))

            # direction from dir_grid (assume same for all cells)
            d = dir_grid[r][c]
            dirs[pid] = d
            pieces[pid] = {
                "cells": cells,
                "dir": d
            }

    return grid, pieces


def direction_delta(symbol):
    return {
        ">": (0, 1),
        "<": (0, -1),
        "^": (-1, 0),
        "v": (1, 0),
    }.get(symbol, (0, 0))


def is_move_valid(grid, piece_cells, dir_symbol):
    """
    Simulate sliding the piece along the grid.
    Valid if it can leave the board without overlapping other pieces.
    """
    rows = len(grid)
    cols = len(grid[0])
    dr, dc = direction_delta(dir_symbol)

    current_positions = list(piece_cells)
    current_set = set(current_positions)

    while True:
        new_positions = []
        all_outside = True

        for (r, c) in current_positions:
            nr, nc = r + dr, c + dc
            new_positions.append((nr, nc))

            if 0 <= nr < rows and 0 <= nc < cols:
                all_outside = False
                # collision with another piece (not itself)
                if grid[nr][nc] != "." and (nr, nc) not in current_set:
                    return False

        if all_outside:
            # all cells moved outside the board → success
            return True

        current_positions = new_positions
        current_set = set(current_positions)


def all_cleared(grid, pieces, moving_pieces):
    """Game finished when no letters in grid, no active pieces, no animations."""
    return (
        all(cell == "." for row in grid for cell in row) and
        len(pieces) == 0 and
        len(moving_pieces) == 0
    )
