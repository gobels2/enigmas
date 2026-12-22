"""The parts from which the pages of "Enigmas" are drawn: colours, small shapes, threads, mazes and puzzles.

Each function returns a piece of SVG as text. All measures are millimetres on an A4 page (210 x 297).
Each maze and each puzzle comes from a fixed seed, so a build always gives the same book. When a function must
search, it prints the seed that passed: put that seed in the call to keep the build fast.

SOLVE is the switch of the answer book. The functions under "the answers" draw only while it is True.
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).parent


# ------------------------------------------------------------------ colours, page style and watercolour filters

SEPIA = "#5e4a3c"
SLATE = "#4f6079"
OCHRE = "#d9a54a"
CORAL = "#dd7b66"
SAGE = "#7fa58f"
LILAC = "#a58bbf"
BLUE = "#6b84a0"
WALL = "#56657e"
CARD = "#e3dacd"
PALE = {"coral": "#f8dcd3", "ochre": "#f5e2b3", "blue": "#dfe7f0", "sage": "#e2ede4", "lilac": "#ece3f3"}
WASHES = ["#f8dcd3", "#f5e2b3", "#dfe7f0", "#e2ede4", "#ece3f3"]
YARN = ["yarn-1", "yarn-4", "yarn-2", "yarn-3"]   # coral, blue, yellow, green

BAND = ("M 18 10 C 60 7, 150 8, 192 10 C 200 11, 201 20, 200 30 C 199 38, 195 40, 186 40 "
        "C 140 42, 70 41, 22 40 C 13 40, 10 36, 10 27 C 10 17, 11 11, 18 10 Z")

PAGE_CSS = """
@page { size: 210mm 297mm; margin: 0; }
html, body { margin: 0; padding: 0; background: #fff; }
.page { width: 210mm; height: 297mm; overflow: hidden; position: relative; break-after: page; }
.page:last-child { break-after: auto; }
.page > svg { display: block; width: 210mm; height: 297mm; }
.paint { mix-blend-mode: multiply; }
"""

FILTERS = """
<filter id="wc" x="-10%" y="-25%" width="120%" height="150%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency="0.08" numOctaves="3" seed="3" result="warp"/>
  <feDisplacementMap in="SourceGraphic" in2="warp" scale="1.3" xChannelSelector="R" yChannelSelector="G" result="shape"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="11" result="mott"/>
  <feColorMatrix in="mott" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1.1 0.32" result="mottA"/>
  <feComposite in="shape" in2="mottA" operator="in" result="body"/>
  <feMorphology in="shape" operator="erode" radius="0.32" result="inner"/>
  <feComposite in="shape" in2="inner" operator="out" result="rim"/>
  <feGaussianBlur in="rim" stdDeviation="0.12" result="rimSoft"/>
  <feColorMatrix in="rimSoft" type="matrix" values="0.72 0 0 0 0  0 0.72 0 0 0  0 0 0.72 0 0  0 0 0 0.75 0" result="rimDark"/>
  <feMerge><feMergeNode in="body"/><feMergeNode in="rimDark"/></feMerge>
</filter>
<filter id="wash" x="-5%" y="-20%" width="110%" height="140%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="4" seed="7" result="warp"/>
  <feDisplacementMap in="SourceGraphic" in2="warp" scale="5" xChannelSelector="R" yChannelSelector="G" result="shape"/>
  <feGaussianBlur in="shape" stdDeviation="0.5" result="soft"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="3" seed="21" result="mott"/>
  <feColorMatrix in="mott" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1.5 0" result="mottA"/>
  <feComposite in="soft" in2="mottA" operator="in" result="body"/>
  <feMorphology in="shape" operator="erode" radius="0.8" result="inner"/>
  <feComposite in="shape" in2="inner" operator="out" result="rim"/>
  <feGaussianBlur in="rim" stdDeviation="0.4" result="rimSoft"/>
  <feColorMatrix in="rimSoft" type="matrix" values="0.85 0 0 0 0  0 0.85 0 0 0  0 0 0.85 0 0  0 0 0 0.55 0" result="rimDark"/>
  <feMerge><feMergeNode in="body"/><feMergeNode in="rimDark"/></feMerge>
</filter>
<filter id="pencil" x="-5%" y="-20%" width="110%" height="140%">
  <feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="5" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="0.32" xChannelSelector="R" yChannelSelector="G"/>
</filter>
"""


# ------------------------------------------------------------------ the answers

SOLVE = False       # True draws the answers over the pages. build_enigmas.build_html sets it.
ANS = "#d6453d"


def _a(svg: str) -> str:
    return svg if SOLVE else ""


def mark(cx: float, cy: float, r: float) -> str:
    """A circle round the right answer."""
    return _a(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="none" stroke="{ANS}" stroke-width="1.2"/>')


def frame(x: float, y: float, w: float, h: float) -> str:
    """A frame round the right card."""
    return _a(f'<rect x="{x - 1:.2f}" y="{y - 1:.2f}" width="{w + 2:.2f}" height="{h + 2:.2f}" rx="5" fill="none" '
              f'stroke="{ANS}" stroke-width="1.2"/>')


def wrote(x: float, y: float, text, s: float = 10) -> str:
    """The answer, written in the write_box at (x, y)."""
    return _a(num(x + s / 2, y + s / 2, text, s * 0.6, fill=ANS, weight=900))


def trail(points: list, width: float = 1.2, opacity: float = .85) -> str:
    """The right way, as a line through the points."""
    d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in points)
    return _a(f'<path d="{d}" fill="none" stroke="{ANS}" stroke-width="{width}" stroke-linecap="round" '
              f'stroke-linejoin="round" opacity="{opacity}"/>')


# ------------------------------------------------------------------ small parts

def painted_text(x: float, y: float, text: str, size: float, colors: list | str, weight: int = 700,
                 spacing: float = 0, outline: bool = True) -> str:
    """Letters filled with a watercolour wash, plus a loose pencil outline."""
    if isinstance(colors, str):
        colors = [colors] * len(text)
    spans = "".join(f'<tspan fill="{c}">{ch}</tspan>' for ch, c in zip(text, colors))
    common = (f'x="{x}" y="{y}" text-anchor="middle" font-family="Fredoka" font-weight="{weight}" '
              f'font-size="{size}" letter-spacing="{spacing}"')
    out = f'<text class="paint" filter="url(#wc)" {common}>{spans}</text>'
    if outline:
        out += (f'<text {common} transform="translate(0.25 -0.2)" fill="none" stroke="{SEPIA}" stroke-width=".28" '
                f'stroke-linejoin="round" opacity=".55" filter="url(#pencil)">{text}</text>')
    return out


def badge(x: float, y: float, n: int, fill: str) -> str:
    wash = f'<circle class="paint" filter="url(#wc)" cx="{x}" cy="{y}" r="3.7" fill="{fill}"/>'
    return (wash * 2 +  # two layers of wash, so the white number reads
            f'<text x="{x}" y="{y + 1.65}" text-anchor="middle" font-family="Nunito" font-weight="900" '
            f'font-size="4.7" fill="#fff">{n}</text>')


def letter_text(cx: float, cy: float, ch: str, size: float, fill: str = SLATE) -> str:
    return (f'<text x="{cx:.2f}" y="{cy + size * 0.36:.2f}" text-anchor="middle" font-family="Nunito" font-weight="800" '
            f'font-size="{size:.2f}" fill="{fill}">{ch}</text>')


def bubble(cx: float, cy: float, r: float, ch: str, size: float | None = None) -> str:
    """A letter in a dashed circle."""
    return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="#fff" stroke="{OCHRE}" stroke-width=".55" '
            f'stroke-dasharray="1.2 1"/>' + letter_text(cx, cy, ch, size or r * 1.3))


def paint_dot(cx: float, cy: float, r: float, color: str) -> str:
    c = f'<circle class="paint" filter="url(#wc)" cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="{color}"/>'
    return c * 2


def art(name: str, x: float, y: float, s: float, flip: bool = False, blend: bool = False, ext: str = "jpg") -> str:
    """A square picture from the art folder. flip mirrors it, so an animal looks the other way."""
    t = f' transform="translate({2 * x + s:.2f} 0) scale(-1 1)"' if flip else ""
    style = ' style="mix-blend-mode:multiply"' if blend else ""
    return (f'<image href="art/{name}.{ext}" x="{x:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" '
            f'preserveAspectRatio="xMidYMid meet"{t}{style}/>')


def step(y: float, n: int, color: str, text: str) -> str:
    return (badge(15.6, y - 1.7, n, color) +
            f'<text x="22" y="{y}" font-family="Nunito" font-weight="800" font-size="5" fill="{SLATE}">{text}</text>')


def note(x: float, y: float, text: str, size: float = 4.3) -> str:
    """A second, lighter line under an instruction."""
    return f'<text x="{x}" y="{y}" font-family="Nunito" font-weight="700" font-size="{size}" fill="{SEPIA}">{text}</text>'


def card(x: float, y: float, w: float, h: float, model: bool = False) -> str:
    """A white card. The model card (the thing to compare with) has a dashed ochre edge."""
    edge = f'stroke="{OCHRE}" stroke-width=".7" stroke-dasharray="1.8 1.3"' if model else f'stroke="{CARD}" stroke-width=".5"'
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="4" fill="#fff" {edge}/>'


def bdot(x: float, y: float) -> str:
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.5" fill="{SEPIA}"/>'


def start(x: float, y: float) -> str:
    """The green dot where a line begins."""
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.3" fill="#fff"/>'
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.8" fill="{SAGE}"/>')


def arrow(x1: float, y1: float, x2: float, y2: float) -> str:
    return (f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{CORAL}" stroke-width=".8" stroke-linecap="round" '
            f'marker-end="url(#pa-arrow)"/>')


def empty_spot(cx: float, cy: float, r: float) -> str:
    """A dashed circle to draw in, or to paint."""
    return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="#fff" stroke="#9aa3b8" stroke-width=".6" '
            f'stroke-dasharray="1.6 1.4"/>')


def write_box(x: float, y: float, s: float = 10) -> str:
    """A box to write a number in."""
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{s}" height="{s}" rx="1.8" fill="#fff" stroke="{OCHRE}" '
            f'stroke-width=".7"/>')


def num(cx: float, cy: float, text, size: float, fill: str = SLATE, weight: int = 800) -> str:
    return (f'<text x="{cx:.2f}" y="{cy + size * 0.36:.2f}" text-anchor="middle" font-family="Nunito" '
            f'font-weight="{weight}" font-size="{size}" fill="{fill}">{text}</text>')


def sign(cx: float, cy: float, text: str, size: float = 7) -> str:
    return num(cx, cy, text, size, fill=SEPIA, weight=900)


def number_dot(cx: float, cy: float, n, r: float = 3.6) -> str:
    return paint_dot(cx, cy, r, SLATE) + num(cx, cy, n, r * 1.25, fill="#fff")


def arrow_mark(cx: float, cy: float, way_: str, color: str) -> str:
    """One arrow with no card round it: R, L, U or D."""
    turn = {"R": 0, "D": 90, "L": 180, "U": 270}[way_]
    return (f'<path transform="rotate({turn} {cx} {cy})" d="M {cx - 3} {cy} L {cx + 3} {cy} M {cx + .6} {cy - 2.4} '
            f'L {cx + 3} {cy} L {cx + .6} {cy + 2.4}" fill="none" stroke="{color}" stroke-width="1.1" stroke-linecap="round" '
            f'stroke-linejoin="round"/>')


def shape(kind: str, cx: float, cy: float, r: float) -> str:
    """A painted circle (c), triangle (t) or square (s)."""
    if kind == "c":
        el = f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="{CORAL}"/>'
    elif kind == "t":
        el = (f'<path d="M {cx:.2f} {cy - r * 1.05:.2f} L {cx + r * 1.1:.2f} {cy + r * .85:.2f} L {cx - r * 1.1:.2f} {cy + r * .85:.2f} Z" '
              f'fill="{BLUE}" stroke="{BLUE}" stroke-width="1.2" stroke-linejoin="round"/>')
    else:
        el = f'<rect x="{cx - r * .9:.2f}" y="{cy - r * .9:.2f}" width="{r * 1.8:.2f}" height="{r * 1.8:.2f}" rx="1.2" fill="{OCHRE}"/>'
    return f'<g class="paint" filter="url(#wc)">{el}</g>' * 2


def shape4(kind: str, cx: float, cy: float, r: float) -> str:
    """shape() plus a green diamond (d)."""
    if kind != "d":
        return shape(kind, cx, cy, r)
    el = (f'<path d="M {cx:.2f} {cy - r * 1.15:.2f} L {cx + r:.2f} {cy:.2f} L {cx:.2f} {cy + r * 1.15:.2f} L {cx - r:.2f} {cy:.2f} Z" '
          f'fill="{SAGE}" stroke="{SAGE}" stroke-width="1" stroke-linejoin="round"/>')
    return f'<g class="paint" filter="url(#wc)">{el}</g>' * 2


def piece(kind: str, color: str, cx: float, cy: float, r: float, hollow: bool = False) -> str:
    """A circle (c), triangle (t), square (s), diamond (d) or star (x), painted in `color` or hollow."""
    look = f'fill="none" stroke="{SLATE}" stroke-width=".7" stroke-linejoin="round"' if hollow else f'fill="{color}" stroke="{color}" stroke-width=".8" stroke-linejoin="round"'
    if kind == "c":
        el = f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" {look}/>'
    elif kind == "t":
        el = f'<path d="M {cx:.2f} {cy - r * 1.05:.2f} L {cx + r * 1.1:.2f} {cy + r * .85:.2f} L {cx - r * 1.1:.2f} {cy + r * .85:.2f} Z" {look}/>'
    elif kind == "s":
        el = f'<rect x="{cx - r * .9:.2f}" y="{cy - r * .9:.2f}" width="{r * 1.8:.2f}" height="{r * 1.8:.2f}" rx="{r * .15:.2f}" {look}/>'
    elif kind == "d":
        el = f'<path d="M {cx:.2f} {cy - r * 1.15:.2f} L {cx + r:.2f} {cy:.2f} L {cx:.2f} {cy + r * 1.15:.2f} L {cx - r:.2f} {cy:.2f} Z" {look}/>'
    else:
        pts = " ".join(f"{cx + (r * 1.15 if k % 2 == 0 else r * 0.5) * math.cos(math.radians(-90 + k * 36)):.2f},"
                       f"{cy + (r * 1.15 if k % 2 == 0 else r * 0.5) * math.sin(math.radians(-90 + k * 36)):.2f}" for k in range(10))
        el = f'<polygon points="{pts}" {look}/>'
    return el if hollow else f'<g class="paint" filter="url(#wc)">{el}</g>' * 2


def trio(kind: str, color: str, k: int, cx: float, cy: float, r: float = 2.4) -> str:
    """k equal pieces side by side."""
    return "".join(piece(kind, color, cx + (i - (k - 1) / 2) * r * 2.35, cy, r) for i in range(k))


# ------------------------------------------------------------------ page frame

def header(n: int, title: str, subtitle: str, tip: list, color: str, wash: str) -> str:
    lines = "".join(f'<text x="137" y="{22.6 + i * 4.7:.1f}" font-family="Nunito" font-weight="600" font-size="3.05" '
                    f'fill="{SEPIA}">{t}</text>' for i, t in enumerate(tip))
    return f"""
  <path class="paint" filter="url(#wash)" fill="{wash}" opacity=".85" d="{BAND}"/>
  {paint_dot(26, 24.5, 10.5, color)}
  <text x="26" y="30" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="15" fill="#fff">{n}</text>
  <text x="42" y="24" font-family="Fredoka" font-weight="700" font-size="8.4" fill="{SLATE}">{title}</text>
  <text x="42.4" y="33.2" font-family="Playwrite BR" font-size="4.1" fill="{SEPIA}">{subtitle}</text>
  <text x="137" y="17.2" font-family="Nunito" font-weight="900" font-size="2.6" letter-spacing=".45" fill="{SLATE}">PARA O ADULTO</text>
  {lines}
"""


def page(n: int, title: str, subtitle: str, tip: list, body: str) -> str:
    color = [CORAL, OCHRE, BLUE, SAGE, LILAC][(n - 1) % 5]
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297">
  <defs>{FILTERS}
    <marker id="pa-arrow" viewBox="0 0 6 6" refX="4.6" refY="3" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
      <path d="M 0.6 0.6 L 5 3 L 0.6 5.4" fill="none" stroke="{CORAL}" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <rect width="210" height="297" fill="#fff"/>
  {header(n, title, subtitle, tip, color, WASHES[(n - 1) % len(WASHES)])}
  {body}
</svg>"""


# ------------------------------------------------------------------ threads

def cr_path(pts: list) -> str:
    """A smooth line through pts (Catmull-Rom, written as cubic Beziers)."""
    n = len(pts)
    d = f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {c1[0]:.2f} {c1[1]:.2f}, {c2[0]:.2f} {c2[1]:.2f}, {p2[0]:.2f} {p2[1]:.2f}"
    return d


def cr_samples(pts: list, spacing: float = 1.0) -> np.ndarray:
    """Points along that same line, one every `spacing` mm."""
    n = len(pts)
    P = np.array(pts, dtype=float)
    t = np.linspace(0, 1, 40, endpoint=False)[:, None]
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        c1, c2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
        out.append((1 - t) ** 3 * p1 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p2)
    dense = np.vstack(out + [P[-1:]])
    seg = np.linalg.norm(np.diff(dense, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, s[-1], spacing)
    return np.column_stack([np.interp(u, s, dense[:, 0]), np.interp(u, s, dense[:, 1])])


def _crossings(a: np.ndarray, b: np.ndarray) -> list:
    p, r = a[:-1], a[1:] - a[:-1]
    q, s = b[:-1], b[1:] - b[:-1]
    rxs = r[:, None, 0] * s[None, :, 1] - r[:, None, 1] * s[None, :, 0]
    rxs = np.where(np.abs(rxs) < 1e-12, np.nan, rxs)
    qp = q[None, :, :] - p[:, None, :]
    t = (qp[..., 0] * s[None, :, 1] - qp[..., 1] * s[None, :, 0]) / rxs
    u = (qp[..., 0] * r[:, None, 1] - qp[..., 1] * r[:, None, 0]) / rxs
    hit = np.argwhere((t >= 0) & (t < 1) & (u >= 0) & (u < 1))
    return [p[i] + t[i, j] * r[i] for i, j in hit]


def _tangent(a: np.ndarray) -> np.ndarray:
    d = np.gradient(a, axis=0)
    return d / np.linalg.norm(d, axis=1, keepdims=True)


def _line_ok(a: np.ndarray, lo: float, hi: float) -> bool:
    """One thread alone: inside its band, wide bends, never back onto itself."""
    if a[:, 1].min() < lo - 2 or a[:, 1].max() > hi + 2:
        return False
    d = np.diff(a, axis=0)
    turn = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))
    if turn.max() > 0.19:
        return False
    idx = np.arange(len(a))
    D = np.linalg.norm(a[:, None, :] - a[None, :, :], axis=2)
    return not (D[np.abs(idx[:, None] - idx[None, :]) > 26] < 7).any()


