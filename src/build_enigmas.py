"""Build the activity book "Enigmas": a cover and 15 pages of mazes and logic, for readers of about 7 years.

    python src/build_enigmas.py                     -> pdf/enigmas.pdf and pdf/enigmas-gabarito.pdf (the answers)
    python src/build_enigmas.py --nome "Ana"        -> meu-livro/, and the cover says "Livro da Ana"
    python src/build_enigmas.py --saida my-folder   -> the two PDFs go to another folder

Five pages are mazes (2, 5, 8, 11, 14) and ten are puzzles. Seven of the ten are logic (1 sudoku, 4 clues,
6 hidden numbers, 7 rules, 9 arrow codes, 10 blocks and shapes, 13 coordinates). The other three are threads
(3), differences (12) and a last page that mixes (15).

The answers are drawn from the same data as the puzzles (see SOLVE in helpers.py). The sudokus, the clues, the
fruit sums, the pyramids and the turned pieces are checked by code where they are made: one answer only, and for
the sudokus and the pyramids an answer that needs no guess.
The page is one HTML file of SVG drawings, and the browser prints it to PDF.
"""
import argparse
import contextlib
import html
import io
import itertools
import logging
import pathlib
import random
import re
import sys
import tempfile
import zlib

import numpy as np
import pypdf
from PIL import Image
from pypdf.generic import NameObject, NumberObject, StreamObject

import helpers
from helpers import (ANS, BLUE, CARD, CORAL, FILTERS, LILAC, OCHRE, PAGE_CSS, PALE, SAGE, SEPIA, SLATE, WALL,
                     YARN, _a, _inside, arrow, arrow_mark, art, balance, bdot, bubble, card, carve_graph,
                     count_maze, door_maze, empty_spot, frame, hex_maze, house, latin, mark, matrix, note, num,
                     number_dot, page, paint_dot, painted_text, piece, quest_maze, reach, ring_maze, scene,
                     sequence, shape4, sign, start, step, stone, trail, trio, way, weave, write_box, wrote)

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {False: "enigmas.pdf", True: "enigmas-gabarito.pdf"}      # answers? -> the file
LARGE, PALE_WASH = 1000, 180                                     # pixels, and brightness from 0 to 255: see lighter()

WOOL = {"yarn-1": "#ef9a8a", "yarn-2": "#e3b060", "yarn-3": "#9db89f", "yarn-4": "#8fa6c2", "yarn-5": "#b9a1cf",
        "yarn-6": "#f0b48c", "yarn-7": "#6fa5a0"}      # the colour of each ball of yarn


# ------------------------------------------------------------------ small parts

def txt(x: float, y: float, text: str, size: float = 3.9, weight: int = 700, fill: str = SEPIA, anchor: str = "start") -> str:
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Nunito" font-weight="{weight}" '
            f'font-size="{size}" fill="{fill}">{text}</text>')


def clue_card(x: float, y: float, w: float, h: float, title: str, lines: list, size: float = 3.9, pitch: float = 7.4) -> str:
    """A card of clues to read: a small title, then one numbered line for each clue."""
    out = card(x, y, w, h) + txt(x + w / 2, y + 6.6, title, 3.2, 900, SLATE, "middle").replace("<text ", '<text letter-spacing=".5" ')
    for i, line in enumerate(lines):
        ly = y + 14.6 + i * pitch
        out += paint_dot(x + 6.2, ly - 1.4, 2.4, [SAGE, CORAL, OCHRE, BLUE, LILAC][i % 5]) + num(x + 6.2, ly - 1.4, i + 1, 3.2, fill="#fff", weight=900)
        out += txt(x + 11, ly, line, size)
    return out


def count_key(cx: float, cy: float, n, way_: str, blank: bool = False) -> str:
    """A card with a number and an arrow: walk n squares that way. A blank card is there to be filled."""
    edge = f'stroke="{OCHRE}" stroke-width=".6" stroke-dasharray="1.6 1.2"' if blank else f'stroke="{CARD}" stroke-width=".5"'
    out = f'<rect x="{cx - 6:.2f}" y="{cy - 5.4:.2f}" width="12" height="10.8" rx="2.4" fill="#fff" {edge}/>'
    if blank and not helpers.SOLVE:
        return out
    color = ANS if blank else SLATE
    ax = cx + 2.7
    return (out + num(cx - 2.9, cy, n, 6, fill=color, weight=900)
            + f'<g transform="translate({ax:.2f} {cy}) scale(.8) translate({-ax:.2f} {-cy})">{arrow_mark(ax, cy, way_, color)}</g>')


def walk(moves: list, at: tuple, cols: int, rows: int, bushes: set) -> list:
    """The squares a code of (how many, way) visits. It must stay on the board and off the bushes."""
    c, r = at
    seen = [at]
    for n, way_ in moves:
        for _ in range(n):
            c, r = c + {"R": 1, "L": -1}.get(way_, 0), r + {"D": 1, "U": -1}.get(way_, 0)
            assert 0 <= c < cols and 0 <= r < rows and (c, r) not in bushes, (c, r)
            seen.append((c, r))
    return seen


def board(gx: float, gy: float, g: float, cols: int, rows: int, bushes: set, things: dict) -> str:
    out = "".join(f'<rect x="{gx + i * g:.2f}" y="{gy + j * g:.2f}" width="{g}" height="{g}" fill="#fff" stroke="#c9b48a" stroke-width=".45"/>'
                  for j in range(rows) for i in range(cols))
    out += "".join(art("pic-moita", gx + i * g + .7, gy + j * g + .7, g - 1.4, blend=True) for i, j in sorted(bushes))
    return out + "".join(art(n, gx + i * g + .9, gy + j * g + .9, g - 1.8, blend=True) for (i, j), n in things.items())


def fewest_turns(at: tuple, goal: tuple, cols: int, rows: int, bushes: set) -> int:
    """The smallest number of straight runs (commands) that take a walker from at to goal."""
    best = {}
    queue = [(at, None, 0)]
    for cell, came, runs in queue:
        if best.get((cell, came), 99) <= runs:
            continue
        best[(cell, came)] = runs
        for way_, (dc, dr) in {"R": (1, 0), "L": (-1, 0), "D": (0, 1), "U": (0, -1)}.items():
            nxt = (cell[0] + dc, cell[1] + dr)
            if 0 <= nxt[0] < cols and 0 <= nxt[1] < rows and nxt not in bushes:
                queue.append((nxt, way_, runs + (way_ != came)))
    return min(v for (cell, _), v in best.items() if cell == goal)


# ------------------------------------------------------------------ sudoku of 6

