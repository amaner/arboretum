#!/usr/bin/env python3
"""Draw the Illawarra flame tree (Brachychiton acerifolius) silhouette as an original SVG.

Deterministic: the same seed and parameters always produce the same file.

Morphology (species.toml): a tall deciduous tree with a straight, smoothly
cylindrical trunk, slightly flared at the foot, and spreading limbs that divide
into many fine twigs. It flowers when leafless, so the crown is bare wood
hung with branched sprays of small scarlet bells, a few last leaves, and
blossoms fallen on the ground beneath.

Colour: the wood, ground and ferns are the artwork ink (`currentColor`); the
flowers, buds and fallen blossoms are shapes of class `accent`, which the
composer fills with the palette's accent. The default in the <style> element
is only for previewing the file alone.

Usage: uv run python species/illawarra/art/silhouette.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field

from arboretum.artwork.draw import Point, fmt, heading, normals, ribbon, sample_curve

SEED = 20261220
GROUND_Y = 1000.0
ACCENT_DEFAULT = "#B9383E"


@dataclass
class Branch:
    spine: list[Point]
    widths: list[float]
    depth: int


@dataclass
class Tree:
    branches: list[Branch] = field(default_factory=list)
    roots: list[Branch] = field(default_factory=list)
    sprays: list[tuple[Point, float, float]] = field(default_factory=list)  # position, angle (deg), scale
    leaves: list[tuple[Point, float, float]] = field(default_factory=list)
    ferns: list[tuple[Point, float, float, int]] = field(default_factory=list)  # base, angle (deg), length, side


# --- the tree -----------------------------------------------------------------

def clamp_up(a: float, droop: float = 0.2) -> float:
    """Keep a direction no more than `droop` radians below the horizontal."""
    a = math.atan2(math.sin(a), math.cos(a))
    if 0 <= a <= math.pi / 2:
        return min(a, droop)
    if math.pi / 2 < a <= math.pi:
        return max(a, math.pi - droop)
    return a


def limb(rng: random.Random, start: Point, angle: float, length: float, w0: float, w1: float, bend: float, steps: int = 9, wobble: float = 0.08) -> tuple[list[Point], list[float]]:
    pts = [start]
    a = angle
    for _ in range(steps):
        a = clamp_up(a + bend / steps + rng.gauss(0, wobble))
        x, y = pts[-1]
        pts.append((x + math.cos(a) * length / steps, y + math.sin(a) * length / steps))
    spine = sample_curve(pts[::3] + ([pts[-1]] if (len(pts) - 1) % 3 else []), per_segment=4)
    widths = [w0 + (w1 - w0) * (k / (len(spine) - 1)) ** 0.8 for k in range(len(spine))]
    return spine, widths


def grow(rng: random.Random, tree: Tree, start: Point, angle: float, length: float, width: float, depth: int) -> None:
    # Limbs rise, then lean outward as they spread into a broad, rounded crown.
    up = -math.pi / 2
    angle = clamp_up(angle)
    lean = math.atan2(math.sin(angle - up), math.cos(angle - up))
    spine, widths = limb(rng, start, angle, length, width, max(0.9, width * 0.45), lean * 0.3)
    tree.branches.append(Branch(spine, widths, depth))
    if depth >= 3:
        # Flowering twigs: sprays of bells along the outer part and at the tip.
        k = len(spine) // 3
        while k < len(spine) - 2:
            a = math.degrees(heading(spine[k - 1], spine[k]))
            tree.sprays.append((spine[k], a, rng.uniform(0.9, 1.1)))
            if rng.random() < 0.15:
                tree.leaves.append((spine[k], a + rng.choice((-1, 1)) * rng.uniform(40, 80), rng.uniform(0.8, 1.0)))
            k += rng.randint(3, 4)
        tree.sprays.append((spine[-1], math.degrees(heading(spine[-2], spine[-1])), rng.uniform(0.95, 1.2)))
        return
    n = (0, 3, 3)[depth]
    for i in range(n):
        t = 0.4 + 0.55 * (i + rng.uniform(0.15, 0.85)) / n
        k = min(len(spine) - 2, int(t * (len(spine) - 1)))
        side = -1 if i % 2 else 1
        a = heading(spine[k - 1], spine[k + 1]) + side * math.radians(rng.uniform(22, 44))
        grow(rng, tree, spine[k], a, length * rng.uniform(0.55, 0.72), widths[k] * 0.62, depth + 1)
    # The limb continues beyond its last fork as a flowering twig.
    grow(rng, tree, spine[-1], heading(spine[-2], spine[-1]) + rng.uniform(-0.2, 0.2), length * 0.5, widths[-1], 3)


def build_tree(seed: int = SEED) -> Tree:
    rng = random.Random(seed)
    tree = Tree()

    # The trunk: straight and smoothly cylindrical, a gentle flare at the foot.
    top_y = 540.0
    ctrl = [(500, GROUND_Y + 6), (501, 900), (497, 800), (502, 680), (505, top_y), (508, 450)]
    spine = sample_curve(ctrl, per_segment=8)
    widths = []
    for _, y in spine:
        t = (GROUND_Y - y) / (GROUND_Y - 450)
        w = 84 - 34 * t
        w *= 1 + max(0.0, 0.12 - t) / 0.12 * 0.75
        widths.append(w)
    tree.branches.append(Branch(spine, widths, 0))

    # Surface roots: short, low swellings spreading from the foot.
    for dx, reach in ((-1, 120), (-1, 60), (1, 130), (1, 70)):
        b = sample_curve([(500 + dx * 14, GROUND_Y - 30), (500 + dx * (30 + reach * 0.4), GROUND_Y - 6), (500 + dx * (30 + reach), GROUND_Y + 4)], per_segment=8)
        tree.roots.append(Branch(b, [26 * (1 - k / len(b)) ** 0.9 + 2 for k in range(len(b))], 0))

    # Spreading limbs from the upper trunk.
    for frac, deg, length, w in ((0.0, -150, 330, 26), (0.12, -32, 350, 27), (0.35, -128, 320, 22), (0.5, -56, 330, 22),
                                 (0.72, -104, 280, 18), (0.85, -76, 270, 17), (1.0, -168, 250, 14), (1.0, -14, 250, 14)):
        y = top_y - frac * 90
        k = min(range(len(spine)), key=lambda i: abs(spine[i][1] - y))
        grow(rng, tree, spine[k], math.radians(deg + rng.uniform(-5, 5)), length * rng.uniform(0.92, 1.08), w, 1)

    # Ferns at the foot.
    for x, scale in ((330, 0.9), (395, 0.6), (650, 0.95), (715, 0.6), (270, 0.55), (770, 0.5)):
        count = rng.randint(4, 6)
        for k in range(count):
            a = -150 + 120 * (k + rng.uniform(0.2, 0.8)) / count
            tree.ferns.append(((x + rng.uniform(-6, 6), GROUND_Y + 2), a, 95 * scale * rng.uniform(0.8, 1.15), 1 if a > -90 else -1))
    return tree


# --- flowers, leaves and ferns ------------------------------------------------

def bell(length: float, width: float) -> str:
    """A hanging bell from (0, 0) down along +y: a narrow top opening into five small lobes."""
    left, right = [], []
    for k in range(9):
        t = k / 8
        half = width / 2 * (0.32 + 0.68 * t ** 1.4)
        left.append((-half, length * t))
        right.append((half, length * t))
    mouth = []
    for k in range(5):  # five lobes across the mouth
        x0 = -width / 2 + width * k / 5
        mouth += [(x0 + width / 10, length + width * 0.1), (x0 + width / 5, length)]
    pts = left + mouth[:-1] + right[::-1]
    return "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts) + "Z"


def spray_symbol(rng: random.Random, v: int) -> str:
    """A branched spray (panicle): a short axis with side stalks, each hanging one to three bells or buds."""
    parts = []
    axis_len = rng.uniform(34, 44)
    droop = rng.uniform(4, 9)
    axis = [(axis_len * t, droop * t * t) for t in (k / 6 for k in range(7))]
    stalks = ["M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in axis)]
    flowers = []
    count = rng.randint(4, 6)
    for k in range(count):
        t = 0.2 + 0.8 * k / count
        x, y = axis_len * t, droop * t * t
        s = -1 if k % 2 else 1
        a = math.radians(90 + s * rng.uniform(15, 45))  # side stalks hang below the axis
        ln = rng.uniform(9, 15)
        hub = (x + math.cos(a) * ln, y + math.sin(a) * ln)
        stalks.append(f"M{fmt(x)} {fmt(y)}L{fmt(hub[0])} {fmt(hub[1])}")
        flowers.append((hub[0], hub[1], rng.random() < 0.3))
    flowers.append((axis[-1][0] + 2, axis[-1][1] + 2, False))
    parts.append(f'<path class="accent-line" d="{"".join(stalks)}" fill="none" stroke-width="1.1"/>')
    for x, y, bud in flowers:
        if bud:
            parts.append(f'<ellipse class="accent" cx="{fmt(x)}" cy="{fmt(y + 4)}" rx="2.6" ry="3.6"/>')
        else:
            parts.append(f'<path class="accent" transform="translate({fmt(x)} {fmt(y)})" d="{bell(rng.uniform(10, 13), rng.uniform(8, 10))}"/>')
    return f'<symbol id="s{v}" overflow="visible">{"".join(parts)}</symbol>'


def leaf_shape(size: float) -> str:
    """A long-stalked, shallowly three-lobed adult leaf from (0, 0) along +x."""
    stalk = size * 0.9
    pts = []
    for k in range(25):
        t = k / 24
        a = math.pi * (2 * t - 1)  # around the blade
        r = size * (0.55 + 0.18 * max(0.0, math.cos(3 * a)) ** 2)
        pts.append((stalk + size * 0.55 + math.cos(a) * r, math.sin(a) * r * 0.8))
    return f"M0 -0.6L{fmt(stalk)} -0.6" + "L" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts) + f"L{fmt(stalk)} 0.6L0 0.6Z"


def fern(base: Point, angle: float, length: float, side: int) -> str:
    """A frond: an arching rachis with paired pinnae shrinking toward the tip."""
    a = math.radians(angle)
    pts = []
    for k in range(13):
        t = k / 12
        arch = math.radians(side * 30) * t * t
        pts.append((base[0] + math.cos(a + arch) * length * t, base[1] + math.sin(a + arch) * length * t))
    rachis = ribbon(pts, [2.2 * (1 - k / 12) + 0.4 for k in range(13)], round_tip=False)
    pinnae = []
    ns = normals(pts)
    for k in range(2, 12):
        t = k / 12
        L = length * 0.2 * (1 - t) ** 0.7 + 3
        for s in (-1, 1):
            n = ns[k]
            tip = (pts[k][0] + n[0] * s * L + (pts[k][0] - pts[k - 1][0]) * 0.8, pts[k][1] + n[1] * s * L + (pts[k][1] - pts[k - 1][1]) * 0.8)
            pinnae.append(ribbon([pts[k], ((pts[k][0] + tip[0]) / 2, (pts[k][1] + tip[1]) / 2), tip], [4.6, 3.4, 0.4], round_tip=False))
    return "".join(f'<path d="{d}"/>' for d in [rachis, *pinnae])


def fallen_blossoms(rng: random.Random) -> list[str]:
    """Bells lying on the ground around the foot, mostly on their sides."""
    out = []
    for _ in range(34):
        x = rng.gauss(500, 140)
        if not 200 < x < 820:
            continue
        y = GROUND_Y + rng.uniform(-2, 9)
        a = rng.choice((-90, 90)) + rng.uniform(-35, 35)
        out.append(f'<path class="accent" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({rng.uniform(0.8, 1.05):.2f})" d="{bell(11, 9)}"/>')
    return out


def tree_bounds(tree: Tree) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for b in tree.branches + tree.roots:
        for (x, y), w in zip(b.spine, b.widths):
            xs += [x - w, x + w]
            ys += [y - w, y + w]
    for (x, y), _, s in tree.sprays:
        xs += [x - 50 * s, x + 50 * s]
        ys += [y - 40 * s, y + 50 * s]
    xs += [170, 830]
    ys += [GROUND_Y + 12]
    return min(xs), min(ys), max(xs), max(ys)


def spray_use(rng: random.Random, x: float, y: float, a: float, s: float, prefix: str = "s") -> str:
    """Place a spray on a twig: its axis points outward the way the twig grows
    (mirrored for twigs heading left), tilted only a little so the bells hang."""
    mirror = math.cos(math.radians(a)) < 0
    tilt = rng.uniform(-28, 22)
    flip = f"scale({-s:.2f} {s:.2f})" if mirror else f"scale({s:.2f})"
    return f'<use href="#{prefix}{rng.randrange(6)}" transform="translate({fmt(x)} {fmt(y)}) {flip} rotate({fmt(tilt)})"/>'


def draw(seed: int = SEED) -> str:
    tree = build_tree(seed)
    rng = random.Random(seed + 1)
    symbols = [spray_symbol(rng, v) for v in range(6)]
    wood = [f'<path d="{ribbon(b.spine, b.widths)}"/>' for b in tree.branches + tree.roots]
    sprays = [spray_use(rng, x, y, a, s) for (x, y), a, s in tree.sprays]
    leaves = [f'<path transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({s:.2f})" d="{leaf_shape(14)}"/>' for (x, y), a, s in tree.leaves]
    ferns = [fern(b, a, ln, sd) for b, a, ln, sd in tree.ferns]
    x0, y0, x1, y1 = tree_bounds(tree)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x0)} {fmt(y0)} {fmt(x1 - x0)} {fmt(y1 - y0)}" fill="currentColor">',
            "<!-- Illawarra flame tree (Brachychiton acerifolius) silhouette. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/illawarra/art/silhouette.py, seed {seed}. -->",
            f"<style>.accent{{fill:{ACCENT_DEFAULT}}}.accent-line{{stroke:{ACCENT_DEFAULT}}}</style>",
            "<defs>",
            *symbols,
            "</defs>",
            *ferns,
            *wood,
            *leaves,
            *sprays,
            f'<path d="M190 {fmt(GROUND_Y + 10)}Q500 {fmt(GROUND_Y - 12)} 810 {fmt(GROUND_Y + 10)}Z"/>',
            *fallen_blossoms(random.Random(seed + 3)),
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
