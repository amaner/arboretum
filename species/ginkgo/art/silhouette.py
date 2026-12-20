#!/usr/bin/env python3
"""Draw the Ginkgo (Ginkgo biloba) silhouette as an original SVG.

Deterministic: the same seed and parameters always produce the same file. Ink
is `currentColor`, so the composer chooses the colour.

Morphology (species.toml): a single trunk, here leaning and flared at the root
as old trees are; primary branches ascending at about 45 degrees into an open,
asymmetric crown; long shoots set with stubby short shoots, each carrying a
cluster of fan-shaped leaves notched at the middle of the outer edge. Grass
tufts and stones at the foot.

Usage: uv run python species/ginkgo/art/silhouette.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field

from arboretum.artwork.draw import Point, catmull_rom, fmt, heading, ribbon, sample_curve

SEED = 20261221
GROUND_Y = 1000.0


@dataclass
class Branch:
    spine: list[Point]
    widths: list[float]
    depth: int


@dataclass
class Tree:
    branches: list[Branch] = field(default_factory=list)
    clusters: list[tuple[Point, float, float]] = field(default_factory=list)  # position, angle (deg), scale
    ground: list[str] = field(default_factory=list)


# --- leaves -------------------------------------------------------------------

def fan_leaf(radius: float, spread: float = 58, notch: float = 0.28, waves: int = 7) -> str:
    """Closed outline of a fan leaf with its base at (0, 0), opening upward."""
    pts: list[Point] = [(0.0, 0.0)]
    a0, a1 = -90 - spread, -90 + spread
    n = 28
    for k in range(n + 1):
        t = k / n
        a = math.radians(a0 + (a1 - a0) * t)
        r = radius * (1 - notch * math.exp(-((t - 0.5) / 0.035) ** 2))  # the notch
        r *= 1 + 0.025 * math.sin(t * math.pi * waves * 2)  # wavy margin
        r *= 0.93 + 0.07 * math.sin(math.pi * t) ** 0.5  # rounded shoulders
        pts.append((math.cos(a) * r, math.sin(a) * r))
    # Wedge-shaped base: the blade narrows into the petiole.
    pts.insert(1, (math.cos(math.radians(a0)) * radius * 0.18, math.sin(math.radians(a0)) * radius * 0.18))
    pts.append((math.cos(math.radians(a1)) * radius * 0.18, math.sin(math.radians(a1)) * radius * 0.18))
    return catmull_rom(pts, closed=True)


def cluster_symbol(rng: random.Random, v: int) -> str:
    """A short shoot's cluster: four to six fan leaves on slender petioles."""
    parts = []
    count = rng.randint(4, 6)
    for k in range(count):
        a = -70 + 140 * (k + rng.uniform(0.25, 0.75)) / count
        pet = rng.uniform(9, 14)
        r = rng.uniform(10, 13.5)
        notch = rng.choice((0.0, 0.18, 0.3, 0.38))
        tip = (math.sin(math.radians(a)) * pet, -math.cos(math.radians(a)) * pet)
        parts.append(f'<path d="M0 0L{fmt(tip[0])} {fmt(tip[1])}" fill="none" stroke="currentColor" stroke-width="1.1"/>')
        parts.append(
            f'<path transform="translate({fmt(tip[0])} {fmt(tip[1])}) rotate({fmt(a)})" '
            f'd="{fan_leaf(r, spread=rng.uniform(50, 64), notch=notch, waves=rng.randint(5, 9))}"/>'
        )
    parts.append('<circle r="2"/>')
    return f'<symbol id="c{v}" overflow="visible">{"".join(parts)}</symbol>'


# --- the tree -----------------------------------------------------------------

def norm(a: float) -> float:
    """Angle in (-pi, pi]."""
    return math.atan2(math.sin(a), math.cos(a))


def clamp_up(a: float, droop: float = 0.12) -> float:
    """Keep a direction no more than `droop` radians below the horizontal."""
    a = norm(a)
    if 0 <= a <= math.pi / 2:
        return min(a, droop)
    if math.pi / 2 < a <= math.pi:
        return max(a, math.pi - droop)
    return a