def _places(grid: list, r: int, c: int, bh: int, bw: int) -> set:
    """The values (0 to n - 1) that can still go in the empty cell (r, c) of a sudoku with boxes of bh rows x bw columns."""
    n = len(grid)
    used = set(grid[r]) | {grid[i][c] for i in range(n)}
    used |= {grid[i][j] for i in range(r // bh * bh, r // bh * bh + bh) for j in range(c // bw * bw, c // bw * bw + bw)}
    return set(range(n)) - used


def _no_guess(grid: list, bh: int, bw: int) -> bool:
    """Can the sudoku be filled with the two simple steps only? (One value fits a cell; a value fits one
    cell of a line, a column or a box.) When it can, the sudoku has one answer and needs no guess."""
    n = len(grid)
    grid = [row[:] for row in grid]
    units = ([[(r, c) for c in range(n)] for r in range(n)] + [[(r, c) for r in range(n)] for c in range(n)]
             + [[(r, c) for r in range(br, br + bh) for c in range(bc, bc + bw)] for br in range(0, n, bh) for bc in range(0, n, bw)])
    moved = True
    while moved:
        moved = False
        for r in range(n):
            for c in range(n):
                if grid[r][c] is None and len(fit := _places(grid, r, c, bh, bw)) == 1:
                    grid[r][c] = fit.pop()
                    moved = True
        for unit in units:
            for v in range(n):
                spots = [(r, c) for r, c in unit if grid[r][c] is None and v in _places(grid, r, c, bh, bw)]
                if len(spots) == 1 and v not in [grid[r][c] for r, c in unit]:
                    grid[spots[0][0]][spots[0][1]] = v
                    moved = True
    return all(v is not None for row in grid for v in row)


def fair_seed(solution: list, clues: int, seed0: int) -> int:
    """The first seed from seed0 with which helpers.latin gives a sudoku of 4 that needs no guess.
    (latin takes the first seed whose clues leave one answer; a sudoku that _no_guess fills has one answer,
    so latin takes this very seed.)"""
    cells = [(r, c) for r in range(4) for c in range(4)]
    for seed in range(seed0, seed0 + 3000):
        given = set(random.Random(seed).sample(cells, clues))
        if (all(any((r, c) in given for c in range(4)) for r in range(4))
                and _no_guess([[solution[r][c] if (r, c) in given else None for c in range(4)] for r in range(4)], 2, 2)):
            return seed
    raise RuntimeError("no fair sudoku of 4")


def sudoku6(x0: float, y0: float, cell: float, seed0: int, clues: int) -> str:
    """A 6 x 6 number sudoku (boxes of 2 rows x 3 columns) with `clues` given numbers, that _no_guess can fill."""
    base = [[1, 2, 3, 4, 5, 6], [4, 5, 6, 1, 2, 3], [2, 3, 1, 5, 6, 4], [5, 6, 4, 2, 3, 1], [3, 1, 2, 6, 4, 5], [6, 4, 5, 3, 1, 2]]
    cells = [(r, c) for r in range(6) for c in range(6)]
    for seed in range(seed0, seed0 + 4000):
        rng = random.Random(seed)
        digits = rng.sample(range(6), 6)
        rows = [b * 2 + r for b in rng.sample(range(3), 3) for r in rng.sample(range(2), 2)]
        cols = [s * 3 + c for s in rng.sample(range(2), 2) for c in rng.sample(range(3), 3)]
        sol = [[digits[base[r][c] - 1] for c in cols] for r in rows]
        given = set(rng.sample(cells, clues))
        if any(sum((r, c) in given for c in range(6)) == 0 for r in range(6)) or any(sum((r, c) in given for r in range(6)) == 0 for c in range(6)):
            continue
        if _no_guess([[sol[r][c] if (r, c) in given else None for c in range(6)] for r in range(6)], 2, 3):
            break
    else:
        raise RuntimeError("no sudoku of 6")
    if seed != seed0:
        print(f"sudoku6: seed {seed} passes (asked from {seed0})")
    for line in sol + [list(col) for col in zip(*sol)] + [[sol[r][c] for r in range(br, br + 2) for c in range(bc, bc + 3)] for br in (0, 2, 4) for bc in (0, 3)]:
        assert sorted(line) == [0, 1, 2, 3, 4, 5]
    out = f'<rect x="{x0}" y="{y0}" width="{6 * cell}" height="{6 * cell}" rx="2" fill="#fff"/>'
    for r, c in cells:
        cx, cy = x0 + (c + .5) * cell, y0 + (r + .5) * cell
        if (r, c) in given:
            out += f'<rect x="{x0 + c * cell}" y="{y0 + r * cell}" width="{cell}" height="{cell}" fill="{PALE["blue"]}" opacity=".55"/>' + num(cx, cy, sol[r][c] + 1, cell * .52)
        else:
            out += _a(num(cx, cy, sol[r][c] + 1, cell * .52, fill=ANS))
    for i in range(7):
        wv, wh = (1.1 if i % 3 == 0 else .4), (1.1 if i % 2 == 0 else .4)
        out += (f'<line x1="{x0 + i * cell}" y1="{y0}" x2="{x0 + i * cell}" y2="{y0 + 6 * cell}" stroke="{WALL}" stroke-width="{wv}" stroke-linecap="round"/>'
                f'<line x1="{x0}" y1="{y0 + i * cell}" x2="{x0 + 6 * cell}" y2="{y0 + i * cell}" stroke="{WALL}" stroke-width="{wh}" stroke-linecap="round"/>')
    return out


# ------------------------------------------------------------------ a maze in any shape

ROCKET = [(11, 0.2), (13.5, 3), (15.2, 6), (16, 9.5), (16, 16), (20.8, 21), (20.8, 25.8), (16, 23), (14, 23), (14.6, 25.8),
          (7.4, 25.8), (8, 23), (6, 23), (1.2, 25.8), (1.2, 21), (6, 16), (6, 9.5), (6.8, 6), (8.5, 3)]   # on a 22 x 26 grid
WINDOW = {(c, r) for c in range(9, 13) for r in range(10, 14)}


def shape_maze(x0: float, y0: float, cell: float, cols: int, rows: int, poly: list, holes: set, seed0: int,
               length: tuple, newest: float = 0.7) -> tuple:
    """A maze whose cells fill a polygon. The way in is under the lowest cell and the way out is over the
    highest cell. Returns (svg, the point under the way in)."""
    cells = {(c, r) for c in range(cols) for r in range(rows) if _inside(c + .5, r + .5, poly)} - holes
    nbrs = {(c, r): [q for q in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)) if q in cells] for c, r in cells}
    a = max(cells, key=lambda p: (p[1], -abs(p[0] + .5 - cols / 2), p[0]))
    b = min(cells, key=lambda p: (p[1], abs(p[0] + .5 - cols / 2), p[0]))
    for seed in range(seed0, seed0 + 5000):
        links = carve_graph(nbrs, a, random.Random(seed), newest)
        route = way(links, a, b)
        if length[0] <= len(route) <= length[1]:
            break
    else:
        raise RuntimeError("no maze in that shape")
    assert len(reach(links, a)) == len(cells)
    if seed != seed0:
        print(f"shape_maze: seed {seed} passes (asked from {seed0}), {len(cells)} cells, the way is {len(route)}")
    d, floor = [], []
    for c, r in sorted(cells):
        x, y = x0 + c * cell, y0 + r * cell
        floor.append(f"M {x:.2f} {y:.2f} h {cell} v {cell} h {-cell} Z")
        if (c, r - 1) not in cells and (c, r) != b:
            d.append(f"M {x:.2f} {y:.2f} h {cell}")
        if (c - 1, r) not in cells:
            d.append(f"M {x:.2f} {y:.2f} v {cell}")
        if (c + 1, r) not in cells or frozenset(((c, r), (c + 1, r))) not in links:
            d.append(f"M {x + cell:.2f} {y:.2f} v {cell}")
        if ((c, r + 1) not in cells and (c, r) != a) or ((c, r + 1) in cells and frozenset(((c, r), (c, r + 1))) not in links):
            d.append(f"M {x:.2f} {y + cell:.2f} h {cell}")
    out = f'<path class="paint" filter="url(#wash)" d="{" ".join(floor)}" fill="#e6edf5" opacity=".95"/>'
    out += (f'<path d="{" ".join(d)}" fill="none" stroke="{WALL}" stroke-width=".95" stroke-linecap="round" '
            f'filter="url(#pencil)"/>')
    ax, ay = x0 + (a[0] + .5) * cell, y0 + (a[1] + 1) * cell
    bx, by = x0 + (b[0] + .5) * cell, y0 + b[1] * cell
    out += trail([(ax, ay + 3)] + [(x0 + (c + .5) * cell, y0 + (r + .5) * cell) for c, r in route] + [(bx, by - 3)])
    out += arrow(ax, ay + 6.5, ax, ay + 1.2) + start(ax, ay - cell / 2) + arrow(bx, by - 1.2, bx, by - 6.5)
    return out, (ax, ay)


# ------------------------------------------------------------------ numbers that hide

def fruit_sums(x: float, y: float, rows: list, values: dict) -> str:
    """A card of sums made of fruit. rows = lists of tokens: a picture name, a sign, or a number. The last
    row ends in a box. Under the rows, one box for the value of each fruit. Exactly one set of values from
    1 to 20 fits the rows that end in a number."""
    def total(tokens: list, v: dict) -> int:
        t, op = 0, 1
        for tok in tokens:
            if tok in "+-":
                op = 1 if tok == "+" else -1
            else:
                t += op * v[tok]
        return t

    names = list(values)
    fits = [combo for combo in itertools.product(range(1, 21), repeat=len(names))
            if all(total(row[:-1], dict(zip(names, combo))) == row[-1] for row in rows[:-1])]
    assert fits == [tuple(values.values())], fits
    out = card(x, y, 91, 71)
    for j, row in enumerate(rows):
        cy = y + 8.5 + j * 12.2
        cx = x + 9
        for tok in row[:-1]:
            if tok in "+-":
                out += sign(cx, cy, "+" if tok == "+" else "−", 6.4)
                cx += 9
            else:
                out += art(tok, cx - 5.4, cy - 5.4, 10.8, blend=True)
                cx += 12
        out += sign(cx, cy, "=", 6.4)
        if j < len(rows) - 1:
            out += num(cx + 11, cy, row[-1], 7)
        else:
            assert total(row[:-1], values) == row[-1]
            out += write_box(cx + 6, cy - 5.2, 10.4) + wrote(cx + 6, cy - 5.2, row[-1], 10.4)
    out += f'<line x1="{x + 5}" y1="{y + 52.5}" x2="{x + 86}" y2="{y + 52.5}" stroke="{CARD}" stroke-width=".5"/>'
    for i, name in enumerate(names):
        cx = x + 11 + i * 27
        out += (art(name, cx - 5.4, y + 55.5, 10.8, blend=True) + sign(cx + 8.5, y + 61, "=", 5.6)
                + write_box(cx + 12.5, y + 56, 10) + wrote(cx + 12.5, y + 56, values[name], 10))
    return out


def pyramid(cx: float, bottom: float, base: list, given: set, bw: float = 14, bh: float = 9.2) -> str:
    """A number pyramid: each brick is the sum of the two under it. given = the bricks that show their
    number, as (level, place), level 0 = the bottom row. The rest follows, one sum or one take-away at a time."""
    rows = [base]
    while len(rows[-1]) > 1:
        rows.append([p + q for p, q in zip(rows[-1], rows[-1][1:])])
    known = {k: rows[k[0]][k[1]] for k in given}
    moved = True
    while moved:
        moved = False
        for lv in range(1, len(rows)):
            for i in range(len(rows[lv])):
                top, lo, hi = (lv, i), (lv - 1, i), (lv - 1, i + 1)
                if lo in known and hi in known and top not in known:
                    known[top], moved = known[lo] + known[hi], True
                for one, other in ((lo, hi), (hi, lo)):
                    if top in known and one in known and other not in known:
                        known[other], moved = known[top] - known[one], True
    assert all(known.get((lv, i)) == v for lv, row in enumerate(rows) for i, v in enumerate(row)), "the pyramid needs a guess"
    out = ""
    for lv, row in enumerate(rows):
        for i, v in enumerate(row):
            x, y = cx - len(row) * bw / 2 + i * bw, bottom - (lv + 1) * bh
            shown = (lv, i) in given
            out += (f'<rect x="{x + .4:.2f}" y="{y + .4:.2f}" width="{bw - .8:.2f}" height="{bh - .8:.2f}" rx="1.6" '
                    f'fill="{PALE["ochre"] if shown else "#fff"}" stroke="{OCHRE}" stroke-width=".6"/>')
            out += num(x + bw / 2, y + bh / 2, v, 5.2) if shown else _a(num(x + bw / 2, y + bh / 2, v, 5.2, fill=ANS))
    return out


def chain(y: float, values: list, steps: list, given: set, x0: float = 28, pitch: float = 42) -> str:
    """A number machine: a row of stones with a step (+7, -5 ...) on each arrow. given = the stones that show."""
    for (v, w), s in zip(zip(values, values[1:]), steps):
        assert v + s == w
    out = ""
    for i, v in enumerate(values):
        cx = x0 + i * pitch
        out += stone(cx, y, v, i not in given, 7.2)
        if i < len(steps):
            s = steps[i]
            out += arrow(cx + 9.5, y, cx + pitch - 9.5, y)
            out += (f'<rect x="{cx + pitch / 2 - 7:.2f}" y="{y - 12.2:.2f}" width="14" height="8.4" rx="2.4" fill="{PALE["coral"] if s < 0 else PALE["sage"]}"/>'
                    + num(cx + pitch / 2, y - 8, f"{'+' if s > 0 else '−'} {abs(s)}", 5, fill=SLATE, weight=900))
    return out


