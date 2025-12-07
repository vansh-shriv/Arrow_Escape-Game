# main.py

import pygame
import sys
from utils import load_level, direction_delta, is_move_valid, all_cleared

pygame.init()

TILE_SIZE = 80
LINE_WIDTH = 4

BG_COLOR = (240, 240, 240)
LINE_COLOR = (0, 0, 0)
INVALID_COLOR = (200, 60, 60)

# ------------ LOAD LEVEL ------------
GRID_PATH = "levels/level1_grid.txt"
DIR_PATH = "levels/level1_dir.txt"

grid, pieces = load_level(GRID_PATH, DIR_PATH)
ROWS = len(grid)
COLS = len(grid[0])

WIDTH = COLS * TILE_SIZE
HEIGHT = ROWS * TILE_SIZE

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Arrows – Puzzle Escape")

font = pygame.font.SysFont("consolas", 28)

moving_pieces = []   # [{id, cells, dir, ox, oy, vx, vy}]
invalid_piece_id = None
invalid_timer = 0


# ------------ DRAWING HELPERS ------------

def draw_piece(surface, cells, dir_symbol, color, offset_x=0, offset_y=0):
    """Draws a thin, maze-like connected shape + arrowhead (Style B)."""
    centers = {}
    for (r, c) in cells:
        cx = c * TILE_SIZE + TILE_SIZE // 2 + offset_x
        cy = r * TILE_SIZE + TILE_SIZE // 2 + offset_y
        centers[(r, c)] = (cx, cy)

    cells_set = set(cells)

    # draw connections between neighboring cells of this piece
    for (r, c), (cx, cy) in centers.items():
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if (nr, nc) in cells_set and (nr, nc) > (r, c):
                nx, ny = centers[(nr, nc)]
                pygame.draw.line(surface, color, (cx, cy), (nx, ny), LINE_WIDTH)

    # draw arrowhead at furthest cell along direction
    if dir_symbol == ">":
        tip_cell = max(cells, key=lambda rc: rc[1])
    elif dir_symbol == "<":
        tip_cell = min(cells, key=lambda rc: rc[1])
    elif dir_symbol == "^":
        tip_cell = min(cells, key=lambda rc: rc[0])
    else:  # "v"
        tip_cell = max(cells, key=lambda rc: rc[0])

    tx, ty = centers[tip_cell]

    size = TILE_SIZE * 0.35
    half_w = size * 0.6

    if dir_symbol == ">":
        p1 = (tx + size, ty)
        p2 = (tx - size * 0.2, ty - half_w)
        p3 = (tx - size * 0.2, ty + half_w)
    elif dir_symbol == "<":
        p1 = (tx - size, ty)
        p2 = (tx + size * 0.2, ty - half_w)
        p3 = (tx + size * 0.2, ty + half_w)
    elif dir_symbol == "^":
        p1 = (tx, ty - size)
        p2 = (tx - half_w, ty + size * 0.2)
        p3 = (tx + half_w, ty + size * 0.2)
    else:  # "v"
        p1 = (tx, ty + size)
        p2 = (tx - half_w, ty - size * 0.2)
        p3 = (tx + half_w, ty - size * 0.2)

    pygame.draw.polygon(surface, color, [p1, p2, p3])


def draw_board():
    screen.fill(BG_COLOR)

    # grid lines (light)
    for r in range(ROWS + 1):
        y = r * TILE_SIZE
        pygame.draw.line(screen, (210, 210, 210), (0, y), (WIDTH, y), 1)
    for c in range(COLS + 1):
        x = c * TILE_SIZE
        pygame.draw.line(screen, (210, 210, 210), (x, 0), (x, HEIGHT), 1)

    # stationary pieces
    for pid, pdata in pieces.items():
        color = LINE_COLOR
        if pid == invalid_piece_id:
            color = INVALID_COLOR
        draw_piece(screen, pdata["cells"], pdata["dir"], color)

    # moving pieces (overdraw)
    for mp in moving_pieces:
        draw_piece(
            screen,
            mp["cells"],
            mp["dir"],
            LINE_COLOR,
            offset_x=mp["ox"],
            offset_y=mp["oy"],
        )


def find_piece_at_pixel(x, y):
    col = x // TILE_SIZE
    row = y // TILE_SIZE
    if 0 <= row < ROWS and 0 <= col < COLS:
        cell = grid[row][col]
        if cell != ".":
            return cell
    return None


# ------------ ANIMATION ------------

def start_move(piece_id):
    """Prepare a piece for sliding animation."""
    pdata = pieces[piece_id]
    dir_symbol = pdata["dir"]
    dr, dc = direction_delta(dir_symbol)

    # remove from grid
    for (r, c) in pdata["cells"]:
        grid[r][c] = "."

    # add to moving list, remove from pieces dict
    moving_pieces.append({
        "id": piece_id,
        "cells": pdata["cells"],
        "dir": dir_symbol,
        "ox": 0.0,
        "oy": 0.0,
        # 500 px/sec approx
        "vx": dc * 500.0,
        "vy": dr * 500.0,
    })
    del pieces[piece_id]


def update_animations(dt_ms):
    """Move active pieces; remove them once fully outside screen."""
    to_delete = []

    for mp in moving_pieces:
        mp["ox"] += mp["vx"] * (dt_ms / 1000.0)
        mp["oy"] += mp["vy"] * (dt_ms / 1000.0)

        # compute bounding box of piece
        xs = []
        ys = []
        for (r, c) in mp["cells"]:
            cx = c * TILE_SIZE + TILE_SIZE // 2 + mp["ox"]
            cy = r * TILE_SIZE + TILE_SIZE // 2 + mp["oy"]
            xs.append(cx)
            ys.append(cy)

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        if max_x < 0 or min_x > WIDTH or max_y < 0 or min_y > HEIGHT:
            to_delete.append(mp)

    for mp in to_delete:
        moving_pieces.remove(mp)


# ------------ MAIN LOOP ------------

clock = pygame.time.Clock()

while True:
    dt = clock.tick(60)  # milliseconds since last frame

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # don't accept input while something is moving
            if len(moving_pieces) == 0:
                pid = find_piece_at_pixel(*event.pos)
                if pid is not None and pid in pieces:
                    pdata = pieces[pid]
                    if is_move_valid(grid, pdata["cells"], pdata["dir"]):
                        start_move(pid)
                        invalid_piece_id = None
                        invalid_timer = 0
                    else:
                        invalid_piece_id = pid
                        invalid_timer = 250  # ms flash

    if invalid_timer > 0:
        invalid_timer -= dt
        if invalid_timer <= 0:
            invalid_piece_id = None

    update_animations(dt)
    draw_board()

    if all_cleared(grid, pieces, moving_pieces):
        text = font.render("Level Complete!", True, (0, 150, 0))
        rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        screen.blit(text, rect)

    pygame.display.flip()