def _fits(a: np.ndarray, others: list, points: list, apart: float):
    """The crossings a new thread adds, or None when it runs beside another thread or crowds a crossing."""
    new, ta = [], _tangent(a)
    for b in others:
        close = np.argwhere(np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2) < 4.2)
        if len(close):
            ia, ib = close[:, 0], close[:, 1]
            if (ia < 15).any() or (ia > len(a) - 16).any() or (ib < 15).any() or (ib > len(b) - 16).any():
                return None
            if (np.abs(np.sum(ta[ia] * _tangent(b)[ib], axis=1)) > 0.76).any():
                return None
        new += _crossings(a, b)
    for i, p in enumerate(new):
        if any(np.linalg.norm(p - q) < apart for q in points + new[i + 1:]):
            return None
    return new


def weave(starts: list, ends: list, lo: float, hi: float, seed0: int, k: int = 3, amp: float = 18,
          cross: tuple = (6, 12), apart: float = 7) -> list:
    """One smooth thread per (start, end) pair; returns the path of each. The threads are laid one after
    the other, and a thread is drawn again until it crosses the others cleanly. lo..hi is the band of
    y in which the threads may sway."""
    n = len(starts)
    for seed in range(seed0, seed0 + 600):
        rng = random.Random(seed)
        lines, samples, points = [], [], []
        for (su, sv), (eu, ev) in zip(starts, ends):
            for _ in range(250):
                pts = [(su, sv)]
                for j in range(k):
                    f = (j + 1) / (k + 1)
                    v = sv + (ev - sv) * f + rng.uniform(-amp, amp)
                    pts.append((su + (eu - su) * f + rng.uniform(-4, 4), min(max(v, lo), hi)))
                pts.append((eu, ev))
                a = cr_samples(pts)
                if not _line_ok(a, lo, hi):
                    continue
                new = _fits(a, samples, points, apart)
                if new is None:
                    continue
                lines.append(pts)
                samples.append(a)
                points += new
                break
            else:
                break
        if len(lines) < n or not cross[0] <= len(points) <= cross[1]:
            continue
        if any(not any(_crossings(samples[i], samples[j]) for j in range(n) if j != i) for i in range(n)):
            continue
        if seed != seed0:
            print(f"weave: seed {seed} passes (asked from {seed0}), {len(points)} crossings")
        return [cr_path(p) for p in lines]
    raise RuntimeError("no weave found; loosen the limits")