# ------------------------------------------------------------------ blocks and shapes

def iso_stack(cx: float, low: float, e: float, h: list) -> str:
    """Cubes in piles, seen from above and from one corner. h[r][c] = how many cubes stand on the square of
    row r (0 = the back row) and column c. No pile is higher than the piles behind it, so no cube that
    cannot be worked out is hidden."""
    n = len(h)
    assert all(h[r][c] >= h[r + 1][c] for r in range(n - 1) for c in range(n)) and all(h[r][c] >= h[r][c + 1] for r in range(n) for c in range(n - 1))
    a, top0 = e * 0.866, low - (n + 1) * e
    out = ""
    for s in range(2 * n - 1):
        for r in range(n):
            c = s - r
            if not 0 <= c < n:
                continue
            for k in range(h[r][c]):
                x, y = cx + (c - r) * a, top0 + (c + r) * e / 2 - k * e
                faces = ((f"{x:.2f},{y:.2f} {x + a:.2f},{y + e / 2:.2f} {x:.2f},{y + e:.2f} {x - a:.2f},{y + e / 2:.2f}", "#fdf3d6"),
                         (f"{x - a:.2f},{y + e / 2:.2f} {x:.2f},{y + e:.2f} {x:.2f},{y + 2 * e:.2f} {x - a:.2f},{y + 1.5 * e:.2f}", "#f1d595"),
                         (f"{x:.2f},{y + e:.2f} {x + a:.2f},{y + e / 2:.2f} {x + a:.2f},{y + 1.5 * e:.2f} {x:.2f},{y + 2 * e:.2f}", "#dfb565"))
                out += "".join(f'<polygon points="{pts}" fill="{fill}" stroke="{SEPIA}" stroke-width=".45" stroke-linejoin="round"/>'
                               for pts, fill in faces)
    return out


def _norm(cells) -> tuple:
    mx, my = min(x for x, _ in cells), min(y for _, y in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))


def turned(cells, quarter: int = 1, mirrored: bool = False) -> tuple:
    """A piece turned by quarter turns, after a mirror if asked."""
    cells = [(-x, y) for x, y in cells] if mirrored else list(cells)
    for _ in range(quarter % 4):
        cells = [(-y, x) for x, y in cells]
    return _norm(cells)


def piece_of_squares(cells: tuple, cx: float, cy: float, u: float, color: str) -> str:
    w, h = max(x for x, _ in cells) + 1, max(y for _, y in cells) + 1
    x0, y0 = cx - w * u / 2, cy - h * u / 2
    fill = "".join(f'<rect x="{x0 + x * u:.2f}" y="{y0 + y * u:.2f}" width="{u}" height="{u}" fill="{color}"/>' for x, y in cells)
    edge = "".join(f'<rect x="{x0 + x * u:.2f}" y="{y0 + y * u:.2f}" width="{u}" height="{u}" fill="none" stroke="{SEPIA}" stroke-width=".5"/>'
                   for x, y in cells)
    return f'<g class="paint">{fill}</g>' + edge


def turn_row(y: float, model: tuple, options: list, color: str) -> str:
    """The model piece in a dashed card, then four cards: exactly one holds the model turned (not mirrored)."""
    same = {turned(model, q) for q in range(4)}
    right = [i for i, o in enumerate(options) if _norm(o) in same]
    assert len(right) == 1 and _norm(options[right[0]]) != _norm(model)
    out = card(12, y, 34, 36, model=True) + piece_of_squares(_norm(model), 29, y + 18, 6.6, color) + arrow(48, y + 18, 53, y + 18)
    for i, o in enumerate(options):
        x = 56 + i * 36
        out += card(x, y, 33, 36) + piece_of_squares(_norm(o), x + 16.5, y + 18, 6.6, color) + (frame(x, y, 33, 36) if i == right[0] else "")
    return out


def square_grid(x: float, y: float, cols: int, rows: int, cell: float) -> tuple:
    """A grid of lines, and how many squares of every size are in it."""
    out = f'<rect x="{x}" y="{y}" width="{cols * cell}" height="{rows * cell}" fill="{PALE["blue"]}" stroke="{SLATE}" stroke-width=".9" stroke-linejoin="round"/>'
    out += "".join(f'<line x1="{x + i * cell}" y1="{y}" x2="{x + i * cell}" y2="{y + rows * cell}" stroke="{SLATE}" stroke-width=".7"/>' for i in range(1, cols))
    out += "".join(f'<line x1="{x}" y1="{y + j * cell}" x2="{x + cols * cell}" y2="{y + j * cell}" stroke="{SLATE}" stroke-width=".7"/>' for j in range(1, rows))
    return out, sum((cols - k + 1) * (rows - k + 1) for k in range(1, min(cols, rows) + 1))


# ------------------------------------------------------------------ page 1: sudoku

def p1() -> str:
    """Two sudokus of 4 (shapes, colours) with five clues each, and a number sudoku of 6. None needs a guess."""
    first = [[1, 3, 0, 2], [0, 2, 1, 3], [3, 1, 2, 0], [2, 0, 3, 1]]
    second = [[2, 0, 3, 1], [1, 3, 0, 2], [0, 2, 1, 3], [3, 1, 2, 0]]
    shapes = latin(24, 66, 17, first, 5, fair_seed(first, 5, 1), lambda v, cx, cy: shape4("ctsd"[v], cx, cy, 4.8))
    balls = latin(118, 66, 17, second, 5, fair_seed(second, 5, 3), lambda v, cx, cy: art(YARN[v], cx - 7, cy - 7, 14, blend=True),
                    lambda cx, cy: empty_spot(cx, cy, 5.6))
    tip = (card(142, 214, 56, 44) + txt(170, 221, "DICA", 3.2, 900, SLATE, "middle")
           + "".join(txt(170, 229 + i * 6, t, 3.7, anchor="middle") for i, t in enumerate(
               ("Comece pela linha, pela", "coluna ou pelo quadro", "mais cheio. Que número", "ainda falta ali?"))))
    body = f"""
  {step(53, 1, SAGE, "Sudoku das figuras e sudoku dos novelos: complete os dois.")}
  {note(22, 59.5, "Cada um aparece uma vez só em cada linha, em cada coluna e em cada quadro de 4.")}
  {shapes}{balls}
  {step(146, 2, CORAL, "Sudoku dos números: escreva de 1 a 6.")}
  {note(22, 152.5, "Cada número aparece uma vez só em cada linha, em cada coluna e em cada quadro de 6.")}
  {sudoku6(18, 158, 20, 22, 14)}
  {art("cat-sit", 148, 162, 46, blend=True)}{tip}
"""
    return page(1, "Sudoku", "pense antes de escrever", [
        "Trabalha o raciocínio lógico.", "Nenhum quadro precisa de chute:", "sempre há um quadrinho certo."], body)


# ------------------------------------------------------------------ pages 2, 5, 8, 11, 14: mazes

def p2() -> str:
    """A maze with four ways in and one that works, and a maze of seven rings."""
    doors, good = [("L", 1), ("L", 5), ("L", 9), ("L", 13)], 1
    letters = "".join(bubble(25, 60 + (r + .5) * 7, 4, ch, size=5.2) for ch, (_, r) in zip("ABCD", doors))
    rings, _ = ring_maze(105, 242, 7, 5.2, [8, 16, 16, 32, 32, 32, 32], 35, (34, 90), [16])
    body = f"""
  {step(53, 1, SAGE, "Só uma entrada leva o gatinho até a caminha. Circule a letra certa.")}
  {art("cat-walk", 1, 101, 19, flip=True, blend=True)}{letters}{mark(25, 60 + (doors[good][1] + .5) * 7, 5.4)}
  {door_maze(36, 60, 7, 23, 15, 96, doors, good, ("B", 21), (50, 120), 12)}
  {art("pic-caminha", 176, 167, 21, blend=True)}
  {step(191, 2, CORAL, "Leve o outro gatinho até o novelo, no meio do labirinto.")}
  {art("cat-sit", 26, 229, 27, blend=True)}
  {rings}
  {art("pic-borboleta", 163, 202, 15, blend=True)}{art("pic-moita", 166, 262, 18, blend=True)}
"""
    return page(2, "Quatro entradas", "só uma chega lá", [
        "Trabalha o planejamento.", "Teste cada entrada com o dedo", "antes de usar o lápis."], body)


def p5() -> str:
    """A maze with five things to reach in order, and a honeycomb maze."""
    stops = ["pic-peixe", "pic-leite", "yarn-4", "pic-bola", "pic-caminha"]
    order = "".join(art(n, 121 + i * 15, 46.6, 9, blend=True) + (arrow(131.2 + i * 15, 51.2, 134.6 + i * 15, 51.2) if i < 4 else "")
                    for i, n in enumerate(stops))
    hive, ay, by, right = hex_maze(30, 184, 5.6, 15, 11, 13, 2, 8, (60, 130))
    body = f"""
  {step(53, 1, SAGE, "Leve o gatinho a cada coisa, nesta ordem:")}{order}
  {art("cat-walk", 10, 60, 23, flip=True, blend=True)}
  {quest_maze(36, 60, 7.4, 21, 14, 2, ("L", 1), stops, 18)}
  {step(176, 2, CORAL, "Leve a abelha até a flor pelos favos da colmeia.")}
  {art("pic-abelha", 8, ay - 9, 18, blend=True)}
  {hive}
  {art("pic-flor", right + 2, by - 10, 20, blend=True)}
"""
    return page(5, "Na ordem certa", "um passo de cada vez", [
        "Trabalha planejar em etapas.", "Resolva um trecho de cada vez:", "primeiro o peixe, depois o leite..."], body)


