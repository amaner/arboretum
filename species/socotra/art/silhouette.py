#!/usr/bin/env python3
"""Draw the Socotra dragon's blood tree (Dracaena cinnabari) silhouette as an original SVG.

Deterministic: the same seed and parameters always produce the same file. Ink
is `currentColor`, so the composer chooses the colour.

Morphology (species.toml): a single stout trunk with smooth bark; branches that
fork in two again and again, fanning out to a dense, flat-topped umbrella
crown; dense tufts of stiff sword-shaped leaves only at the branch tips. The
ground is a limestone plateau with boulders and small shrubs.

Usage: uv run python species/socotra/art/silhouette.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field

from arboretum.artwork.draw import Point, catmull_rom, fmt, heading, ribbon, sample_curve

SEED = 20261220

GROUND_Y = 905.0
FORK = (520.0, 600.0)  # where the trunk divides
CENTER = (520.0, 640.0)  # the crown fans out around this point
CROWN_RX, CROWN_TOP, CROWN_RIM = 540.0, 420.0, 170.0  # half-width, height at the top, height at the rim
LEVELS = 3  # forks after the primary limbs


def crown_point(theta: float) -> Point:
    """Where a branch heading out at `theta` meets the umbrella surface."""
    u = math.cos(theta)  # -1 at the left rim, 1 at the right
    x = CENTER[0] + CROWN_RX * u
    # Flattened top falling to a drooping rim.
    h = CROWN_RIM + (CROWN_TOP - CROWN_RIM) * (1 - abs(u) ** 2.4) ** 0.6
    return (x, CENTER[1] - h)


@dataclass
class Segment:
    spine: list[Point]
    widths: list[float]
    level: int


@dataclass
class Tree:
    segments: list[Segment] = field(default_factory=list)
    tips: list[tuple[Point, float]] = field(default_factory=list)  # position, heading
    ground: list[str] = field(default_factory=list)


def limb(rng: random.Random, start: Point, end: Point, w0: float, w1: float, steps: int = 6) -> tuple[list[Point], list[float]]:
    """A limb from start to end that rises steeply first, then leans outward."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    mid = (start[0] + dx * 0.35 + rng.gauss(0, 3), start[1] + dy * 0.6 + rng.gauss(0, 3))
    spine = sample_curve([start, mid, end], per_segment=steps // 2)
    widths = [w0 + (w1 - w0) * k / (len(spine) - 1) for k in range(len(spine))]
    return spine, widths


def grow(rng: random.Random, tree: Tree, start: Point, theta: float, spread: float, width: float, level: int) -> None:
    target = crown_point(theta)
    remaining = LEVELS - level + 1
    if level > LEVELS:
        end = (target[0] + rng.gauss(0, 6), target[1] + rng.uniform(-8, 34))
    else:
        f = 1 / (remaining + 0.6) * rng.uniform(0.9, 1.1)
        end = (start[0] + (target[0] - start[0]) * f, start[1] + (target[1] - start[1]) * f)
    final = level > LEVELS
    w1 = width * (0.55 if final else 0.72)
    spine, widths = limb(rng, start, end, width, w1)
    tree.segments.append(Segment(spine, widths, level))
    if final:
        tree.tips.append((spine[-1], heading(spine[-2], spine[-1])))
        return
    half = spread / 2
    for side in (-1, 1):
        grow(rng, tree, spine[-1], theta + side * half / 2 + rng.gauss(0, half * 0.08), half, w1, level + 1)


def build_tree(seed: int = SEED) -> Tree:
    rng = random.Random(seed)
    tree = Tree()

    # Trunk: stout and nearly straight, flaring at the root and swelling at the fork.
    ctrl = [(500, GROUND_Y + 8), (506, 810), (512, 720), (517, 650), (FORK[0], FORK[1] - 10)]
    spine = sample_curve(ctrl, per_segment=10)
    n = len(spine)
    widths = []
    for i in range(n):
        t = i / (n - 1)
        w = 104 - 22 * t
        w *= 1 + max(0.0, 0.12 - t) / 0.12 * 0.75  # root flare
        w *= 1 + max(0.0, t - 0.8) / 0.2 * 0.2  # swelling below the fork
        w *= 1 + 0.025 * math.sin(t * 23 + 1.3)
        widths.append(w)
    tree.segments.append(Segment(spine, widths, -1))

    # Primary limbs radiate from the fork; each covers an equal slice of the crown.
    limbs = 5
    lo, hi = math.radians(-174), math.radians(-6)
    span = (hi - lo) / limbs
    for k in range(limbs):
        theta = lo + span * (k + 0.5)
        start = (FORK[0] + math.cos(theta) * 22, FORK[1] + 24)
        grow(rng, tree, start, theta, span, 40 - abs(k - 2) * 4, 0)

    ground(rng, tree)
    return tree


def ground(rng: random.Random, tree: Tree) -> None:
    """Limestone plateau: a low ground line, boulders, and small twiggy shrubs."""
    pts = [(120, 948), (200, 930), (300, 914), (420, 902), (560, 900), (700, 910), (820, 926), (930, 944), (930, 956), (120, 956)]
    tree.ground.append(catmull_rom(pts, closed=True))
    for cx, cy, rx, ry in [(330, 908, 40, 22), (640, 910, 34, 18), (760, 921, 22, 12), (230, 922, 18, 10)]:
        blob = []
        for k in range(14):
            a = math.tau * k / 14
            r = 1 + rng.uniform(-0.1, 0.1)
            # Flat-topped, blocky limestone.
            yy = math.sin(a) * ry * r * (0.6 if math.sin(a) < 0 else 1)
            blob.append((cx + math.cos(a) * rx * r, cy + max(yy, -ry * 0.55)))
        tree.ground.append(catmull_rom(blob, closed=True))
    for base, size, stems in [((265, 916), 30, 7), ((715, 914), 26, 6), ((860, 934), 18, 5), ((170, 944), 14, 4)]:
        for k in range(stems):
            a = math.radians(-150 + 120 * (k + rng.uniform(0.2, 0.8)) / stems)
            shrub(rng, tree, base, a, size * rng.uniform(0.7, 1.1), 3.2, 1)


def shrub(rng: random.Random, tree: Tree, p: Point, a: float, length: float, width: float, depth: int) -> None:
    end = (p[0] + math.cos(a) * length, p[1] + math.sin(a) * length)
    mid = ((p[0] + end[0]) / 2 + rng.uniform(-3, 3), (p[1] + end[1]) / 2)
    spine = sample_curve([p, mid, end], per_segment=3)
    tree.ground.append(ribbon(spine, [width * (1 - 0.4 * i / len(spine)) for i in range(len(spine))]))
    if depth >= 4:
        return
    for _ in range(rng.randint(2, 4)):
        shrub(rng, tree, end, a + rng.uniform(-0.7, 0.7), length * rng.uniform(0.5, 0.7), width * 0.62, depth + 1)


# --- leaf tufts ---------------------------------------------------------------

def sword_leaf(angle_deg: float, length: float, width: float, droop: float) -> str:
    """A stiff, narrow, pointed leaf from (0, 0); `droop` bends it outward at the tip."""
    a = math.radians(angle_deg - 90)
    side = 1 if angle_deg >= 0 else -1
    pts, widths = [], []
    for k in range(9):
        t = k / 8
        x = math.cos(a) * length * t - math.sin(a) * side * droop * t * t
        y = math.sin(a) * length * t + abs(math.cos(a)) * droop * t * t * 0.6
        pts.append((x, y))
        widths.append(width * (1 - t) ** 0.8 * (0.7 + 0.3 * math.sin(math.pi * min(1, t * 1.6))) + 0.05)
    return f'<path d="{ribbon(pts, widths, round_tip=False)}"/>'


def tuft_symbols(rng: random.Random, variants: int = 4) -> list[str]:
    out = []
    for v in range(variants):
        leaves = []
        count = rng.randint(22, 27)
        for k in range(count):
            # Fan from drooping-left through upright to drooping-right; longest near vertical.
            a = -150 + 300 * (k + rng.uniform(0, 1)) / count
            length = 84 * (1 - 0.45 * (abs(a) / 150) ** 1.5) * rng.uniform(0.8, 1.08)
            droop = (abs(a) / 150) ** 2 * 18
            leaves.append(sword_leaf(a, length, 5.2, droop))
        out.append(f'<symbol id="t{v}" overflow="visible">{"".join(leaves)}</symbol>')
    return out


def tuft_placements(rng: random.Random, tips: list[tuple[Point, float]]) -> list[tuple[float, float, float, float, int]]:
    out = []
    for (x, y), a in tips:
        rot = math.degrees(a + math.pi / 2) * 0.35 + rng.gauss(0, 6)
        out.append((x, y, rot, rng.uniform(0.9, 1.15), rng.randrange(4)))
    return out


def tree_bounds(tree: Tree) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for s in tree.segments:
        for (x, y), w in zip(s.spine, s.widths):
            xs += [x - w, x + w]
            ys += [y - w, y + w]
    for (x, y), _ in tree.tips:
        xs += [x - 100, x + 100]
        ys += [y - 100, y + 30]
    xs += [110, 940]
    ys += [960]
    return min(xs), min(ys), max(xs), max(ys)


def draw(seed: int = SEED) -> str:
    tree = build_tree(seed)
    rng = random.Random(seed + 1)
    symbols = tuft_symbols(rng)
    tufts = [
        f'<use href="#t{v}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(r)}) scale({s:.2f})"/>'
        for x, y, r, s, v in tuft_placements(rng, tree.tips)
    ]
    wood = [f'<path d="{ribbon(s.spine, s.widths)}"/>' for s in tree.segments]
    ground_paths = [f'<path d="{g}"/>' for g in tree.ground]
    x0, y0, x1, y1 = tree_bounds(tree)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x0)} {fmt(y0)} {fmt(x1 - x0)} {fmt(y1 - y0)}" fill="currentColor">',
            "<!-- Socotra dragon's blood tree (Dracaena cinnabari) silhouette. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/socotra/art/silhouette.py, seed {seed}. -->",
            "<defs>",
            *symbols,
            "</defs>",
            *wood,
            *tufts,
            *ground_paths,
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