# ------------------------------------------------------------------ mazes: carve, walk and draw

def carve(cols: int, rows: int, seed: int, newest: float) -> set:
    """A maze with one way between any two cells. newest near 1 = long corridors, near 0 = many short dead ends."""
    rng = random.Random(seed)
    seen, active, links = {(0, 0)}, [(0, 0)], set()
    while active:
        i = len(active) - 1 if rng.random() < newest else rng.randrange(len(active))
        c, r = active[i]
        nb = [(c + dc, r + dr) for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= c + dc < cols and 0 <= r + dr < rows and (c + dc, r + dr) not in seen]
        if not nb:
            active.pop(i)
            continue
        n = rng.choice(nb)
        links.add(frozenset(((c, r), n)))
        seen.add(n)
        active.append(n)
    return links


def carve_graph(nbrs: dict, first, rng: random.Random, newest: float) -> set:
    """carve() for any graph: the links of a maze with one way between any two cells."""
    seen, active, links = {first}, [first], set()
    while active:
        i = len(active) - 1 if rng.random() < newest else rng.randrange(len(active))
        cur = active[i]
        free = sorted(n for n in nbrs[cur] if n not in seen)
        if not free:
            active.pop(i)
            continue
        n = rng.choice(free)
        links.add(frozenset((cur, n)))
        seen.add(n)
        active.append(n)
    return links