def p8() -> str:
    """A maze in the shape of a rocket, and a long maze."""
    x0, y0, cell = 36.8, 62, 6.2
    rocket, (ax, ay) = shape_maze(x0, y0, cell, 22, 26, ROCKET, WINDOW, 6, (95, 170), newest=0.85)
    wx, wy = x0 + 11 * cell, y0 + 12 * cell
    window = (f'<circle cx="{wx:.2f}" cy="{wy:.2f}" r="{cell * 1.9:.2f}" fill="#fff" stroke="{WALL}" stroke-width=".9"/>'
              + art("pic-gato", wx - cell * 1.75, wy - cell * 1.75, cell * 3.5, blend=True))
    sky = "".join(art(n, x, y, s, blend=True) for n, x, y, s in (
        ("pic-lua", 164, 62, 26), ("pic-estrela", 22, 66, 13), ("pic-estrela", 148, 112, 9), ("pic-estrela", 30, 132, 8),
        ("pic-estrela", 178, 150, 12), ("pic-estrela", 12, 176, 10), ("pic-nuvem", 4, 208, 26), ("pic-nuvem", 176, 204, 24)))
    body = f"""
  {step(53, 1, SAGE, "Entre por baixo do foguete e saia pela ponta.")}
  {sky}{rocket}{window}
  {step(240, 2, CORAL, "Leve o cachorro até o osso.")}
  {art("pic-cachorro", 8, 251, 20, blend=True)}
  {door_maze(31, 246, 6.4, 23, 6, 19, [("L", 2)], 0, ("R", 4), (60, 120), 0)}
  {art("pic-osso", 181, 268, 15, blend=True)}
"""
    return page(8, "O foguete", "da base até a ponta", [
        "Trabalha a persistência.", "Se errar, volte até a última", "curva e tente outro caminho."], body)


def p11() -> str:
    """A maze of nine rings with four animals at four doors, and a small maze with three doors."""
    rings, at = ring_maze(105, 150, 8, 8.4, [8, 16, 16, 32, 32, 32, 64, 64, 64], 18232, (60, 170), [8, 24, 40, 56], good=2, min_run=20)
    pets = "".join(art(n, x - 11, y - 11, 22, blend=True) for n, (x, y) in zip(("cat-sit", "pic-coelho", "pic-cachorro", "pic-rato"), at))
    doors, good = [("L", 0), ("L", 2), ("L", 4)], 1
    beasts = (("pic-tartaruga", True), ("pic-pato", True), ("pic-ourico", True))
    animals = "".join(art(n, 25, 252 + (r + .5) * 6.6 - 6.5, 13, flip=f, blend=True) for (n, f), (_, r) in zip(beasts, doors))
    body = f"""
  {step(53, 1, SAGE, "Só um bicho consegue chegar ao novelo. Qual? Circule.")}
  {rings}{pets}{mark(at[2][0], at[2][1], 12.5)}
  {step(246, 2, CORAL, "Qual bicho chega até o lago? Circule.")}
  {animals}{mark(31.5, 252 + (doors[good][1] + .5) * 6.6, 7.6)}
  {door_maze(46, 252, 6.6, 20, 5, 36, doors, good, ("R", 2), (24, 70), 6)}
  {art("pic-lago", 180, 259, 18, blend=True)}
"""
    return page(11, "Labirinto gigante", "qual bicho chega?", [
        "Trabalha a atenção por mais tempo.", "Vale descansar e continuar", "do ponto onde parou."], body)


def p14() -> str:
    """One maze of 728 cells with four ways out, and fish to count on the right way. Seven more fish lie in
    dead ends: with eight, one would lie one step from the start, and it could well be counted by mistake."""
    doors, good, fish = [("B", 2), ("B", 9), ("B", 16), ("B", 23)], 2, 9
    letters = "".join(bubble(30 + (c + .5) * 6.4, 250.2, 4.3, ch, size=5.6) for ch, (_, c) in zip("ABCD", doors))
    body = f"""
  {step(53, 1, SAGE, "Por qual saída o gatinho sai do labirinto? Circule a letra.")}
  {art("cat-walk", 5, 56, 23, flip=True, blend=True)}
  {door_maze(30, 60, 6.4, 26, 28, 13155, doors, good, ("L", 1), (130, 320), 25, start_at="target", pic="pic-peixe", on_path=fish, decoys=7)}
  {letters}{mark(30 + (doors[good][1] + .5) * 6.4, 250.2, 5.8)}
  {note(22, 273, "Quantos peixes ele pega no caminho certo?", 4.8)}{write_box(121, 266, 10.5)}{wrote(121, 266, fish, 10.5)}
  {art("pic-casa", 150, 262, 22, blend=True)}{art("cat-sleep", 175, 266, 20, blend=True)}
"""
    return page(14, "O grande labirinto", "quatro saídas, uma certa", [
        "Trabalha estratégia.", "Dica: comece pelas saídas e veja", "qual caminho volta até o gatinho."], body)


# ------------------------------------------------------------------ page 3: threads

def p3() -> str:
    """Seven threads of one colour, then six hollow threads to colour."""
    ys = [66 + i * 17 for i in range(7)]
    cats = (("cat-sit", False), ("cat-lick", False), ("cat-walk", True), ("cat-behind", False), ("cat-stretch", True),
            ("cat-lie", True), ("cat-stand", True))
    balls = ("yarn-4", "yarn-7", "yarn-2", "yarn-5", "yarn-1", "yarn-3", "yarn-6")      # top to bottom, on the right
    goes = (3, 5, 1, 6, 0, 4, 2)    # where each cat's thread ends: this order forces 12 crossings
    threads = weave([(46, y) for y in ys], [(158, ys[k]) for k in goes], 58, 176, 1, amp=14, cross=(12, 17))
    a1 = ""
    for i, ((name, flip), y) in enumerate(zip(cats, ys)):
        a1 += number_dot(16.5, y, i + 1, 3.8) + art(name, 24, y - 8.5, 17, flip=flip, blend=True)
    a1 += "".join(f'<path d="{d}" fill="none" stroke="#6a7389" stroke-width="1.4" stroke-linecap="round"/>' for d in threads)
    a1 += "".join(start(46, y) for y in ys)
    a1 += "".join(art(n, 161, y - 7.5, 15) + write_box(182, y - 5, 10) + wrote(182, y - 5, goes.index(k) + 1)
                  for k, (n, y) in enumerate(zip(balls, ys)))

    ys2 = [205 + i * 15.4 for i in range(6)]
    wool6 = ("yarn-1", "yarn-4", "yarn-2", "yarn-5", "yarn-3", "yarn-7")
    pets = (("cat-jump", False), ("pic-cachorro", False), ("cat-sleep", False), ("pic-coelho", True), ("cat-back", False), ("pic-rato", True))
    goes2 = (2, 4, 0, 5, 1, 3)      # where each ball's thread ends
    wool = weave([(38, y) for y in ys2], [(156, ys2[k]) for k in goes2], 197, 289, 3, amp=13, cross=(7, 12))
    a2 = "".join(f'<path d="{d}" fill="none" stroke="#8b8f9c" stroke-width="3.1" stroke-linecap="round"/>' for d in wool)
    a2 += "".join(f'<path d="{d}" fill="none" stroke="{WOOL[n] if helpers.SOLVE else "#fff"}" stroke-width="1.9" stroke-linecap="round"/>'
                  for d, n in zip(wool, wool6))
    a2 += "".join(art(n, 17, y - 7.5, 15) for n, y in zip(wool6, ys2))
    a2 += "".join(art(n, 160, y - 8.5, 17, flip=f, blend=True) for (n, f), y in zip(pets, ys2))
    dog = WOOL[wool6[goes2.index([n for n, _ in pets].index("pic-cachorro"))]]
    body = f"""
  {step(53, 1, SAGE, "De quem é cada novelo? Siga o fio e escreva o número do gatinho.")}
  {a1}
  {step(187, 2, CORAL, "Pinte cada fio com a cor do seu novelo.")}
  {note(22, 193.5, "De que cor é o novelo do cachorro? Pinte a bolinha:")}{empty_spot(133, 192, 3.6)}{_a(paint_dot(133, 192, 3.1, dog))}
  {a2}
"""
    return page(3, "Fios embolados", "siga o fio até o fim", [
        "Trabalha o olhar que segue a linha.", "Nos cruzamentos, siga em frente,", "sem mudar de fio."], body)


# ------------------------------------------------------------------ page 4: clues

