#!/usr/bin/env python3
"""Draw the Queñoa (Polylepis tarapacana) silhouette as an original SVG.

Deterministic: the same seed and parameters always produce the same file.
Standard library only. Output is a single-colour drawing using
`currentColor`, so the composer chooses the ink colour.

Morphology notes (species.toml): low, irregular, spreading crown; gnarled,
multiple, leaning stems; exfoliating bark; small trifoliolate leaves crowded in
rosettes at the branch tips. The ground carries ichu grass tussocks, as on the
Altiplano.

Usage: python3 silhouette.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass

SEED = 20261219

# Canopy envelope: procedural branches stop when they leave this ellipse.
CANOPY = (760.0, 400.0, 700.0, 300.0)  # cx, cy, rx, ry
TWIG_WIDTH = 2.2  # branches thinner than this end in a foliage pad


# --- geometry ---------------------------------------------------------------

Point = tuple[float, float]


def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def catmull_rom(points: list[Point], closed: bool = False) -> str:
    """Smooth path through points, as cubic Beziers."""
    n = len(points)
    if n < 2:
        return ""
    pts = points
    d = [f"M{fmt(pts[0][0])} {fmt(pts[0][1])}"]
    last = n if closed else n - 1
    for i in range(last):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(
            f"C{fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p2[0])} {fmt(p2[1])}"
        )
    if closed:
        d.append("Z")
    return "".join(d)


def sample_curve(ctrl: list[Point], per_segment: int = 6) -> list[Point]:
    """Dense points along a Catmull-Rom curve through `ctrl`."""
    out: list[Point] = []
    n = len(ctrl)
    for i in range(n - 1):
        p0 = ctrl[max(i - 1, 0)]
        p1, p2 = ctrl[i], ctrl[i + 1]
        p3 = ctrl[min(i + 2, n - 1)]
        for k in range(per_segment):
            t = k / per_segment
            t2, t3 = t * t, t * t * t
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p1[j]
                        + (-p0[j] + p2[j]) * t
                        + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3
                    )
                    for j in range(2)
                )
            )
    out.append(ctrl[-1])
    return out


def normals(spine: list[Point]) -> list[Point]:
    out = []
    for i in range(len(spine)):
        a = spine[max(i - 1, 0)]
        b = spine[min(i + 1, len(spine) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        out.append((-dy / length, dx / length))
    return out


def ribbon(spine: list[Point], widths: list[float], round_tip: bool = True) -> str:
    """Closed outline of a tapered stroke along `spine`."""
    ns = normals(spine)
    left = [(p[0] + n[0] * w / 2, p[1] + n[1] * w / 2) for p, n, w in zip(spine, ns, widths)]
    right = [(p[0] - n[0] * w / 2, p[1] - n[1] * w / 2) for p, n, w in zip(spine, ns, widths)]
    outline = left
    if round_tip:
        (x0, y0), (x1, y1) = spine[-2], spine[-1]
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        r = widths[-1] / 2
        outline = left + [(x1 + (x1 - x0) / length * r, y1 + (y1 - y0) / length * r)]
    outline = outline + right[::-1]
    return catmull_rom(outline, closed=True)


def heading(a: Point, b: Point) -> float:
    return math.atan2(b[1] - a[1], b[0] - a[0])


def in_canopy(p: Point) -> bool:
    cx, cy, rx, ry = CANOPY
    return ((p[0] - cx) / rx) ** 2 + ((p[1] - cy) / ry) ** 2 <= 1.0


# --- drawing ----------------------------------------------------------------


@dataclass
class Branch:
    spine: list[Point]
    widths: list[float]
    depth: int


class Drawing:
    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        self.branches: list[Branch] = []
        self.tips: list[tuple[Point, float]] = []  # (position, heading)
        self.bark_cuts: list[str] = []
        self.ground: list[str] = []

    # -- stems drawn by hand ---------------------------------------------

    def stem(self, ctrl: list[Point], w0: float, w1: float, gnarl: float = 0.1, root: bool = False) -> Branch:
        rng = self.rng
        ctrl = [ctrl[0]] + [(x + rng.uniform(-7, 7), y + rng.uniform(-7, 7)) for x, y in ctrl[1:]]
        spine = sample_curve(ctrl, per_segment=10)
        n = len(spine)
        widths = []
        phase = rng.uniform(0, math.tau)
        for i, _ in enumerate(spine):
            t = i / (n - 1)
            base = w0 + (w1 - w0) * (t**0.7)
            bulge = 1 + gnarl * math.sin(phase + t * 17) + gnarl * 0.7 * math.sin(phase * 2 + t * 43)
            bulge += gnarl * 0.5 * math.sin(phase * 3 + t * 97)
            flare = 1 + max(0.0, 0.1 - t) / 0.1 * 0.55 if root else 1
            widths.append(base * bulge * flare)
        b = Branch(spine, widths, 0)
        self.branches.append(b)
        return b

    # -- procedural growth ------------------------------------------------

    def grow(self, start: Point, angle: float, length: float, width: float, depth: int) -> None:
        rng = self.rng
        step = max(4.0, length / 14)
        spine = [start]
        widths = [width]
        a = angle
        travelled = 0.0
        end_width = max(width * 0.55, TWIG_WIDTH * 0.7)
        while travelled < length:
            # Gnarl, an upward pull, and a pull toward horizontal spread.
            a += rng.gauss(0, 0.16)
            a += (-math.pi / 2 - a) * 0.035
            x, y = spine[-1]
            nxt = (x + math.cos(a) * step, y + math.sin(a) * step)
            if not in_canopy(nxt) and depth > 0:
                break
            spine.append(nxt)
            travelled += step
            widths.append(width + (end_width - width) * travelled / length)
        if len(spine) < 3:
            self.tips.append((spine[-1], a))
            return
        self.branches.append(Branch(spine, widths, depth))
        self.spawn_children(spine, widths, depth)
        if widths[-1] <= TWIG_WIDTH or depth >= 5:
            self.tips.append((spine[-1], heading(spine[-2], spine[-1])))
        else:
            self.grow(spine[-1], heading(spine[-2], spine[-1]), length * 0.6, widths[-1], depth + 1)

    def spawn_children(self, spine: list[Point], widths: list[float], depth: int, *, start: float = 0.35) -> None:
        rng = self.rng
        n = len(spine)
        count = rng.randint(1, 2) if depth < 3 else rng.randint(1, 3)
        side = rng.choice((-1, 1))
        for _ in range(count):
            i = rng.randint(int(n * start), n - 2)
            p = spine[i]
            w = widths[i] * rng.uniform(0.45, 0.7)
            if w < TWIG_WIDTH * 0.6:
                self.tips.append((p, heading(spine[i], spine[i + 1])))
                continue
            a = heading(spine[i], spine[i + 1]) + side * math.radians(rng.uniform(25, 60))
            side = -side
            length = rng.uniform(60, 150) * (0.75**depth) * (w / 6) ** 0.35
            self.grow(p, a, length, w, depth + 1)

    def branch_from(self, stem: Branch, start: float, end: float, count: int, length: float, ratio: float) -> None:
        """Procedural branches along a hand-drawn stem, between fractions start..end."""
        rng = self.rng
        n = len(stem.spine)
        for k in range(count):
            t = start + (end - start) * (k + rng.uniform(0.1, 0.9)) / count
            i = min(int(t * (n - 1)), n - 2)
            p = stem.spine[i]
            h = heading(stem.spine[i], stem.spine[i + 1])
            side = 1 if k % 2 else -1
            a = h + side * math.radians(rng.uniform(30, 65))
            self.grow(p, a, length * rng.uniform(0.7, 1.2), stem.widths[i] * ratio, 1)

    # -- bark --------------------------------------------------------------

    def bark(self, stem: Branch, count: int) -> None:
        """Thin cut-outs following the stem: exfoliating bark in negative space."""
        rng = self.rng
        n = len(stem.spine)
        ns = normals(stem.spine)
        for _ in range(count):
            i0 = rng.randint(int(n * 0.12), int(n * 0.7))
            span = rng.randint(4, max(5, n // 5))
            i1 = min(i0 + span, n - 1)
            offset = rng.uniform(-0.32, 0.32)
            drift = rng.uniform(-0.08, 0.08)
            pts, ws = [], []
            for j in range(i0, i1 + 1):
                t = (j - i0) / max(i1 - i0, 1)
                o = (offset + drift * t) * stem.widths[j]
                p, nn = stem.spine[j], ns[j]
                pts.append((p[0] + nn[0] * o, p[1] + nn[1] * o))
                ws.append(stem.widths[j] * 0.06 * math.sin(math.pi * t) + 0.3)
            if len(pts) >= 3:
                self.bark_cuts.append(ribbon(pts, ws, round_tip=False))

    # -- ground ------------------------------------------------------------

    def mound(self) -> None:
        pts = [(210, 968), (290, 940), (370, 914), (450, 898), (530, 902), (620, 922), (710, 946), (790, 966), (760, 976), (250, 977)]
        self.ground.append(catmull_rom(pts, closed=True))
        for cx, cy, rx, ry in [(520, 908, 40, 22), (375, 916, 28, 15), (600, 928, 24, 13), (300, 940, 16, 9)]:
            blob = []
            for k in range(14):
                a = math.tau * k / 14
                r = 1 + self.rng.uniform(-0.12, 0.12)
                blob.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r * (0.7 if math.sin(a) < 0 else 1)))
            self.ground.append(catmull_rom(blob, closed=True))

    def tussock(self, base: Point, blades: int, height: float) -> None:
        rng = self.rng
        for _ in range(blades):
            a = -math.pi / 2 + max(-0.75, min(0.75, rng.gauss(0, 0.4)))
            h = height * rng.uniform(0.55, 1.1)
            bend = rng.uniform(-0.6, 0.6)
            ctrl = [base]
            x, y = base
            for k in range(1, 5):
                t = k / 4
                aa = a + bend * t * t
                x += math.cos(aa) * h / 4
                y += math.sin(aa) * h / 4
                ctrl.append((x, y))
            spine = sample_curve(ctrl, per_segment=3)
            w0 = rng.uniform(1.6, 2.6)
            widths = [w0 * (1 - i / len(spine)) + 0.15 for i in range(len(spine))]
            self.ground.append(ribbon(spine, widths))


# --- foliage ------------------------------------------------------------------

def leaflet(length: float, width: float) -> str:
    """Obovate leaflet pointing up from (0, 0)."""
    L, W = length, width
    return (
        f"M0 0C{fmt(.35*W)} {fmt(-.25*L)} {fmt(.62*W)} {fmt(-.58*L)} {fmt(.5*W)} {fmt(-.84*L)}"
        f"C{fmt(.38*W)} {fmt(-1.02*L)} {fmt(-.38*W)} {fmt(-1.02*L)} {fmt(-.5*W)} {fmt(-.84*L)}"
        f"C{fmt(-.62*W)} {fmt(-.58*L)} {fmt(-.35*W)} {fmt(-.25*L)} 0 0Z"
    )


def rotate_path(d_fn, angle_deg: float, dx: float, dy: float) -> str:
    return f'<path transform="translate({fmt(dx)} {fmt(dy)}) rotate({fmt(angle_deg)})" d="{d_fn}"/>'


def trifoliolate(angle: float, petiole: float) -> str:
    """One leaf: petiole, a terminal leaflet and one lateral pair."""
    parts = [f'<g transform="rotate({fmt(angle)})">']
    parts.append(f'<path d="M-0.35 0L0.35 0L0.25 {fmt(-petiole)}L-0.25 {fmt(-petiole)}Z"/>')
    parts.append(rotate_path(leaflet(6.5, 3.4), 0, 0, -petiole))
    parts.append(rotate_path(leaflet(5.0, 2.8), -58, 0, -petiole + 0.4))
    parts.append(rotate_path(leaflet(5.0, 2.8), 58, 0, -petiole + 0.4))
    parts.append("</g>")
    return "".join(parts)


def rosette_symbols(rng: random.Random, variants: int = 3) -> list[str]:
    """Leaves crowded at a twig tip, fanned upward."""
    out = []
    for v in range(variants):
        fan = rng.randint(4, 6)
        leaves = []
        for k in range(fan):
            a = -75 + 150 * k / (fan - 1) + rng.uniform(-10, 10)
            leaves.append(trifoliolate(a, rng.uniform(3.0, 5.0)))
        out.append(f'<symbol id="r{v}" overflow="visible">{"".join(leaves)}</symbol>')
    return out


Rosette = tuple[float, float, float, float, int]  # x, y, rotation, scale, variant


def pad_placements(rng: random.Random, tip: Point, h: float) -> list[Rosette]:
    """A cloud of rosettes around a twig tip, flattened like queñoa foliage."""
    out: list[Rosette] = []
    count = rng.randint(5, 9)
    rx, ry = rng.uniform(22, 34), rng.uniform(10, 15)
    cx = tip[0] + math.cos(h) * 6
    cy = tip[1] + math.sin(h) * 6 - 5
    for _ in range(count):
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random())
        x = cx + math.cos(a) * rx * r
        y = cy + math.sin(a) * ry * r
        rot = rng.gauss(0, 28) + (x - cx) / rx * 25
        s = rng.uniform(0.95, 1.3)
        out.append((x, y, rot, s, rng.randrange(3)))
    return out


def foliage_pad(tip: Point, rosettes: list[Rosette]) -> list[str]:
    uses = []
    for x, y, rot, s, v in rosettes:
        uses.append(
            f'<use href="#r{v}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(rot)}) scale({s:.2f})"/>'
        )
        # A short twig joining the rosette to the tip.
        uses.append(
            f'<path d="M{fmt(tip[0])} {fmt(tip[1])}L{fmt(x)} {fmt(y)}" stroke="currentColor" stroke-width="0.9" stroke-linecap="round" fill="none"/>'
        )
    return uses


# --- composition --------------------------------------------------------------

def build_tree(seed: int = SEED) -> tuple[Drawing, dict[str, Branch], list[tuple[Point, list[Rosette]]], random.Random]:
    """The Queñoa tree shared by every artwork family: same seed, same tree."""
    d = Drawing(seed)

    # Two stems from one root crown: the main one leans right, the second left.
    main = d.stem([(470, 905), (478, 820), (515, 720), (585, 615), (650, 530), (690, 440), (712, 350), (745, 270)], 118, 20, gnarl=0.12, root=True)
    second = d.stem([(440, 905), (408, 830), (388, 740), (345, 650), (300, 565), (272, 480), (262, 420)], 68, 12, gnarl=0.14, root=True)
    # Long limb reaching right, drooping then lifting at the end.
    reach = d.stem([(595, 600), (700, 560), (820, 548), (930, 572), (1040, 588), (1150, 566), (1260, 532), (1350, 520)], 40, 7, gnarl=0.14)
    upper_left = d.stem([(690, 455), (640, 385), (570, 330), (495, 300), (430, 292)], 24, 6)
    upper_right = d.stem([(730, 300), (810, 262), (905, 238), (1000, 246), (1080, 270)], 20, 5)
    left_low = d.stem([(320, 610), (255, 560), (190, 520), (130, 500)], 18, 5)

    for stem, args in [
        (main, (0.62, 1.0, 4, 120, 0.3)),
        (second, (0.5, 1.0, 3, 110, 0.4)),
        (reach, (0.15, 1.0, 7, 105, 0.55)),
        (upper_left, (0.2, 1.0, 5, 95, 0.6)),
        (upper_right, (0.2, 1.0, 5, 95, 0.6)),
        (left_low, (0.2, 1.0, 3, 80, 0.6)),
    ]:
        d.branch_from(stem, *args)
    for stem in (main, second, reach, upper_left, upper_right, left_low):
        d.tips.append((stem.spine[-1], heading(stem.spine[-2], stem.spine[-1])))

    d.bark(main, 26)
    d.bark(second, 14)
    d.bark(reach, 8)

    d.mound()
    for base, blades, h in [((300, 930), 22, 60), ((610, 932), 18, 55), ((715, 950), 12, 40), ((262, 950), 10, 34), ((395, 918), 8, 30)]:
        d.tussock(base, blades, h)

    rng = random.Random(seed + 1)
    symbols_rng_state = rng.getstate()
    rosette_symbols(rng)  # consume the same draws as the silhouette's symbols
    pads = [(p, pad_placements(rng, p, h)) for p, h in d.tips]
    rng.setstate(symbols_rng_state)
    stems = dict(main=main, second=second, reach=reach, upper_left=upper_left, upper_right=upper_right, left_low=left_low)
    return d, stems, pads, rng


def tree_bounds(d: Drawing) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for b in d.branches:
        for (x, y), w in zip(b.spine, b.widths):
            xs += [x - w, x + w]; ys += [y - w, y + w]
    for (x, y), _ in d.tips:
        xs += [x - 60, x + 60]; ys += [y - 45, y + 20]
    xs += [200, 800]; ys += [985]
    return min(xs), min(ys), max(xs), max(ys)


def draw(seed: int = SEED) -> str:
    d, _stems, pads, rng = build_tree(seed)
    symbols = rosette_symbols(rng)
    foliage = []
    for p, rosettes in pads:
        foliage.extend(foliage_pad(p, rosettes))

    wood = [f'<path d="{ribbon(b.spine, b.widths)}"/>' for b in d.branches]
    cuts = [f'<path d="{c}"/>' for c in d.bark_cuts]
    ground = [f'<path d="{g}"/>' for g in d.ground]

    x0, y0, x1, y1 = tree_bounds(d)
    vb = f"{fmt(x0)} {fmt(y0)} {fmt(x1 - x0)} {fmt(y1 - y0)}"
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" fill="currentColor">',
            "<!-- Queñoa (Polylepis tarapacana) silhouette. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/quenoa/art/silhouette.py, seed {seed}. -->",
            "<defs>",
            *symbols,
            '<mask id="bark" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="1100">',
            '<rect x="0" y="0" width="1600" height="1100" fill="#fff"/>',
            '<g fill="#000">',
            *cuts,
            "</g></mask>",
            "</defs>",
            '<g mask="url(#bark)">',
            *wood,
            "</g>",
            *foliage,
            *ground,
            "</svg>",
            "",
        ]
    )


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(draw())
    return 0


if __name__ == "__main__":
    sys.exit(main())