def way(links: set, a: tuple, b: tuple) -> list:
    nbrs = {}
    for link in links:
        p, q = tuple(link)
        nbrs.setdefault(p, []).append(q)
        nbrs.setdefault(q, []).append(p)
    prev, queue = {a: None}, [a]
    for cur in queue:
        if cur == b:
            break
        for n in nbrs.get(cur, []):
            if n not in prev:
                prev[n] = cur
                queue.append(n)
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path[::-1]


def reach(links: set, a) -> set:
    """Every cell that can be walked to from a."""
    nbrs = {}
    for link in links:
        p, q = tuple(link)
        nbrs.setdefault(p, []).append(q)
        nbrs.setdefault(q, []).append(p)
    seen, queue = {a}, [a]
    for cur in queue:
        for n in nbrs.get(cur, []):
            if n not in seen:
                seen.add(n)
                queue.append(n)
    return seen


def close_doors(links: set, doors: list, good: int, target, min_run: int):
    """A maze has one way between any two cells, so every door reaches the target. This shuts all doors
    but doors[good]: a wall goes where a wrong door's way meets the right way. Returns the new links,
    or None when a wrong way would end after fewer than min_run cells (too easy to see)."""
    on = set(way(links, doors[good], target))
    cut = set()
    for i, door in enumerate(doors):
        if i == good:
            continue
        p = way(links, door, target)
        k = next(j for j, c in enumerate(p) if c in on)
        if k < min_run:
            return None
        cut.add(frozenset((p[k - 1], p[k])))
    links = links - cut
    assert target in reach(links, doors[good]) and all(target not in reach(links, d) for i, d in enumerate(doors) if i != good)
    return links


def _gap_cell(gap: tuple, cols: int, rows: int) -> tuple:
    side, i = gap
    return {"L": (0, i), "R": (cols - 1, i), "T": (i, 0), "B": (i, rows - 1)}[side]


def _gap_mid(gap: tuple, x0: float, y0: float, cell: float, cols: int, rows: int) -> tuple:
    """The middle of an opening in the outer wall, and the direction that points out of the maze."""
    side, i = gap
    if side == "L":
        return (x0, y0 + (i + .5) * cell), (-1, 0)
    if side == "R":
        return (x0 + cols * cell, y0 + (i + .5) * cell), (1, 0)
    if side == "T":
        return (x0 + (i + .5) * cell, y0), (0, -1)
    return (x0 + (i + .5) * cell, y0 + rows * cell), (0, 1)


def walls(x0: float, y0: float, cell: float, cols: int, rows: int, links: set, gaps: set) -> str:
    """The wall strokes of a grid maze. gaps = openings in the outer wall: ("L", row), ("R", row),
    ("T", col) or ("B", col)."""
    segs = []
    for i in range(cols + 1):
        run = None
        for r in range(rows + 1):
            wall = r < rows and ((i == 0 and ("L", r) not in gaps) or (i == cols and ("R", r) not in gaps) or
                                 (0 < i < cols and frozenset(((i - 1, r), (i, r))) not in links))
            if wall and run is None:
                run = r
            if not wall and run is not None:
                segs.append((x0 + i * cell, y0 + run * cell, x0 + i * cell, y0 + r * cell))
                run = None
    for j in range(rows + 1):
        run = None
        for c in range(cols + 1):
            wall = c < cols and ((j == 0 and ("T", c) not in gaps) or (j == rows and ("B", c) not in gaps) or
                                 (0 < j < rows and frozenset(((c, j - 1), (c, j))) not in links))
            if wall and run is None:
                run = c
            if not wall and run is not None:
                segs.append((x0 + run * cell, y0 + j * cell, x0 + c * cell, y0 + j * cell))
                run = None
    return " ".join(f"M {a:.2f} {b:.2f} L {c:.2f} {d:.2f}" for a, b, c, d in segs)