def p4() -> str:
    """Who lives in each of four houses, four animals in order of weight, and the places of a race."""
    pets = {"gato": "cat-sit", "cachorro": "pic-cachorro", "coelho": "pic-coelho", "rato": "pic-rato"}
    roofs = (("vermelha", "#e2725b"), ("amarela", "#efc04a"), ("azul", "#7f9cc7"), ("verde", "#7fb07a"))
    rules = (lambda p: p["cachorro"] == 2, lambda p: abs(p["gato"] - p["cachorro"]) == 1, lambda p: p["gato"] != 3,
             lambda p: abs(p["rato"] - p["gato"]) != 1)
    fits = [p for p in (dict(zip(pets, perm)) for perm in itertools.permutations(range(4))) if all(rule(p) for rule in rules)]
    assert len(fits) == 1, fits
    lives = fits[0]                                # the house (0 to 3, from the left) of each animal
    a1 = clue_card(12, 58, 86, 68, "PISTAS", ["O cachorro mora na casa azul.", "O gato é vizinho do cachorro.",
                                              "O gato não mora na casa verde.", "O rato não é vizinho do gato."], pitch=10.5)
    a1 += txt(55, 120.5, "Vizinho = mora na casa ao lado.", 3.3, 600, anchor="middle")
    xs = (112, 136.5, 161, 185.5)
    for i, name in enumerate(("gato", "rato", "cachorro", "coelho")):         # the animals on top, in another order
        a1 += art(pets[name], xs[i] - 10, 58, 20, blend=True) + bdot(xs[i], 81.5) + trail([(xs[i], 81.5), (xs[lives[name]], 93.5)], 0.9)
    for i, (word, tone) in enumerate(roofs):
        a1 += bdot(xs[i], 93.5) + house(xs[i] - 11.5, 95, 23, tone) + txt(xs[i], 124.5, word, 3.3, 800, anchor="middle")

    weighs = (("pic-cachorro", "cat-sit"), ("pic-coelho", "pic-rato"), ("cat-sit", "pic-coelho"))    # heavy, light
    heavier = {h: l for h, l in weighs}
    order = ["pic-cachorro"]
    while order[-1] in heavier:
        order.append(heavier[order[-1]])
    assert order == ["pic-cachorro", "cat-sit", "pic-coelho", "pic-rato"]      # one chain, from the heaviest
    a2 = ""
    for i, (heavy, light) in enumerate(weighs):
        cx = 43 + i * 62
        one = balance(cx, 146, 17, heavy, light, 17)
        a2 += f'<g transform="translate({2 * cx} 0) scale(-1 1)">{one}</g>' if i == 1 else one    # the middle one is mirrored
    for i, name in enumerate(("cat-sit", "pic-rato", "pic-cachorro", "pic-coelho")):
        x = 30 + i * 40
        a2 += (card(x, 199, 34, 21) + art(name, x + 2, 200.5, 18, blend=True) + write_box(x + 21.5, 204.5, 10)
               + wrote(x + 21.5, 204.5, 4 - order.index(name)))

    runners = ("coelho", "gato", "tartaruga")
    race = [p for p in (dict(zip(runners, perm)) for perm in itertools.permutations((1, 2, 3)))
            if p["coelho"] < p["gato"] and p["tartaruga"] != 3 and p["coelho"] != 1]
    assert len(race) == 1, race
    a3 = clue_card(12, 239, 92, 48, "PISTAS", ["O coelho chegou antes do gato.", "A tartaruga não chegou por último.",
                                               "O coelho não ganhou a corrida."], pitch=10.5)
    for i, (name, pic, flip) in enumerate((("coelho", "pic-coelho", False), ("gato", "cat-walk", False), ("tartaruga", "pic-tartaruga", True))):
        x = 113 + i * 29
        a3 += (art(pic, x, 239, 24, flip=flip, blend=True) + write_box(x + 5, 266, 11) + wrote(x + 5, 266, race[0][name], 11)
               + txt(x + 17.5, 272, "º", 6, 800, SLATE))
    a3 += txt(155, 285.5, "1º, 2º ou 3º lugar?", 3.5, 600, anchor="middle")
    body = f"""
  {step(53, 1, SAGE, "Quem mora em cada casa? Leia as pistas e ligue.")}
  {a1}
  {step(136, 2, CORAL, "Olhe as balanças: escreva 1 no mais leve, depois 2, 3 e 4 no mais pesado.")}
  {a2}
  {step(232, 3, OCHRE, "Quem ganhou a corrida? Leia as pistas e escreva o lugar de cada um.")}
  {a3}
"""
    return page(4, "Detetive", "leia as pistas", [
        "Trabalha a dedução.", "Leiam uma pista de cada vez e", "risquem o que não pode ser."], body)


# ------------------------------------------------------------------ page 6: hidden numbers

def p6() -> str:
    """Sums of fruit with hidden values, number pyramids, and number machines."""
    one = fruit_sums(12, 58, [["pic-maca", "+", "pic-maca", 12], ["pic-maca", "+", "pic-pera", 10], ["pic-pera", "+", "pic-uva", 7],
                              ["pic-maca", "+", "pic-pera", "+", "pic-uva", 13]], {"pic-maca": 6, "pic-pera": 4, "pic-uva": 3})
    two = fruit_sums(107, 58, [["pic-banana", "+", "pic-banana", "+", "pic-banana", 15], ["pic-morango", "-", "pic-banana", 3],
                               ["pic-morango", "+", "pic-laranja", 10], ["pic-banana", "+", "pic-morango", "-", "pic-laranja", 11]],
                     {"pic-banana": 5, "pic-morango": 8, "pic-laranja": 2})
    walls_ = (pyramid(43, 190, [4, 3, 5, 2], {(0, 0), (0, 1), (0, 2), (0, 3)})
              + pyramid(105, 190, [6, 2, 7, 5], {(0, 0), (0, 2), (1, 0), (1, 2)})
              + pyramid(167, 190, [5, 4, 3, 6], {(3, 0), (2, 0), (1, 0), (0, 0), (0, 3)}))
    machines = (chain(222, [8, 15, 10, 30], [7, -5, 20], {0}) + chain(247, [25, 35, 29, 40], [10, -6, 11], {0})
                + chain(272, [6, 10, 20, 15], [4, 10, -5], {2}))
    body = f"""
  {step(53, 1, SAGE, "Cada fruta vale um número. Descubra o valor de cada uma.")}
  {one}{two}
  {step(138, 2, CORAL, "Pirâmides: cada tijolo é a soma dos dois tijolos de baixo.")}
  {note(22, 144.5, "Se faltar um tijolo de baixo, faça a conta ao contrário: 12 − 7 = 5.")}
  {walls_}
  {step(202, 3, OCHRE, "Máquinas de números: siga as setas e escreva os resultados.")}
  {machines}
  {art("cat-reach", 167, 252, 28, blend=True)}{txt(168, 243.5, "Na última,", 3.3, 700)}{txt(168, 248, "comece pelo 20!", 3.3, 700)}
"""
    return page(6, "Contas secretas", "que número se esconde?", [
        "Trabalha somar, tirar e deduzir.", "Nas frutas, comece pela linha", "que tem uma fruta só."], body)


# ------------------------------------------------------------------ page 7: rules

def p7() -> str:
    """Number rows that follow a rule, two grids with a missing piece, and four rows of shapes."""
    rows = ((3, 6, 9, 12, 15, 18, 21), (60, 55, 50, 45, 40, 35, 30), (1, 2, 4, 7, 11, 16, 22), (1, 2, 4, 8, 16, 32, 64),
            (1, 1, 2, 3, 5, 8, 13))
    a1 = "".join(stone(24 + i * 14.6, 66 + j * 13.2, v, i >= 5, 5.8) for j, row in enumerate(rows) for i, v in enumerate(row))
    a1 += (card(124, 61, 74, 33) + txt(161, 68, "DICA", 3.2, 900, SLATE, "middle")
           + "".join(txt(161, 75 + i * 5.4, t, 3.6, anchor="middle") for i, t in enumerate(
               ("Quanto muda de um número para", "o seguinte? Em algumas linhas a", "mudança cresce. Na última linha,",
                "some os dois números de antes!")))
           + art("cat-lie", 143, 93, 36, blend=True))
    kinds, tones = "cts", (CORAL, BLUE, OCHRE)
    both = [(kinds[(r + c) % 3], tones[(c - r) % 3]) for r in range(3) for c in range(3)]      # each shape and each colour once in a line
    assert all(len({b[k] for b in line}) == 3 for k in (0, 1)
               for line in [both[i * 3:i * 3 + 3] for i in range(3)] + [both[i::3] for i in range(3)])
    by_two = [(lambda cx, cy, k=k, t=t: piece(k, t, cx, cy, 5.4)) for k, t in both]
    last = both[8]
    wrong = [(last[0], tones[(tones.index(last[1]) + 1) % 3]), (kinds[(kinds.index(last[0]) + 1) % 3], last[1])]
    grown = [(kinds[r], tones[(r + c) % 3], c + 1) for r in range(3) for c in range(3)]         # the count grows, the colour slides
    by_count = [(lambda cx, cy, k=k, t=t, n=n: trio(k, t, n, cx, cy)) for k, t, n in grown]
    k9, t9, n9 = grown[8]
    a2 = (matrix(14, 139, 19, by_two, [lambda cx, cy: piece(*wrong[0], cx, cy, 5.4), lambda cx, cy: piece(*last, cx, cy, 5.4),
                                         lambda cx, cy: piece(*wrong[1], cx, cy, 5.4)], 1, 77)
          + matrix(108, 139, 19, by_count, [lambda cx, cy: trio(k9, tones[(tones.index(t9) + 1) % 3], n9, cx, cy),
                                              lambda cx, cy: trio(k9, t9, n9 - 1, cx, cy),
                                              lambda cx, cy: trio(k9, t9, n9, cx, cy)], 2, 171))
    body = f"""
  {step(53, 1, SAGE, "Descubra a regra de cada linha e escreva os dois números que faltam.")}
  {a1}
  {step(133, 2, CORAL, "Qual peça completa cada quadro? Circule.")}
  {a2}
  {step(209, 3, OCHRE, "Descubra a regra e desenhe as 3 figuras que faltam.")}
  {sequence(220.5, "ccttssddcc")}{sequence(239, "cttsssctts")}{sequence(257.5, "sdssdsssds")}{sequence(276, "ctcscdctcs")}
"""
    return page(7, "Padrões", "descubra a regra", [
        "Trabalha padrões e regras.", "Peça para a criança dizer a regra", "em voz alta antes de responder."], body)


# ------------------------------------------------------------------ page 9: arrow codes

CAT_BLOCK = [(2, "R"), (2, "D"), (4, "R"), (2, "U"), (2, "R"), (7, "D"), (8, "L"), (7, "U")]   # a cat's head on a dotted grid