def limb(rng: random.Random, start: Point, angle: float, length: float, w0: float, w1: float, bend: float, steps: int = 9) -> tuple[list[Point], list[float]]:
    pts = [start]
    a = angle
    for _ in range(steps):
        a += bend / steps + rng.gauss(0, 0.09)
        a = clamp_up(a)
        x, y = pts[-1]
        pts.append((x + math.cos(a) * length / steps, y + math.sin(a) * length / steps))
    spine = sample_curve(pts[::3] + [pts[-1]], per_segment=3)
    widths = [w0 + (w1 - w0) * (k / (len(spine) - 1)) for k in range(len(spine))]
    return spine, widths


def grow(rng: random.Random, tree: Tree, start: Point, angle: float, length: float, width: float, depth: int) -> None:
    # Long lateral limbs bend back toward the horizontal at their ends.
    up = -math.pi / 2
    angle = clamp_up(angle)
    bend = (norm(angle) - up) * 0.2 if depth > 0 else rng.gauss(0, 0.1)
    w1 = max(1.2, width * 0.45)
    spine, widths = limb(rng, start, angle, length, width, w1, bend)
    tree.branches.append(Branch(spine, widths, depth))

    # Short shoots with leaf clusters along the outer twigs.
    if depth >= 1:
        k = 2 if depth >= 2 else int(len(spine) * 0.45)
        while k < len(spine):
            p = spine[k]
            a = heading(spine[k - 1], spine[k])
            side = rng.choice((-1, 1))
            ca = math.degrees(a) + 90 + side * rng.uniform(10, 50) * 0.6
            # Clusters stand upright-ish, whatever the twig's direction.
            ca = ca * 0.35
            tree.clusters.append((p, ca, rng.uniform(1.45, 1.8)))
            k += rng.randint(4, 6)
        tree.clusters.append((spine[-1], math.degrees(heading(spine[-2], spine[-1])) * 0.35 + 30, rng.uniform(1.6, 2.0)))
    if depth >= 3:
        return

    # Laterals, alternating sides, ascending at about 45 degrees.
    n = (4, 4, 3)[depth]
    side = rng.choice((-1, 1))
    for i in range(n):
        t = 0.3 + 0.65 * (i + rng.uniform(0.1, 0.9)) / n
        k = min(len(spine) - 2, int(t * (len(spine) - 1)))
        p = spine[k]
        a = heading(spine[k - 1], spine[k + 1])
        off = math.radians(rng.uniform(38, 58)) * side
        # Lean laterals toward the horizontal low down, more upright high up.
        child_angle = a + off
        child_len = length * (0.62 - 0.32 * t) * rng.uniform(0.85, 1.15)
        grow(rng, tree, p, child_angle, child_len, widths[k] * 0.55, depth + 1)
        side = -side


def build_tree(seed: int = SEED) -> Tree:
    rng = random.Random(seed)
    tree = Tree()

    # Trunk: leaning, gently sinuous, flared at the root.
    ctrl = [(380, GROUND_Y + 6), (392, 900), (418, 800), (420, 700), (402, 600), (412, 500), (440, 400), (448, 300), (440, 200), (452, 120)]
    spine = sample_curve(ctrl, per_segment=6)
    n = len(spine)
    widths = []
    for i in range(n):
        t = i / (n - 1)
        w = 70 * (1 - t) ** 0.8 + 6
        w *= 1 + max(0.0, 0.1 - t) / 0.1 * 0.9  # root flare
        widths.append(w)
    tree.branches.append(Branch(spine, widths, 0))

    # Primary limbs from the trunk, alternating sides; the crown leans right.
    limbs = [
        (0.30, -1, 198, 380), (0.37, 1, 338, 500), (0.47, -1, 212, 400),
        (0.56, 1, 328, 430), (0.65, -1, 225, 320), (0.73, 1, 315, 330),
        (0.81, -1, 240, 240), (0.9, 1, 300, 170),
    ]
    for t, side, deg, length in limbs:
        k = int(t * (n - 1))
        p = spine[k]
        grow(rng, tree, p, math.radians(deg + rng.uniform(-6, 6)), length * rng.uniform(0.9, 1.1), widths[k] * 0.5, 1)
    # The leader continues as twigs at the top.
    grow(rng, tree, spine[-1], math.radians(-84), 90, 7, 2)

    ground(rng, tree)
    return tree


