"""Two checks of the mazes, made on the drawn pages and not on the builder's data.

    python src/check_enigmas.py      (it draws the pages itself, in a hidden browser)

1. Does an answer line cross a wall? The answer lines come from the pages of the answer book (the red
   trails). They are followed, pixel by pixel, over the pages of the book itself, which have no answers
   drawn. A wall is dark blue-grey. A crossing is reported with its place in mm.
2. Which doors reach the goal? Paint is poured into the picture at each door. Wall pixels and everything
   outside the maze stop the paint. A door reaches the goal when the paint arrives there.

The place, the size and the doors of each maze are in doors_and_paint(): keep them the same as the calls in
build_enigmas.py. Expected: "no answer line crosses a wall", and one door only on pages 2 (door B),
11 (the dog, the duck) and 14 (exit C).
"""
import io
import math
import re
import sys
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

from build_enigmas import ROCKET, WINDOW, build_html, open_page

MAZE_PAGES = (2, 5, 8, 11, 14)
TRAIL = re.compile(r'<path d="(M [^"]+)" fill="none" stroke="#d6453d" stroke-width="([\d.]+)" '
                   r'stroke-linecap="round" stroke-linejoin="round" opacity="([\d.]+)"/>')
EXPECTED = {(2, "door B"), (2, "cat"), (5, "bee"), (8, "rocket"), (8, "dog"), (11, "dog"), (11, "duck"), (14, "exit C")}


@dataclass
class Result:
    crossings: list = field(default_factory=list)      # (page, line, x mm, y mm): a wall under an answer line
    reached: set = field(default_factory=set)          # (page, door): the doors from which the paint reaches the goal


def draw_pages() -> dict:
    """The maze pages of the book, without answers, as pictures: page number -> pixels."""
    head, *sheets = build_html().split('<section class="page">')           # sheet 0 is the cover
    mazes = head + "".join('<section class="page">' + sheets[n] for n in MAZE_PAGES)
    with open_page(mazes, scale=2) as page:
        shots = [page.locator("section.page").nth(i).screenshot() for i in range(len(MAZE_PAGES))]
    return {n: np.asarray(Image.open(io.BytesIO(shot)).convert("RGB")) for n, shot in zip(MAZE_PAGES, shots)}


def wall(px: np.ndarray, wide: bool = False) -> np.ndarray:
    """Wall pixels. wide = a little more is a wall: a barrier for the paint must have no holes."""
    r, g, b = px[..., 0].astype(int), px[..., 1].astype(int), px[..., 2].astype(int)
    return ((r < 150) & (b - r > 15) & (b > g)) if wide else ((r < 135) & (b - r > 20) & (b > g))


# ------------------------------------------------------------------ 1. answer lines and walls

def follow(img: np.ndarray, pts: list, skip: float) -> tuple:
    """Walk the line; return (how many samples, the places where a wall lies under it)."""
    k = img.shape[1] / 210
    P = np.array(pts, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    u = np.arange(skip, s[-1] - skip, 0.08)
    xs, ys = np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])
    hit = wall(img[np.clip((ys * k).round().astype(int), 0, img.shape[0] - 1),
                   np.clip((xs * k).round().astype(int), 0, img.shape[1] - 1)])
    runs, first = [], None
    for i, h in enumerate(hit):                    # only a run of 4 samples (0.3 mm) counts: a wall is 0.95 mm wide
        if h and first is None:
            first = i
        if not h and first is not None:
            if i - first >= 4:
                runs.append((round(float(xs[first]), 1), round(float(ys[first]), 1)))
            first = None
    return len(u), runs


def lines_and_walls(pages: dict, result: Result, say) -> None:
    answers = build_html(answers=True).split('<section class="page">')[1:]
    for page in MAZE_PAGES:
        trails = TRAIL.findall(answers[page - 1])
        assert trails, f"page {page} has no answer line"
        for n, (d, width, _) in enumerate(trails, 1):
            pts = [tuple(map(float, p.split())) for p in d[2:].split(" L ")]
            samples, runs = follow(pages[page], pts, 5.5 if width == "1.1" else 0.5)   # a leg of the quest ends on a picture
            result.crossings += [(page, n, *place) for place in runs]
            say(f"page {page:2d} line {n}: {len(pts):4d} points, {samples:5d} samples, walls under it: {runs or 'none'}")

    # the control: a straight line across each maze must cross many walls, or the test sees nothing
    for page, (a, b) in ((2, ((40, 110), (190, 110))), (5, ((40, 110), (185, 110))), (8, ((92, 75), (92, 215))),
                         (11, ((30, 118), (180, 118))), (14, ((35, 150), (190, 150)))):
        _, runs = follow(pages[page], [a, b], 0)
        say(f"control, page {page}: a straight line across the maze crosses {len(runs)} walls")
        assert len(runs) >= 5, f"the check sees no walls on page {page}"


# ------------------------------------------------------------------ 2. doors and paint

def pour(free: np.ndarray, k: float, a_mm: tuple, b_mm: tuple) -> tuple:
    im = Image.fromarray((free * 255).astype(np.uint8)).copy()      # a copy: fromarray gives a read-only image
    ax, ay = int(round(a_mm[0] * k)), int(round(a_mm[1] * k))
    assert im.getpixel((ax, ay)) == 255, f"the door point {a_mm} is not free"
    ImageDraw.floodfill(im, (ax, ay), 128)
    bx, by = int(round(b_mm[0] * k)), int(round(b_mm[1] * k))
    assert im.getpixel((bx, by)) in (128, 255), f"the goal point {b_mm} is on a wall"
    return im.getpixel((bx, by)) == 128, (np.asarray(im) == 128).sum() / max(1, free.sum())