def p9() -> str:
    """Follow a code of numbers and arrows, draw a picture with a code, and write a code."""
    gx, gy, g = 14, 64, 11
    bushes = {(1, 0), (1, 1), (4, 1), (5, 2), (7, 1), (7, 3), (2, 3), (4, 3), (1, 4)}
    things = {(0, 0): "cat-sit", (8, 0): "pic-peixe", (8, 4): "pic-leite", (4, 4): "yarn-4", (0, 4): "pic-caminha"}
    code = [(2, "D"), (3, "R"), (2, "U"), (3, "R"), (4, "D"), (2, "R")]
    seen = walk(code, (0, 0), 9, 5, bushes)
    assert seen[-1] == (8, 4) and not set(seen[1:-1]) & set(things)
    a1 = board(gx, gy, g, 9, 5, bushes, things) + mark(gx + 8.5 * g, gy + 4.5 * g, g * .6)
    a1 += trail([(gx + (c + .5) * g, gy + (r + .5) * g) for c, r in seen], 0.9, .6)
    a1 += note(122, 72, "O código do caminho:", 4.2) + "".join(count_key(129 + i * 12.6, 82, n, w) for i, (n, w) in enumerate(code))
    a1 += (count_key(129, 104, 3, "R") + txt(138, 102.5, "quer dizer: ande 3 casas", 3.6) + txt(138, 107.5, "para a direita.", 3.6))

    dx, dy, u = 22, 144, 7.4
    dots = "".join(f'<circle cx="{dx + c * u:.2f}" cy="{dy + r * u:.2f}" r=".6" fill="#aab1c0"/>' for r in range(8) for c in range(9))
    c, r, corners = 0, 0, [(0, 0)]
    for n, w in CAT_BLOCK:
        c, r = c + n * {"R": 1, "L": -1}.get(w, 0), r + n * {"D": 1, "U": -1}.get(w, 0)
        assert 0 <= c <= 8 and 0 <= r <= 7
        corners.append((c, r))
    assert corners[-1] == (0, 0)                   # the line closes
    a2 = dots + start(dx, dy) + trail([(dx + c * u, dy + r * u) for c, r in corners], 1.1)
    a2 += "".join(count_key(108 + (i % 4) * 15, 153 + (i // 4) * 14.5, n, w) for i, (n, w) in enumerate(CAT_BLOCK))
    a2 += (note(100, 187, "Que bicho apareceu?", 4.2) + f'<line x1="143" y1="187.6" x2="182" y2="187.6" stroke="{SEPIA}" stroke-width=".4"/>'
           + _a(txt(162, 186.4, "um gato", 4.6, 900, ANS, "middle")) + txt(100, 194, "Desenhe os olhos, o nariz e os bigodes.", 3.6, 600))

    hx, hy, g3 = 14, 226, 12
    hedge = {(1, 0), (0, 2), (2, 2), (4, 0), (4, 1), (4, 2), (6, 3)}
    mine, other = ([(1, "D"), (3, "R"), (2, "D"), (2, "R"), (3, "U"), (2, "R")],        # every code of 6 commands that
                   [(1, "D"), (1, "R"), (2, "D"), (4, "R"), (3, "U"), (2, "R")])        # works: the tests search the board
    for right in (mine, other):
        assert walk(right, (0, 0), 8, 4, hedge)[-1] == (7, 0) and fewest_turns((0, 0), (7, 0), 8, 4, hedge) == len(right)
    a3 = board(hx, hy, g3, 8, 4, hedge, {(0, 0): "pic-cachorro", (7, 0): "pic-osso"})
    a3 += "".join(trail([(hx + (c + .5) * g3, hy + (r + .5) * g3) for c, r in walk(right, (0, 0), 8, 4, hedge)], 0.9, .6)
                  for right in (mine, other))
    a3 += note(117, 234, "Use 6 comandos, um em cada quadro:", 4) + "".join(count_key(123 + i * 13.8, 246, n, w, blank=True) for i, (n, w) in enumerate(mine))
    a3 += txt(117, 262, "Confira com o dedo: o cachorro não", 3.6, 600) + txt(117, 267, "pode pisar em nenhuma moita.", 3.6, 600)
    a3 += _a(txt(117, 275.5, "Há duas respostas certas. A outra é:", 3.6, 900, ANS)
             + "".join(count_key(123 + i * 13.8, 283.5, n, w, blank=True) for i, (n, w) in enumerate(other)))
    body = f"""
  {step(53, 1, SAGE, "Siga o código sem pisar nas moitas. Aonde o gatinho chega? Circule.")}
  {a1}
  {step(134, 2, CORAL, "Desenhe com o código: comece no ponto verde e siga os comandos.")}
  {a2}
  {step(217, 3, OCHRE, "Agora é a sua vez: escreva o código que leva o cachorro até o osso.")}
  {a3}
"""
    return page(9, "Programador", "dê as ordens certas", [
        "Trabalha seguir ordens em sequência.", "É o começo da programação:", "um comando de cada vez."], body)


# ------------------------------------------------------------------ page 10: blocks and shapes

def p10() -> str:
    """Count cubes in piles, find the turned piece among mirrored ones, and count squares of every size."""
    piles = ([[2, 1], [1, 1]], [[3, 2, 1], [2, 1, 0], [1, 0, 0]], [[3, 2, 2], [2, 2, 1], [1, 1, 1]], [[3, 3, 2], [3, 2, 1], [2, 1, 0]])
    a1 = ""
    for i, h in enumerate(piles):
        cx = 34 + i * 47.5
        a1 += iso_stack(cx, 116, 8, h) + write_box(cx - 5.5, 120, 11) + wrote(cx - 5.5, 120, sum(map(sum, h)), 11)
    p_piece = ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2))
    f_piece = ((1, 0), (2, 0), (0, 1), (1, 1), (1, 2))
    u_piece, t_piece = ((0, 0), (2, 0), (0, 1), (1, 1), (2, 1)), ((0, 0), (1, 0), (2, 0), (1, 1), (1, 2))
    a2 = (turn_row(150, p_piece, [turned(p_piece, 1, True), turned(u_piece, 1), turned(p_piece, 2), turned(p_piece, 3, True)], "#a9c0dc")
          + turn_row(189.5, f_piece, [turned(f_piece, 2, True), turned(f_piece, 3), turned(t_piece, 1), turned(f_piece, 1, True)], "#f3b3a6"))
    a3 = ""
    for x, cols, rows, cell in ((22, 2, 2, 13), (82, 3, 2, 11.5), (148, 3, 3, 10)):
        grid, total = square_grid(x, 247 + (30 - rows * cell) / 2, cols, rows, cell)
        a3 += grid + write_box(x + cols * cell + 5, 256.5, 11) + wrote(x + cols * cell + 5, 256.5, total, 11)
    body = f"""
  {step(53, 1, SAGE, "Quantos cubos há em cada pilha? Conte também os escondidos.")}
  {a1}
  {step(139.5, 2, CORAL, "Qual peça é igual ao modelo, só que girada? Circule.")}
  {note(22, 146, "Cuidado: as outras estão espelhadas ou têm outra forma.")}
  {a2}
  {step(236, 3, OCHRE, "Quantos quadrados há em cada figura? Conte os pequenos e os grandes.")}
  {a3}
  {txt(105, 286, "Dica: quatro quadrados pequenos juntos formam um quadrado grande.", 3.6, 600, anchor="middle")}
"""
    return page(10, "Blocos e formas", "gire na cabeça", [
        "Trabalha a visão do espaço.", "Montem as pilhas com cubos ou", "dados de verdade para conferir."], body)


# ------------------------------------------------------------------ page 12: differences

GARDEN = [  # name, x, y, size, mirrored: the picture of the twelve-differences game, 186 x 68 mm
    ("pic-sol", 164, -3, 21, False), ("pic-nuvem", 8, 1, 24, False), ("pic-nuvem", 66, -3, 20, False),
    ("pic-aviao", 98, 1, 22, False), ("pic-pipa", 42, 4, 17, False), ("pic-casa", 2, 20, 40, False),
    ("pic-arvore", 138, 6, 48, False), ("pic-moita", 40, 50, 16, False), ("pic-flor", 58, 47, 14, False),
    ("pic-flor", 126, 50, 13, False), ("pic-cachorro", 70, 28, 30, False), ("cat-sit", 104, 36, 22, False),
    ("cat-lie", 16, 52, 18, False), ("pic-borboleta", 124, 22, 11, False), ("pic-bola", 98, 58, 10, False),
    ("pic-lago", 150, 53, 18, False), ("pic-cogumelos", 174, 55, 11, False), ("pic-pato", 153, 45, 12, False),
]
CHANGES = {  # the twelve changes of the second picture: index in GARDEN -> new entry, or None = taken away
    0: ("pic-lua", 166, -1, 17, False), 2: None, 3: ("pic-aviao", 98, 1, 22, True), 4: ("pic-balao", 43, 3, 17, False),
    6: ("pic-arvore", 146, 18, 36, False), 8: None, 10: ("pic-coelho", 73, 32, 26, False), 11: ("cat-sit", 104, 36, 22, True),
    12: ("cat-sleep", 16, 52, 18, False), 13: ("pic-borboleta", 128, 36, 11, False), 14: ("yarn-1", 98, 58, 10, False), 16: None,
}


def p12() -> str:
    """Two cats that are the same among mirror traps, and a twelve-differences game."""
    cats = (("cat-walk", False), ("cat-stand", True), ("cat-jump", False), ("cat-lick", False), ("cat-stand", False), ("cat-sit", True),
            ("cat-stretch", False), ("cat-walk", True), ("cat-lick", True), ("cat-jump", False), ("cat-sit", False), ("cat-stretch", True))
    twins = [g for g in set(cats) if cats.count(g) == 2]
    assert len(twins) == 1                         # exactly one pair is the same picture, the same way round
    a1 = ""
    for i, cat in enumerate(cats):
        x, y = 12 + (i % 6) * 31.2, 58 + (i // 6) * 35
        a1 += card(x, y, 29.6, 33) + art(cat[0], x + 1.8, y + 3.5, 26, flip=cat[1], blend=True) + (frame(x, y, 29.6, 33) if cat in twins else "")
    changed = [CHANGES.get(i, item) for i, item in enumerate(GARDEN)]
    found = ""
    for i in CHANGES:                              # a circle where each difference is, in the second picture
        _, ix, iy, s, _ = CHANGES[i] or GARDEN[i]
        found += mark(12 + ix + s / 2, 215 + iy + s / 2, min(s / 2 + 1, 12))
    body = f"""
  {step(53, 1, SAGE, "Só dois gatinhos são exatamente iguais. Circule os dois.")}
  {a1}
  {step(137, 2, CORAL, f"Jogo dos {len(CHANGES)} erros: marque as {len(CHANGES)} diferenças no desenho de baixo.")}
  {scene(12, 142, 186, 68, "a", GARDEN, 0.72)}
  {scene(12, 215, 186, 68, "b", [it for it in changed if it], 0.72)}{found}
"""
    return page(12, "Olho vivo", "procure as diferenças", [
        "Trabalha atenção e comparação.", "Compare os desenhos por partes,", "da esquerda para a direita."], body)


# ------------------------------------------------------------------ page 13: coordinates

PIXELS = ["#.......#", "##.....##", "#########", "#########", "##.###.##", "#########", "####.####", ".#######.", "..#####.."]   # a cat's face


def lettered(gx: float, gy: float, cell: float, cols: int, rows: int) -> str:
    """A grid with a letter over each column and a number beside each row."""
    out = f'<rect x="{gx}" y="{gy}" width="{cols * cell}" height="{rows * cell}" fill="#fff" stroke="{WALL}" stroke-width=".9"/>'
    out += "".join(f'<line x1="{gx + i * cell}" y1="{gy}" x2="{gx + i * cell}" y2="{gy + rows * cell}" stroke="{WALL}" stroke-width=".35"/>' for i in range(1, cols))
    out += "".join(f'<line x1="{gx}" y1="{gy + j * cell}" x2="{gx + cols * cell}" y2="{gy + j * cell}" stroke="{WALL}" stroke-width=".35"/>' for j in range(1, rows))
    out += "".join(num(gx + (i + .5) * cell, gy - 3.6, "ABCDEFGHI"[i], 4.6, fill=CORAL, weight=900) for i in range(cols))
    return out + "".join(num(gx - 4, gy + (j + .5) * cell, j + 1, 4.6, fill=BLUE, weight=900) for j in range(rows))


def p13() -> str:
    """Name the square of each thing on a map, draw in three named squares, and paint a picture by its squares."""
    gx, gy, g = 24, 71, 12
    things = {(2, 1): "pic-peixe", (5, 3): "pic-osso", (7, 0): "pic-navio", (0, 3): "pic-ilha", (4, 2): "pic-caixa",
              (1, 0): "pic-nuvem", (6, 4): "pic-arvore"}
    asked = ("pic-caixa", "pic-navio", "pic-ilha", "pic-peixe", "pic-osso")
    place = {name: at for at, name in things.items()}
    to_draw = (((3, 0), "x"), ((1, 3), "o"), ((6, 1), "s"))          # an X in D1, a ball in B4, a star in G2
    assert not {at for at, _ in to_draw} & set(things)
    a1 = lettered(gx, gy, g, 8, 5) + "".join(art(n, gx + c * g + 1, gy + r * g + 1, g - 2, blend=True) for (c, r), n in things.items())
    for i, name in enumerate(asked):
        y = 68 + i * 12.6
        c, r = place[name]
        a1 += (art(name, 132, y, 11, blend=True) + arrow(146, y + 5.5, 151, y + 5.5) + write_box(155, y + .5, 10) + write_box(167, y + .5, 10))
        a1 += (num(160, y + 5.5, "ABCDEFGH"[c], 6, fill=CORAL) + num(172, y + 5.5, r + 1, 6, fill=BLUE)) if i == 0 else (
            wrote(155, y + .5, "ABCDEFGH"[c]) + wrote(167, y + .5, r + 1))
    a1 += txt(181, 75, "exemplo", 3.2, 600)
    for (c, r), kind in to_draw:
        cx, cy = gx + (c + .5) * g, gy + (r + .5) * g
        a1 += _a(f'<path d="M {cx - 3} {cy - 3} L {cx + 3} {cy + 3} M {cx + 3} {cy - 3} L {cx - 3} {cy + 3}" fill="none" stroke="{ANS}" stroke-width="1.2" stroke-linecap="round"/>'
                 if kind == "x" else f'<circle cx="{cx}" cy="{cy}" r="3.4" fill="none" stroke="{ANS}" stroke-width="1.2"/>' if kind == "o"
                 else piece("x", ANS, cx, cy, 3.4, hollow=True).replace(SLATE, ANS))
    px, py, p = 24, 166, 11.4
    a3 = lettered(px, py, p, 9, 9)
    for j, row in enumerate(PIXELS):
        a3 += _a("".join(f'<rect x="{px + i * p + .5:.2f}" y="{py + j * p + .5:.2f}" width="{p - 1:.2f}" height="{p - 1:.2f}" fill="#f3aaa2"/>'
                         for i, ch in enumerate(row) if ch == "#"))
        cols = [("ABCDEFGHI"[i]) for i, ch in enumerate(row) if ch == "#"]
        a3 += (num(138, py + (j + .5) * p, j + 1, 4.6, fill=BLUE, weight=900) + arrow(142, py + (j + .5) * p, 146, py + (j + .5) * p)
               + txt(149, py + (j + .5) * p + 1.5, "todos, de A até I" if len(cols) == 9 else " ".join(cols), 4.2, 800, CORAL))
    a3 += (note(24, 281, "Que bicho apareceu?", 4.2) + f'<line x1="66" y1="281.6" x2="110" y2="281.6" stroke="{SEPIA}" stroke-width=".4"/>'
           + _a(txt(88, 280.4, "um gato", 4.6, 900, ANS, "middle")))
    body = f"""
  {step(53, 1, SAGE, "Mapa: em que quadrinho está cada coisa? Escreva a letra e o número.")}
  {a1}
  {step(140, 2, CORAL, "Desenhe no mapa: um X em D1, uma bola em B4 e uma estrela em G2.")}
  {step(152, 3, OCHRE, "Pinte os quadrinhos da lista, linha por linha, e descubra o desenho.")}
  {a3}
"""
    return page(13, "Coordenadas", "letra e número", [
        "Trabalha localizar em uma grade.", "A letra diz a coluna e o número", "diz a linha: é assim nos mapas."], body)


# ------------------------------------------------------------------ page 15: the last one

MESSAGE = "ENIGMA RESOLVIDO"


def p15() -> str:
    """A path that counts by 3, a message in a code of shapes, and a picture to colour."""
    letters = sorted(set(MESSAGE) - {" "})
    looks = [(k, t) for k in "ctsd" for t in (CORAL, BLUE, OCHRE)]
    assert len(letters) == len(looks) == 12
    random.Random(7).shuffle(looks)
    look = dict(zip(letters, looks))
    key = ""
    for i, ch in enumerate(letters):
        x, y = 22 + (i % 6) * 30, 161 + (i // 6) * 12.5
        key += piece(*look[ch], x, y, 3.8) + sign(x + 8, y, "=", 5.4) + num(x + 14.5, y, ch, 7.4)
    code, x = "", 14.5
    for ch in MESSAGE:
        if ch == " ":
            x += 6
            continue
        code += piece(*look[ch], x + 5.2, 192.5, 3.6) + write_box(x, 198.5, 10.4) + wrote(x, 198.5, ch, 10.4)
        x += 11.6
    body = f"""
  {step(53, 1, SAGE, "Leve o gatinho até o novelo contando de 3 em 3.")}
  {note(22, 59.5, "3, 6, 9, 12 ... até 60. Ande só para o lado, para cima ou para baixo.")}
  {art("cat-walk", 26, 62, 22, flip=True, blend=True)}
  {count_maze(51, 64, 12, 9, 6, 4, 20, 3)}
  {art("yarn-4", 161, 124.5, 16)}
  {step(148, 2, CORAL, "Mensagem secreta: troque cada figura pela sua letra.")}
  {key}{code}
  <rect x="12" y="216" width="186" height="73" rx="6" fill="#fff" stroke="{OCHRE}" stroke-width=".7" stroke-dasharray="1.8 1.3"/>
  {art("colorir-gatos", 18, 219, 67, ext="png")}
  {painted_text(144, 240, "Parabéns!", 13.5, CORAL)}
  <text x="144" y="252" text-anchor="middle" font-family="Playwrite BR" font-size="4.3" fill="{SEPIA}">Você resolveu todos os enigmas!</text>
  {txt(144, 262, "Pinte os gatinhos do seu jeito.", 3.8, 600, anchor="middle")}
  {art("yarn-1", 118, 268, 13)}{art("yarn-4", 137.5, 268, 13)}{art("yarn-2", 157, 268, 13)}
"""
    return page(15, "Desafio final", "você consegue!", [
        "Junta contas, códigos e atenção.", "Comemorem cada parte que", "terminar!"], body)


PAGES = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14, p15]


# ------------------------------------------------------------------ cover

def owner_line(nome: str, artigo: str | None = None) -> str:
    """"Livro da Ana". Portuguese needs an article that fits the name: "da", "do", or "de", which fits every
    name. With no article given, a first name that ends in "a" gets "da" and any other gets "de"."""
    names = nome.split()
    return " ".join(["Livro", artigo or ("da" if names[0].lower().endswith("a") else "de"), *names])


def owner(nome: str | None, artigo: str | None) -> str:
    """The foot of the cover: a line to write a name on, or the name."""
    if nome and nome.strip():
        line = owner_line(nome, artigo)
        size = min(8, 175 / (len(line) * 0.62))        # a long name gets smaller letters, so it stays on the page
        return (f'<text x="105" y="290" text-anchor="middle" font-family="Playwrite BR" font-size="{size:.2f}" '
                f'fill="{SEPIA}">{html.escape(line)}</text>')
    return f"""<text x="44" y="288.8" font-family="Playwrite BR" font-size="5.4" fill="{SEPIA}">Nome:</text>
  <path d="M 66 289.4 C 90 288.9, 120 289.9, 166 289.2" fill="none" stroke="{SEPIA}" stroke-width=".35"
        stroke-linecap="round" opacity=".8" filter="url(#pencil)"/>"""


def cover(nome: str | None = None, artigo: str | None = None) -> str:
    """A ring maze drawn by code, with two paintings of the cats. With a name, the cover says whose book it is."""
    title = painted_text(105, 52, "ENIGMAS", 33, [SLATE, OCHRE, CORAL, SAGE, BLUE, LILAC, CORAL], spacing=1.5)
    bits = [(17, 34, "?", CORAL, 12, -14), (193, 31, "?", BLUE, 12, 12), (27, 80, "7", SAGE, 9, 10), (184, 82, "3", OCHRE, 9, -10),
            (12, 60, "+", LILAC, 9, 8), (198, 58, "=", CORAL, 9, -8)]      # small signs, clear of the title
    confetti = "".join(f'<g transform="rotate({rot} {x} {y})">{painted_text(x, y, ch, size, color, outline=False)}</g>'
                       for x, y, ch, color, size, rot in bits)
    shapes = (piece("t", BLUE, 30, 112, 5) + piece("s", OCHRE, 181, 118, 4.6) + piece("c", CORAL, 20, 176, 4.4)
              + piece("d", SAGE, 190, 172, 4.6) + piece("x", LILAC, 174, 96, 4.2) + piece("x", OCHRE, 40, 92, 3.6))
    solve, helpers.SOLVE = helpers.SOLVE, False                # the cover never shows an answer
    rings, _ = ring_maze(105, 150, 9, 7.6, [8, 16, 16, 32, 32, 32], 8, (22, 70), [8])
    helpers.SOLVE = solve
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297">
  <defs>{FILTERS}
    <marker id="pa-arrow" viewBox="0 0 6 6" refX="4.6" refY="3" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
      <path d="M 0.6 0.6 L 5 3 L 0.6 5.4" fill="none" stroke="{CORAL}" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <rect width="210" height="297" fill="#fff"/>
  <ellipse class="paint" filter="url(#wash)" cx="105" cy="42" rx="98" ry="34" fill="#f5e2b3" opacity=".55"/>
  <ellipse class="paint" filter="url(#wash)" cx="105" cy="236" rx="100" ry="38" fill="#dcead2" opacity=".75"/>
  <ellipse class="paint" filter="url(#wash)" cx="105" cy="150" rx="78" ry="70" fill="#dfe7f0" opacity=".6"/>
  {confetti}{shapes}
  <text x="105" y="22" text-anchor="middle" font-family="Playwrite BR" font-size="7" fill="{SEPIA}">Meu livro de atividades</text>
  {title}
  <text x="105" y="66" text-anchor="middle" font-family="Playwrite BR" font-size="4.9" fill="{SEPIA}">labirintos e lógica com os gatinhos</text>
  {rings}
  {art("cats-1", 6, 196, 84, blend=True)}
  {art("tuxedo-yarn", 112, 190, 92, flip=True, blend=True)}
  {owner(nome, artigo)}
</svg>"""


# ------------------------------------------------------------------ assemble + print

class BrowserProblem(RuntimeError):
    """A browser is here, but it does not start. The text is for the reader of the command, so it is Portuguese."""


class NoBrowser(BrowserProblem):
    """There is no browser: not Playwright's own Chromium, and no installed Chrome or Edge."""


def build_html(nome: str | None = None, artigo: str | None = None, answers: bool = False) -> str:
    """The whole book as one HTML page. Its links to art/ and fonts/ start at this folder (see open_page)."""
    helpers.SOLVE = answers
    try:
        sheets = [p() for p in PAGES]
        if answers:                                # the answers have no cover, and a red word on each page
            tag = (f'<text x="198" y="7.5" text-anchor="end" font-family="Nunito" font-weight="900" font-size="3.4" '
                   f'letter-spacing=".5" fill="{ANS}">RESPOSTAS</text>')
            sheets = [head + tag + "</svg>" + tail for head, _, tail in (s.rpartition("</svg>") for s in sheets)]
        else:
            sheets = [cover(nome, artigo)] + sheets
    finally:
        helpers.SOLVE = False
    fonts = (HERE / "fonts.css").read_text(encoding="utf-8")
    title = "Enigmas: livro de atividades" + (" (respostas)" if answers else "")
    body = "\n".join(f'<section class="page">{s}</section>' for s in sheets)
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{title}</title>
<style>{fonts}{PAGE_CSS}</style></head>
<body>
{body}
</body></html>"""


def launch(chromium):
    """Playwright's own Chromium, or the Chrome or Edge of this computer."""
    from playwright.sync_api import Error

    broken = None
    for channel in (None, "chrome", "msedge"):
        try:
            return chromium.launch(channel=channel)
        except Error as error:
            if not re.search(r"Executable doesn't exist|is not found at", str(error)):
                broken = broken or error
    if broken:
        first = str(broken).splitlines()[0]
        log = re.search(r"\[err\] *(\S.*)", str(broken))       # what the browser itself wrote, when it wrote something
        raise BrowserProblem(f"O navegador está instalado, mas não abriu: {first}{f' ({log[1].strip()})' if log else ''}") from broken
    raise NoBrowser("Nenhum navegador encontrado. Instale o Google Chrome ou rode: python -m playwright install chromium")


@contextlib.contextmanager
def open_page(book: str, scale: float = 1):
    """The book (from build_html) open in a hidden browser, with its pictures and fonts loaded."""
    from playwright.sync_api import sync_playwright

    here = HERE.as_uri()
    book = book.replace('href="art/', f'href="{here}/art/').replace("url(fonts/", f"url({here}/fonts/")
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as p:
        file = pathlib.Path(folder) / "enigmas.html"
        file.write_text(book, encoding="utf-8")
        browser = launch(p.chromium)
        try:
            page_ = browser.new_page(viewport={"width": 794, "height": 1123}, device_scale_factor=scale)
            page_.set_default_timeout(600_000)     # the watercolour filters are slow to draw on a small or busy computer
            page_.goto(file.as_uri())
            page_.evaluate("document.fonts.ready.then(() => null)")
            page_.wait_for_load_state("networkidle")
            page_.wait_for_timeout(500)
            yield page_
        finally:
            browser.close()


def lighter(pdf: bytes) -> bytes:
    """The same PDF at less than half its size, with no date and no program name in it.

    The browser turns each painted shape and each maze wall into two pictures: its colours and its opacity.
    The colours become JPEG. A large pale picture is a wash behind a title or a maze: it has only soft edges, so
    half its pixels are enough. The walls are dark, and they keep every pixel. So do the small shapes.
    The paintings of art/ are JPEG already, and they stay as they are."""
    logging.getLogger("pypdf").setLevel(logging.ERROR)      # it warns about the object count of the browser's file
    writer = pypdf.PdfWriter(clone_from=io.BytesIO(pdf))
    for paint in [o for o in writer._objects if isinstance(o, StreamObject) and o.get("/Subtype") == "/Image" and "/SMask" in o]:
        mask = paint["/SMask"].get_object()
        size = paint["/Width"], paint["/Height"]
        assert size == (mask["/Width"], mask["/Height"]) and paint["/ColorSpace"] == "/DeviceRGB", size
        color = np.frombuffer(paint.get_data(), np.uint8).reshape(size[1], size[0], 3).copy()
        alpha = np.frombuffer(mask.get_data(), np.uint8).reshape(size[1], size[0])
        painted = alpha > 0
        middle = color[painted].mean(axis=0) if painted.any() else np.zeros(3)
        color[~painted] = middle                   # clear pixels are black: JPEG would smear that black into the edge
        color, alpha = Image.fromarray(color), Image.fromarray(alpha)
        if max(size) > LARGE and middle.mean() > PALE_WASH:
            color, alpha = color.reduce(2), alpha.reduce(2)
        jpeg = io.BytesIO()
        color.save(jpeg, "JPEG", quality=88, subsampling=0, optimize=True)
        for picture, data, how in ((paint, jpeg.getvalue(), "/DCTDecode"), (mask, zlib.compress(alpha.tobytes()), "/FlateDecode")):
            picture._data = data
            picture.update({NameObject("/Width"): NumberObject(color.width), NameObject("/Height"): NumberObject(color.height),
                            NameObject("/Filter"): NameObject(how)})
            picture.pop("/DecodeParms", None)
    writer.metadata = {"/Title": writer.metadata["/Title"]}
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def print_pdf(book: str, out: pathlib.Path) -> None:
    with open_page(book) as page_:
        raw = page_.pdf(prefer_css_page_size=True, print_background=True)
    out.write_bytes(lighter(raw))


def folder_for(nome: str | None, saida: pathlib.Path | None) -> pathlib.Path:
    """Where the PDFs go. A book with a name never lands in pdf/ by itself: git tracks that folder, and it is public."""
    return saida or ROOT / ("meu-livro" if nome and nome.strip() else "pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description="Monta os dois PDFs do livro Enigmas: o livro e o gabarito.")
    parser.add_argument("--nome", help='nome para a capa, por exemplo "Ana" (sem ele, a capa tem uma linha para escrever)')
    parser.add_argument("--artigo", choices=("da", "do", "de"), help='a palavra antes do nome: "Livro da Ana", "Livro do Rui"')
    parser.add_argument("--saida", type=pathlib.Path, help="pasta dos PDFs (padrão: pdf, ou meu-livro quando há --nome)")
    args = parser.parse_args()
    folder = folder_for(args.nome, args.saida)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        sys.exit(f"Erro: não consigo usar {folder} como pasta. Escolha outro nome em --saida.")
    for answers, name in FILES.items():
        out = folder / name
        print(f"Montando {name}. Leva alguns minutos.", flush=True)
        try:
            print_pdf(build_html(args.nome, args.artigo, answers), out)
        except BrowserProblem as problem:
            sys.exit(f"Erro: {problem}")
        except PermissionError:
            sys.exit(f"Erro: não consigo gravar {out}. Se o PDF estiver aberto, feche e rode de novo.")
        print(f"Pronto: {out}  {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