def ground(rng: random.Random, tree: Tree) -> None:
    """A low mound with flaring roots, stones and grass tufts."""
    mound = [(150, GROUND_Y + 14), (250, GROUND_Y + 2), (330, GROUND_Y - 8), (420, GROUND_Y - 10),
             (520, GROUND_Y - 2), (640, GROUND_Y + 10), (700, GROUND_Y + 18), (150, GROUND_Y + 18)]
    tree.ground.append(catmull_rom(mound, closed=True))
    # Roots: buttresses curving out of the trunk and down into the soil.
    for dx, reach, h in ((-1, 120, 60), (-1, 70, 40), (1, 135, 55), (1, 85, 35)):
        top = (383 + dx * 16, GROUND_Y - h)
        mid = (383 + dx * (16 + reach * 0.45), GROUND_Y - h * 0.25)
        end = (383 + dx * (16 + reach), GROUND_Y + 6)
        spine = sample_curve([top, mid, end], per_segment=6)
        tree.ground.append(ribbon(spine, [30 * (1 - k / len(spine)) + 3 for k in range(len(spine))]))
    for cx, cy, rx, ry in ((560, GROUND_Y + 2, 24, 12), (250, GROUND_Y + 6, 18, 9), (640, GROUND_Y + 12, 12, 6)):
        blob = [(cx + math.cos(a) * rx * rng.uniform(0.9, 1.1), cy + math.sin(a) * ry * (0.7 if math.sin(a) < 0 else 1)) for a in (math.tau * k / 12 for k in range(12))]
        tree.ground.append(catmull_rom(blob, closed=True))
    for base, blades, h in (((205, GROUND_Y + 8), 16, 60), ((300, GROUND_Y - 2), 12, 46), ((520, GROUND_Y + 2), 14, 50), ((610, GROUND_Y + 10), 9, 34)):
        for _ in range(blades):
            a = -math.pi / 2 + max(-0.9, min(0.9, rng.gauss(0, 0.45)))
            hh = h * rng.uniform(0.5, 1.05)
            curve = rng.uniform(-0.5, 0.5)
            pts = [base]
            x, y = base
            for k in range(1, 6):
                aa = a + curve * (k / 5) ** 2
                x += math.cos(aa) * hh / 5
                y += math.sin(aa) * hh / 5
                pts.append((x, y))
            tree.ground.append(ribbon(pts, [2.6 * (1 - k / 5) + 0.2 for k in range(6)], round_tip=False))


def tree_bounds(tree: Tree) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for b in tree.branches:
        for (x, y), w in zip(b.spine, b.widths):
            xs += [x - w, x + w]
            ys += [y - w, y + w]
    for (x, y), _, s in tree.clusters:
        xs += [x - 30 * s, x + 30 * s]
        ys += [y - 30 * s, y + 10 * s]
    xs += [140, 710]
    ys += [GROUND_Y + 22]
    return min(xs), min(ys), max(xs), max(ys)


def draw(seed: int = SEED) -> str:
    tree = build_tree(seed)
    rng = random.Random(seed + 1)
    symbols = [cluster_symbol(rng, v) for v in range(5)]
    wood = [f'<path d="{ribbon(b.spine, b.widths)}"/>' for b in tree.branches]
    uses = [
        f'<use href="#c{rng.randrange(5)}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({s:.2f})"/>'
        for (x, y), a, s in tree.clusters
    ]
    x0, y0, x1, y1 = tree_bounds(tree)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x0)} {fmt(y0)} {fmt(x1 - x0)} {fmt(y1 - y0)}" fill="currentColor">',
            "<!-- Ginkgo (Ginkgo biloba) silhouette. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/ginkgo/art/silhouette.py, seed {seed}. -->",
            "<defs>",
            *symbols,
            "</defs>",
            *wood,
            *[f'<path d="{g}"/>' for g in tree.ground],
            *uses,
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