def door_maze(x0: float, y0: float, cell: float, cols: int, rows: int, seed0: int, doors: list, good: int,
              target: tuple, length: tuple, min_run: int, start_at: str = "doors", newest: float = 0.62,
              pic: str = "pic-flor", on_path: int = 0, decoys: int = 0) -> str:
    """A grid maze with one or more doors on one end and one opening (target) on the other. Only
    doors[good] is joined to the target. start_at says where the walk begins: at the "doors" or at the
    "target". on_path pictures lie on the right way and decoys lie in dead ends, to count afterwards."""
    cells, goal = [_gap_cell(d, cols, rows) for d in doors], _gap_cell(target, cols, rows)
    for seed in range(seed0, seed0 + 40000):
        tree = carve(cols, rows, seed, newest)
        answer = way(tree, cells[good], goal)
        if not length[0] <= len(answer) <= length[1]:
            continue
        links = close_doors(tree, cells, good, goal, min_run)
        if links is not None:
            break
    else:
        raise RuntimeError("no maze with those doors")
    if seed != seed0:
        print(f"door_maze: seed {seed} passes (asked from {seed0}), the way is {len(answer)} cells")
    out = (f'<rect class="paint" filter="url(#wash)" x="{x0 - 1.5:.2f}" y="{y0 - 1.5:.2f}" width="{cols * cell + 3:.2f}" '
           f'height="{rows * cell + 3:.2f}" rx="4" fill="#fbf0d2" opacity=".9"/>')
    if on_path or decoys:
        degree = {}
        for link in tree:
            for p in link:
                degree[p] = degree.get(p, 0) + 1
        on = set(answer)
        dead = sorted(p for p, n in degree.items() if n == 1 and p not in on and p not in cells)
        spots = [answer[round(len(answer) * (i + 1) / (on_path + 1))] for i in range(on_path)]
        for _ in range(decoys):
            far = max(dead, key=lambda p: min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in spots))
            spots.append(far)
            dead.remove(far)
        s = cell * 0.8
        out += "".join(art(pic, x0 + (c + .5) * cell - s / 2, y0 + (r + .5) * cell - s / 2, s, blend=True) for c, r in spots)
    out += (f'<path d="{walls(x0, y0, cell, cols, rows, links, set(doors) | {target})}" fill="none" stroke="{WALL}" '
            f'stroke-width=".95" stroke-linecap="round" stroke-linejoin="round" filter="url(#pencil)"/>')
    ins, outs = (doors, [target]) if start_at == "doors" else ([target], doors)
    for gap in ins:
        (mx, my), (ux, uy) = _gap_mid(gap, x0, y0, cell, cols, rows)
        out += arrow(mx + ux * 6, my + uy * 6, mx + ux * 1.2, my + uy * 1.2) + start(mx - ux * cell / 2, my - uy * cell / 2)
    if start_at == "target":
        for gap in outs:
            (mx, my), (ux, uy) = _gap_mid(gap, x0, y0, cell, cols, rows)
            out += arrow(mx + ux * 1.2, my + uy * 1.2, mx + ux * 5.5, my + uy * 5.5)
    (sx, sy), (ux, uy) = _gap_mid(doors[good], x0, y0, cell, cols, rows)
    (tx, ty), (vx, vy) = _gap_mid(target, x0, y0, cell, cols, rows)
    return out + trail([(sx + ux * 3, sy + uy * 3)] + [(x0 + (c + .5) * cell, y0 + (r + .5) * cell) for c, r in answer]
                       + [(tx + vx * 3, ty + vy * 3)])


def quest_maze(x0: float, y0: float, cell: float, cols: int, rows: int, seed0: int, entry: tuple, stops: list,
               min_leg: int, newest: float = 0.6) -> str:
    """A maze with things to fetch in a set order. Each thing lies at the end of a dead end, far from
    the others, and each leg of the trip is at least min_leg cells long."""
    a = _gap_cell(entry, cols, rows)
    for seed in range(seed0, seed0 + 20000):
        links = carve(cols, rows, seed, newest)
        degree = {}
        for link in links:
            for p in link:
                degree[p] = degree.get(p, 0) + 1
        tips = sorted(p for p, n in degree.items() if n == 1 and p != a)
        chosen = [a]
        for _ in stops:
            far = max((p for p in tips if p not in chosen),
                      key=lambda p: min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in chosen))
            chosen.append(far)
        legs = [way(links, chosen[i], chosen[i + 1]) for i in range(len(stops))]
        if min(len(leg) for leg in legs) >= min_leg:
            break
    else:
        raise RuntimeError("no quest maze")
    if seed != seed0:
        print(f"quest_maze: seed {seed} passes (asked from {seed0})")
    out = (f'<rect class="paint" filter="url(#wash)" x="{x0 - 1.5:.2f}" y="{y0 - 1.5:.2f}" width="{cols * cell + 3:.2f}" '
           f'height="{rows * cell + 3:.2f}" rx="4" fill="#fbf0d2" opacity=".9"/>')
    s = cell * 1.1
    out += "".join(art(name, x0 + (c + .5) * cell - s / 2, y0 + (r + .5) * cell - s / 2, s, blend=True)
                   for name, (c, r) in zip(stops, chosen[1:]))
    out += (f'<path d="{walls(x0, y0, cell, cols, rows, links, {entry})}" fill="none" stroke="{WALL}" stroke-width="1" '
            f'stroke-linecap="round" stroke-linejoin="round" filter="url(#pencil)"/>')
    for leg in legs:    # the legs share cells where the cat has to turn back
        out += trail([(x0 + (c + .5) * cell, y0 + (r + .5) * cell) for c, r in leg], 1.1, .55)
    (mx, my), (ux, uy) = _gap_mid(entry, x0, y0, cell, cols, rows)
    return out + arrow(mx + ux * 6, my + uy * 6, mx + ux * 1.2, my + uy * 1.2) + start(mx - ux * cell / 2, my - uy * cell / 2)