def doors_and_paint(pages: dict, result: Result, say) -> None:
    def report(page: int, name: str, ok: bool, part: float) -> None:
        if ok:
            result.reached.add((page, name))
        say(f"page {page:2d}: {name:12s} reaches the goal: {str(ok):5s} (paint covers {part:4.0%} of the maze)")

    def look(page: int) -> tuple:
        img = pages[page]
        return ~wall(img, wide=True), img.shape[1] / 210

    def grid(page, x0, y0, cell, cols, rows, doors, goal, names):
        free, k = look(page)
        inside = np.zeros(free.shape, bool)
        inside[int(round(y0 * k)):int(round((y0 + rows * cell) * k)) + 1, int(round(x0 * k)):int(round((x0 + cols * cell) * k)) + 1] = True
        free &= inside

        def mid(gap):
            side, i = gap
            return {"L": (x0 + .5 * cell, y0 + (i + .5) * cell), "R": (x0 + (cols - .5) * cell, y0 + (i + .5) * cell),
                    "T": (x0 + (i + .5) * cell, y0 + .5 * cell), "B": (x0 + (i + .5) * cell, y0 + (rows - .5) * cell)}[side]

        for d, n in zip(doors, names):
            report(page, n, *pour(free, k, mid(d), mid(goal)))

    def rings(page, cx, cy, R, lane, doors, total, names):
        free, k = look(page)
        yy, xx = np.mgrid[0:free.shape[0], 0:free.shape[1]]
        free &= ((xx / k - cx) ** 2 + (yy / k - cy) ** 2) <= R ** 2
        for s, n in zip(doors, names):
            th = s * 2 * np.pi / total
            a = (cx + (R - lane / 2) * np.cos(th), cy + (R - lane / 2) * np.sin(th))
            report(page, n, *pour(free, k, a, (cx + 4.5, cy - 4.5)))      # a point of the core beside the yarn ball

    def honeycomb(page, x0, y0, R, cols, rows, entry_row, exit_row, name):
        free, k = look(page)
        w = math.sqrt(3) * R
        inside = np.zeros(free.shape, bool)
        inside[int(round(y0 * k)):int(round((y0 + R * (1.5 * rows + .5)) * k)) + 1,
               int(round(x0 * k)) + 1:int(round((x0 + w * (cols + .5)) * k))] = True
        free &= inside

        def mid(c, r):
            return x0 + w * (c + .5 + (.5 if r % 2 else 0)), y0 + R + 1.5 * R * r

        report(page, name, *pour(free, k, mid(0, entry_row), mid(cols - 1, exit_row)))

    def shape(page, x0, y0, cell, cols, rows, poly, holes, name):
        """A maze that fills a polygon: the paint may run only over the cells of the shape."""
        def inside_poly(px, py):
            hit = False
            for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
                if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
                    hit = not hit
            return hit

        cells = {(c, r) for c in range(cols) for r in range(rows) if inside_poly(c + .5, r + .5)} - holes
        free, k = look(page)
        inside = np.zeros(free.shape, bool)
        for c, r in cells:
            inside[int(round((y0 + r * cell) * k)):int(round((y0 + (r + 1) * cell) * k)) + 1,
                   int(round((x0 + c * cell) * k)):int(round((x0 + (c + 1) * cell) * k)) + 1] = True
        free &= inside
        a = max(cells, key=lambda p: (p[1], -abs(p[0] + .5 - cols / 2), p[0]))
        b = min(cells, key=lambda p: (p[1], abs(p[0] + .5 - cols / 2), p[0]))
        report(page, name, *pour(free, k, (x0 + (a[0] + .5) * cell, y0 + (a[1] + .5) * cell), (x0 + (b[0] + .5) * cell, y0 + (b[1] + .5) * cell)))

    grid(2, 36, 60, 7, 23, 15, [("L", 1), ("L", 5), ("L", 9), ("L", 13)], ("B", 21), ["door A", "door B", "door C", "door D"])
    rings(2, 105, 242, 7 + 7 * 5.2, 5.2, [16], 32, ["cat"])
    honeycomb(5, 30, 184, 5.6, 15, 11, 2, 8, "bee")
    shape(8, 36.8, 62, 6.2, 22, 26, ROCKET, WINDOW, "rocket")
    grid(8, 31, 246, 6.4, 23, 6, [("L", 2)], ("R", 4), ["dog"])
    rings(11, 105, 150, 8 + 9 * 8.4, 8.4, [8, 24, 40, 56], 64, ["cat", "rabbit", "dog", "mouse"])
    grid(11, 46, 252, 6.6, 20, 5, [("L", 0), ("L", 2), ("L", 4)], ("R", 2), ["turtle", "duck", "hedgehog"])
    grid(14, 30, 60, 6.4, 26, 28, [("B", 2), ("B", 9), ("B", 16), ("B", 23)], ("L", 1), ["exit A", "exit B", "exit C", "exit D"])


def check(say=print) -> Result:
    result = Result()
    pages = draw_pages()
    lines_and_walls(pages, result, say)
    doors_and_paint(pages, result, say)
    return result


if __name__ == "__main__":
    found = check()
    good_doors = found.reached == EXPECTED
    print("RESULT 1:", f"{len(found.crossings)} crossings: {found.crossings}" if found.crossings else "no answer line crosses a wall")
    print("RESULT 2:", "the right doors reach the goal, and no other door" if good_doors
          else f"WRONG: too many {sorted(found.reached - EXPECTED)}, missing {sorted(EXPECTED - found.reached)}")
    sys.exit(0 if good_doors and not found.crossings else 1)