def ring_maze(cx: float, cy: float, core: float, lane: float, sectors: list, seed0: int, length: tuple,
              doors: list, good: int = 0, min_run: int = 0, newest: float = 0.6) -> tuple:
    """A maze of rings, each `lane` mm wide, with the goal in the middle. sectors = how many cells each
    ring has, from the inner ring out. doors = which cells of the outer ring are open (cell s lies at
    the angle s * 360 / cells, clockwise from the east). With several doors only doors[good] reaches
    the middle. Returns (svg, a point 15 mm outside each door)."""
    rings = len(sectors)

    def kids(k: int, s: int) -> list:
        if k + 1 >= rings:
            return []
        return [(k + 1, s)] if sectors[k + 1] == sectors[k] else [(k + 1, 2 * s), (k + 1, 2 * s + 1)]

    nbrs = {(k, s): set() for k in range(rings) for s in range(sectors[k])}
    for k, s in list(nbrs):
        for other in [(k, (s + 1) % sectors[k])] + kids(k, s):
            nbrs[(k, s)].add(other)
            nbrs[other].add((k, s))
    entries = [(rings - 1, s) for s in doors]
    for seed in range(seed0, seed0 + 20000):
        rng = random.Random(seed)
        tree = carve_graph(nbrs, entries[good], rng, newest)
        goal = (0, rng.randrange(sectors[0]))
        if not length[0] <= len(way(tree, entries[good], goal)) <= length[1]:
            continue
        links = close_doors(tree, entries, good, goal, min_run) if len(entries) > 1 else tree
        if links is not None:
            break
    else:
        raise RuntimeError("no ring maze")
    if seed != seed0:
        print(f"ring_maze: seed {seed} passes (asked from {seed0})")
    turn = -math.pi / sectors[-1]

    def pt(r: float, th: float) -> tuple:
        return cx + r * math.cos(th + turn), cy + r * math.sin(th + turn)

    def arc(r: float, a0: float, a1: float) -> str:
        (x1, y1), (x2, y2) = pt(r, a0), pt(r, a1)
        return f"M {x1:.2f} {y1:.2f} A {r:.2f} {r:.2f} 0 0 1 {x2:.2f} {y2:.2f}"

    d = []
    for k in range(rings):
        n, r_in, r_out = sectors[k], core + k * lane, core + (k + 1) * lane
        da = 2 * math.pi / n
        for s in range(n):
            if k == 0 and (0, s) != goal:
                d.append(arc(core, s * da, (s + 1) * da))
            if frozenset(((k, s), (k, (s + 1) % n))) not in links:
                (x1, y1), (x2, y2) = pt(r_in, (s + 1) * da), pt(r_out, (s + 1) * da)
                d.append(f"M {x1:.2f} {y1:.2f} L {x2:.2f} {y2:.2f}")
            if k == rings - 1:
                if (k, s) not in entries:
                    d.append(arc(r_out, s * da, (s + 1) * da))
            else:
                dk = 2 * math.pi / sectors[k + 1]
                for kid in kids(k, s):
                    if frozenset(((k, s), kid)) not in links:
                        d.append(arc(r_out, kid[1] * dk, (kid[1] + 1) * dk))
    R = core + rings * lane
    out = f'<circle class="paint" filter="url(#wash)" cx="{cx}" cy="{cy}" r="{R + 1.5}" fill="#e9f0e6" opacity=".9"/>'
    out += (f'<path d="{" ".join(d)}" fill="none" stroke="{WALL}" stroke-width=".95" stroke-linecap="round" '
            f'filter="url(#pencil)"/>')
    out += art("yarn-1", cx - core * 0.82, cy - core * 0.82, core * 1.64, blend=True)
    marks = []
    for s in doors:
        th = s * 2 * math.pi / sectors[-1]
        ux, uy = math.cos(th), math.sin(th)
        out += (arrow(cx + ux * (R + 6.5), cy + uy * (R + 6.5), cx + ux * (R + 1.2), cy + uy * (R + 1.2))
                + start(cx + ux * (R - lane / 2), cy + uy * (R - lane / 2)))
        marks.append((cx + ux * (R + 15), cy + uy * (R + 15)))
    if SOLVE:
        def mid(cell: tuple) -> tuple:
            return core + (cell[0] + .5) * lane, (cell[1] + .5) * 2 * math.pi / sectors[cell[0]]

        def sweep(r: float, a0: float, a1: float) -> list:     # along a ring, the short way round
            turn_by = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            n = max(1, int(abs(turn_by) / 0.05))
            return [pt(r, a0 + turn_by * i / n) for i in range(1, n + 1)]

        route = way(links, entries[good], goal)
        r0, a0 = mid(route[0])
        pts = [pt(R + 3, a0), pt(r0, a0)]
        for cell in route[1:]:
            r1, a1 = mid(cell)
            if r1 > r0 + 1e-6:        # outward: turn inside this wider cell, then step out
                pts += sweep(r0, a0, a1) + [pt(r1, a1)]
            elif r1 < r0 - 1e-6:      # inward: step in, then turn inside the wider cell
                pts += [pt(r1, a0)] + sweep(r1, a0, a1)
            else:
                pts += sweep(r0, a0, a1)
            r0, a0 = r1, a1
        out += trail(pts + [pt(core * 0.6, a0)])
    return out, marks


def hex_maze(x0: float, y0: float, R: float, cols: int, rows: int, seed0: int, entry_row: int, exit_row: int,
             length: tuple, newest: float = 0.6) -> tuple:
    """A honeycomb maze: six-sided cells, odd rows half a cell to the right. The way in is on the west
    side of the first cell of entry_row, the way out on the east side of the last cell of exit_row.
    Returns (svg, the y of the way in, the y of the way out, the right edge)."""
    w = math.sqrt(3) * R

    def centre(c: int, r: int) -> tuple:
        return x0 + w * (c + 0.5 + (0.5 if r % 2 else 0)), y0 + R + 1.5 * R * r

    def across(c: int, r: int, side: int) -> tuple:   # the cell behind a wall. 0 E, 1 SE, 2 SW, 3 W, 4 NW, 5 NE
        odd = r % 2
        return [(c + 1, r), (c + odd, r + 1), (c + odd - 1, r + 1), (c - 1, r), (c + odd - 1, r - 1), (c + odd, r - 1)][side]

    cells = {(c, r) for c in range(cols) for r in range(rows)}
    nbrs = {p: [q for side in range(6) if (q := across(*p, side)) in cells] for p in cells}
    a, b = (0, entry_row), (cols - 1, exit_row)
    for seed in range(seed0, seed0 + 5000):
        links = carve_graph(nbrs, a, random.Random(seed), newest)
        route = way(links, a, b)
        if length[0] <= len(route) <= length[1]:
            break
    else:
        raise RuntimeError("no honeycomb maze")
    if seed != seed0:
        print(f"hex_maze: seed {seed} passes (asked from {seed0}), the way is {len(route)} cells")
    d = []
    for c, r in sorted(cells):
        x, y = centre(c, r)
        v = [(x + R * math.cos(math.radians(30 + 60 * k)), y + R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
        for side in range(6):
            q = across(c, r, side)
            if q not in cells:
                wall = not (((c, r) == a and side == 3) or ((c, r) == b and side == 0))
            else:
                wall = side < 3 and frozenset(((c, r), q)) not in links
            if wall:
                (x1, y1), (x2, y2) = v[(side + 5) % 6], v[side]
                d.append(f"M {x1:.2f} {y1:.2f} L {x2:.2f} {y2:.2f}")
    width, height = w * (cols + 0.5), R * (1.5 * rows + 0.5)
    out = (f'<rect class="paint" filter="url(#wash)" x="{x0 - 1:.2f}" y="{y0 - 1:.2f}" width="{width + 2:.2f}" '
           f'height="{height + 2:.2f}" rx="6" fill="#fbe9bd" opacity=".9"/>')
    out += (f'<path d="{" ".join(d)}" fill="none" stroke="{WALL}" stroke-width=".95" stroke-linecap="round" '
            f'filter="url(#pencil)"/>')
    (ax, ay), (bx, by) = centre(*a), centre(*b)
    out += arrow(ax - w / 2 - 6, ay, ax - w / 2 - 1.2, ay) + start(ax, ay)
    out += trail([(ax - w / 2 - 3, ay)] + [centre(*p) for p in route] + [(bx + w / 2 + 3, by)])
    return out, ay, by, bx + w / 2


def _inside(px: float, py: float, poly: list) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def count_maze(x0: float, y0: float, cell: float, cols: int, rows: int, seed0: int, steps: int, by: int) -> str:
    """A number grid with one way that counts by `by` (5, 10, 15 ...) in exactly `steps` cells. Every other
    cell holds a number of the same count, so the way does not stand out, but no cell that touches the
    way (corners too) holds the way's next number."""
    for seed in range(seed0, seed0 + 20000):
        answer = way(carve(cols, rows, seed, 0.85), (0, 0), (cols - 1, rows - 1))
        if len(answer) == steps:
            break
    else:
        raise RuntimeError("no number maze of that length")
    if seed != seed0:
        print(f"count_maze: seed {seed} passes (asked from {seed0})")
    rng = random.Random(seed)
    on = {c: (i + 1) * by for i, c in enumerate(answer)}
    top = steps * by
    out = ""
    for r in range(rows):
        for c in range(cols):
            if (c, r) in on:
                v = on[(c, r)]
            else:
                near = [on[(c + i, r + j)] for i in (-1, 0, 1) for j in (-1, 0, 1) if (c + i, r + j) in on]
                mid = sum(near) / len(near) if near else rng.randint(1, steps) * by
                pool = sorted((v for v in range(by, top + 1, by) if all(v != p + by for p in near)), key=lambda v: abs(v - mid))
                v = rng.choice(pool[:7])
            x, y = x0 + c * cell, y0 + r * cell
            fill = "#e2ede4" if (c, r) == answer[0] else "#f8dcd3" if (c, r) == answer[-1] else "#fff"
            out += (f'<rect x="{x + .5:.2f}" y="{y + .5:.2f}" width="{cell - 1:.2f}" height="{cell - 1:.2f}" rx="2.4" '
                    f'fill="{fill}" stroke="#d9cfc1" stroke-width=".45"/>' + num(x + cell / 2, y + cell / 2, v, cell * 0.4))
    return out + trail([(x0 + (c + .5) * cell, y0 + (r + .5) * cell) for c, r in answer], cell * 0.6, .25)


# ------------------------------------------------------------------ puzzles and pictures

def sequence(y: float, rule: str) -> str:
    """Ten places: seven shapes of the rule, then three empty boxes to draw in."""
    out = ""
    for i, kind in enumerate(rule):
        cx = 21 + i * 17.6
        out += shape4(kind, cx, y, 5.2) if i < 7 else (
            f'<rect x="{cx - 7:.2f}" y="{y - 7:.2f}" width="14" height="14" rx="3" fill="#fff" stroke="{OCHRE}" '
            f'stroke-width=".7" stroke-dasharray="1.8 1.3"/>' + _a(shape4(kind, cx, y, 3.6)))
    return out


def matrix(x: float, y: float, cell: float, makers: list, options: list, right: int, ox: float) -> str:
    """A 3 x 3 grid of pictures with the last one missing, and three cards to choose from.
    makers = 9 drawers f(cx, cy), row by row; options = 3 drawers; right = the card that fits."""
    out = f'<rect x="{x}" y="{y}" width="{3 * cell}" height="{3 * cell}" rx="2" fill="#fff" stroke="{WALL}" stroke-width=".9"/>'
    for i in (1, 2):
        out += (f'<line x1="{x + i * cell}" y1="{y}" x2="{x + i * cell}" y2="{y + 3 * cell}" stroke="{WALL}" stroke-width=".4"/>'
                f'<line x1="{x}" y1="{y + i * cell}" x2="{x + 3 * cell}" y2="{y + i * cell}" stroke="{WALL}" stroke-width=".4"/>')
    for i, f in enumerate(makers):
        cx, cy = x + (i % 3 + .5) * cell, y + (i // 3 + .5) * cell
        out += f(cx, cy) if i < 8 else (num(cx, cy, "?", cell * 0.55, fill=OCHRE) if not SOLVE else f'<g opacity=".55">{f(cx, cy)}</g>')
    high = (3 * cell - 5) / 3
    for j, f in enumerate(options):
        oy = y + j * (high + 2.5)
        out += card(ox, oy, 22, high) + f(ox + 11, oy + high / 2) + (frame(ox, oy, 22, high) if j == right else "")
    return out


def latin(x0: float, y0: float, cell: float, solution: list, clues: int, seed0: int, draw, empty=None, answer=None) -> str:
    """A sudoku of 3 x 3 or 4 x 4 (with its four boxes) and exactly one answer. draw(v, cx, cy) draws a value;
    empty(cx, cy) draws an empty cell; answer(v, cx, cy) draws a value in the answers build (if none: draw, paler)."""
    n = len(solution)

    def answers(grid: list) -> int:
        for r in range(n):
            for c in range(n):
                if grid[r][c] is None:
                    total = 0
                    for v in range(n):
                        if v in grid[r] or v in [grid[rr][c] for rr in range(n)]:
                            continue
                        if n == 4 and v in [grid[rr][cc] for rr in range(r // 2 * 2, r // 2 * 2 + 2) for cc in range(c // 2 * 2, c // 2 * 2 + 2)]:
                            continue
                        grid[r][c] = v
                        total += answers(grid)
                        grid[r][c] = None
                        if total > 1:
                            return total
                    return total
        return 1

    cells = [(r, c) for r in range(n) for c in range(n)]
    for seed in range(seed0, seed0 + 3000):
        given = set(random.Random(seed).sample(cells, clues))
        if (all(any((r, c) in given for c in range(n)) for r in range(n))
                and answers([[solution[r][c] if (r, c) in given else None for c in range(n)] for r in range(n)]) == 1):
            break
    else:
        raise RuntimeError("no sudoku with one answer")
    out = f'<rect x="{x0}" y="{y0}" width="{n * cell}" height="{n * cell}" rx="2" fill="#fff"/>'
    for r, c in cells:
        cx, cy = x0 + (c + .5) * cell, y0 + (r + .5) * cell
        if (r, c) in given:
            out += draw(solution[r][c], cx, cy)
        else:
            shown = answer(solution[r][c], cx, cy) if answer else f'<g opacity=".5">{draw(solution[r][c], cx, cy)}</g>'
            out += (empty(cx, cy) if empty else "") + _a(shown)
    for i in range(n + 1):
        w = 1.1 if i in (0, n) or (n == 4 and i == 2) else .45
        out += (f'<line x1="{x0 + i * cell}" y1="{y0}" x2="{x0 + i * cell}" y2="{y0 + n * cell}" stroke="{WALL}" stroke-width="{w}" stroke-linecap="round"/>'
                f'<line x1="{x0}" y1="{y0 + i * cell}" x2="{x0 + n * cell}" y2="{y0 + i * cell}" stroke="{WALL}" stroke-width="{w}" stroke-linecap="round"/>')
    return out


def stone(cx: float, cy: float, value: int, blank: bool, r: float = 6.6) -> str:
    """A number in a round stone; a blank stone is there to be filled."""
    if blank:
        return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#9aa3b8" stroke-width=".6" stroke-dasharray="1.6 1.4"/>'
                + _a(num(cx, cy, value, r * 0.9, fill=ANS)))
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PALE["blue"]}" stroke="#aebdd2" stroke-width=".5"/>' + num(cx, cy, value, r * 0.9)


def house(x: float, y: float, w: float, roof: str) -> str:
    """A small house with a roof of the given colour, in a square of side w."""
    wall = (f'<rect x="{x + w * .15:.2f}" y="{y + w * .47:.2f}" width="{w * .7:.2f}" height="{w * .47:.2f}" fill="#fbf3e2" stroke="{SEPIA}" stroke-width=".5"/>'
            f'<rect x="{x + w * .42:.2f}" y="{y + w * .66:.2f}" width="{w * .16:.2f}" height="{w * .28:.2f}" fill="#d9b98a" stroke="{SEPIA}" stroke-width=".4"/>')
    top = f'<path d="M {x + w * .04:.2f} {y + w * .5:.2f} L {x + w / 2:.2f} {y + w * .08:.2f} L {x + w * .96:.2f} {y + w * .5:.2f} Z" fill="{roof}" stroke="{roof}" stroke-width=".8" stroke-linejoin="round"/>'
    return wall + f'<g class="paint" filter="url(#wc)">{top}</g>' * 2


_FRAC = {}


def content_frac(name: str) -> tuple:
    """Where the painted thing sits inside its square picture, as fractions (x0, y0, x1, y1)."""
    if name not in _FRAC:
        g = np.asarray(Image.open(HERE / "art" / f"{name}.jpg").convert("L")) < 236
        rows = np.where(g.sum(axis=1) > g.shape[1] * 0.012)[0]
        cols = np.where(g.sum(axis=0) > g.shape[0] * 0.012)[0]
        _FRAC[name] = (cols[0] / g.shape[1], rows[0] / g.shape[0], (cols[-1] + 1) / g.shape[1], (rows[-1] + 1) / g.shape[0])
    return _FRAC[name]


def balance(cx: float, top: float, half: float, heavy: str, light: str, s: float = 22) -> str:
    """A balance. The heavy thing is on the left pan, which is lower; the light one is on the right pan."""
    by, drop, rope = top + 8, 6, 24
    out = (f'<path d="M {cx} {by} V {by + 40} M {cx - 11} {by + 40} H {cx + 11}" fill="none" stroke="{SEPIA}" stroke-width="1.6" stroke-linecap="round"/>'
           f'<path d="M {cx - half} {by + drop} L {cx + half} {by - drop}" fill="none" stroke="{SEPIA}" stroke-width="1.3" stroke-linecap="round"/>'
           f'<circle cx="{cx}" cy="{by}" r="1.7" fill="{OCHRE}" stroke="{SEPIA}" stroke-width=".4"/>')
    for name, px, py in ((heavy, cx - half, by + drop), (light, cx + half, by - drop)):
        _, _, _, foot = content_frac(name)
        out += (f'<path d="M {px} {py} L {px - 12} {py + rope} M {px} {py} L {px + 12} {py + rope}" fill="none" stroke="{SEPIA}" stroke-width=".4"/>'
                + art(name, px - s / 2, py + rope + 0.6 - foot * s, s, blend=True)
                + f'<path d="M {px - 13} {py + rope} Q {px} {py + rope + 7} {px + 13} {py + rope} Z" fill="{PALE["ochre"]}" stroke="{SEPIA}" stroke-width=".5" stroke-linejoin="round"/>')
    return out


def scene(x: float, y: float, w: float, h: float, key: str, items: list, ground: float) -> str:
    """A small garden picture: sky, a strip of grass from `ground` (a fraction of h) down, and the
    items (name, x, y, size, mirrored) placed in mm from the top left corner."""
    gy = y + h * ground
    inside = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#eaf1f7"/>'
              f'<path class="paint" filter="url(#wash)" d="M {x - 6} {gy} C {x + w * .3} {gy - 5}, {x + w * .65} {gy + 4}, {x + w + 6} {gy - 2} '
              f'L {x + w + 6} {y + h + 8} L {x - 6} {y + h + 8} Z" fill="#dcead2"/>')
    inside += "".join(art(n, x + ix, y + iy, s, flip=f, blend=True) for n, ix, iy, s, f in items)
    return (f'<clipPath id="clip-{key}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/></clipPath>'
            f'<g clip-path="url(#clip-{key})">{inside}</g>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="none" stroke="{CARD}" stroke-width=".6"/>')
