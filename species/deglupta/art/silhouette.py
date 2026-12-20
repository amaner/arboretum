#!/usr/bin/env python3
"""Draw the rainbow eucalyptus (Eucalyptus deglupta) silhouette as an original SVG.

Deterministic: the same seed and parameters always produce the same file.

Morphology (species.toml): a very tall tree whose straight, clear trunk makes
up half or more of its height, flaring into buttresses at the foot; a few
heavy limbs high on the trunk open into a spreading crown of pointed leaves
held almost horizontally. Ferns at the foot.

Colour: the tree is one ink (`currentColor`), except its bark. The bark sheds
in patches, so the trunk, buttresses and larger limbs carry long, overlapping,
flame-shaped patches of classes `bark0`..`bark5`, from freshly exposed to
mature. The composer fills those from the palette's `[dark.art] bark` list;
the defaults in the <style> element are only for previewing the file alone.

Usage: uv run python species/deglupta/art/silhouette.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field

from arboretum.artwork.draw import Point, catmull_rom, fmt, heading, normals, ribbon, sample_curve

SEED = 20261222
GROUND_Y = 1000.0
BARK_DEFAULTS = ["#A9D6BA", "#85BA9B", "#83B2C7", "#B09AC7", "#D2A071", "#BC7885"]


@dataclass
class Branch:
    spine: list[Point]
    widths: list[float]
    depth: int


@dataclass
class Tree:
    branches: list[Branch] = field(default_factory=list)
    buttresses: list[Branch] = field(default_factory=list)
    clusters: list[tuple[Point, float, float]] = field(default_factory=list)  # position, angle (deg), scale
    ferns: list[tuple[Point, float, float, int]] = field(default_factory=list)  # base, angle (deg), length, side


# --- the tree -----------------------------------------------------------------

def clamp_up(a: float, droop: float = 0.15) -> float:
    """Keep a direction no more than `droop` radians below the horizontal."""
    a = math.atan2(math.sin(a), math.cos(a))
    if 0 <= a <= math.pi / 2:
        return min(a, droop)
    if math.pi / 2 < a <= math.pi:
        return max(a, math.pi - droop)
    return a


def limb(rng: random.Random, start: Point, angle: float, length: float, w0: float, w1: float, bend: float, steps: int = 9, wobble: float = 0.06) -> tuple[list[Point], list[float]]:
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
    # Limbs rise, then lean out toward the horizontal as they spread.
    up = -math.pi / 2
    angle = clamp_up(angle)
    lean = math.atan2(math.sin(angle - up), math.cos(angle - up))
    bend = lean * 0.35
    spine, widths = limb(rng, start, angle, length, width, max(1.4, width * 0.5), bend)
    tree.branches.append(Branch(spine, widths, depth))
    if depth >= 2:
        # Leafy twigs: clusters along the outer half and at the tip.
        k = len(spine) // 2
        while k < len(spine) - 1:
            a = math.degrees(heading(spine[k - 1], spine[k]))
            tree.clusters.append((spine[k], a, rng.uniform(1.0, 1.3)))
            k += rng.randint(3, 4)
        tree.clusters.append((spine[-1], math.degrees(heading(spine[-2], spine[-1])), rng.uniform(1.2, 1.5)))
    if depth >= 3:
        return
    n = (3, 3, 3)[depth]
    for i in range(n):
        t = 0.45 + 0.5 * (i + rng.uniform(0.15, 0.85)) / n
        k = min(len(spine) - 2, int(t * (len(spine) - 1)))
        side = -1 if i % 2 else 1
        a = heading(spine[k - 1], spine[k + 1]) + side * math.radians(rng.uniform(28, 48))
        grow(rng, tree, spine[k], a, length * rng.uniform(0.5, 0.68), widths[k] * 0.62, depth + 1)


def build_tree(seed: int = SEED) -> Tree:
    rng = random.Random(seed)
    tree = Tree()

    # The bole: straight and clear for more than half the height, barely tapering.
    top_y = 420.0
    ctrl = [(500, GROUND_Y + 6), (502, 860), (498, 720), (503, 580), (506, top_y), (510, 300)]
    spine = sample_curve(ctrl, per_segment=8)
    widths = []
    for i, (_, y) in enumerate(spine):
        t = (GROUND_Y - y) / (GROUND_Y - 300)
        w = 108 - 40 * t
        w *= 1 + max(0.0, 0.14 - t) / 0.14 * 0.7  # flare into the buttresses
        widths.append(w)
    tree.branches.append(Branch(spine, widths, 0))

    # Buttresses: thin fins sweeping out from the foot.
    for dx, reach, h in ((-1, 150, 95), (-1, 85, 60), (1, 165, 105), (1, 95, 70), (-1, 40, 120), (1, 45, 125)):
        top = (500 + dx * 18, GROUND_Y - h - 40)
        mid = (500 + dx * (40 + reach * 0.35), GROUND_Y - h * 0.3)
        end = (500 + dx * (40 + reach), GROUND_Y + 4)
        b = sample_curve([top, mid, end], per_segment=8)
        tree.buttresses.append(Branch(b, [38 * (1 - k / len(b)) ** 0.8 + 3 for k in range(len(b))], 0))

    # A few heavy limbs high on the trunk, opening into the crown.
    for frac, deg, length, w in ((0.0, -130, 350, 40), (0.15, -56, 380, 42), (0.45, -152, 310, 30), (0.62, -32, 330, 30), (0.85, -102, 270, 26), (1.0, -72, 240, 22)):
        y = top_y - frac * 110
        k = min(range(len(spine)), key=lambda i: abs(spine[i][1] - y))
        grow(rng, tree, spine[k], math.radians(deg + rng.uniform(-5, 5)), length * rng.uniform(0.92, 1.08), w, 1)

    # Ferns at the foot.
    for x, scale in ((310, 1.0), (385, 0.65), (660, 1.05), (720, 0.7), (240, 0.6), (790, 0.55)):
        count = rng.randint(4, 6)
        for k in range(count):
            a = -150 + 120 * (k + rng.uniform(0.2, 0.8)) / count
            tree.ferns.append(((x + rng.uniform(-6, 6), GROUND_Y + 2), a, 120 * scale * rng.uniform(0.8, 1.15), 1 if a > -90 else -1))
    return tree


# --- leaves and ferns ---------------------------------------------------------

def leaf_shape(length: float, width: float, droop: float) -> str:
    """Pointed ovate leaf from (0, 0) along +x, drooping at the tip."""
    spine = [(length * t, droop * t * t * length) for t in (k / 10 for k in range(11))]
    widths = [width * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.75 * (1 - t) ** 0.35 + 0.2 for t in (k / 10 for k in range(11))]
    return ribbon(spine, widths, round_tip=False)


def cluster_symbol(rng: random.Random, v: int) -> str:
    """A leafy twig: opposite pairs of broad, pointed leaves, held near horizontal and drooping."""
    parts = []
    length = rng.uniform(40, 50)
    parts.append(f'<path d="M0 0L{fmt(length)} 0" fill="none" stroke="currentColor" stroke-width="1.6"/>')
    pairs = rng.randint(2, 3)
    for k in range(pairs):
        x = length * (0.3 + 0.6 * k / pairs)
        for s in (-1, 1):
            a = s * rng.uniform(40, 70)
            L = rng.uniform(34, 44)
            parts.append(f'<path transform="translate({fmt(x)} 0) rotate({fmt(a)})" d="{leaf_shape(L, rng.uniform(12, 15), 0.18 * s)}"/>')
    for a in (-22, 18):
        parts.append(f'<path transform="translate({fmt(length)} 0) rotate({a + rng.uniform(-6, 6):.0f})" d="{leaf_shape(rng.uniform(34, 42), 12.5, 0.15 if a > 0 else -0.15)}"/>')
    return f'<symbol id="c{v}" overflow="visible">{"".join(parts)}</symbol>'


def fern(base: Point, angle: float, length: float, side: int) -> str:
    """A frond: an arching rachis with paired pinnae shrinking toward the tip."""
    a = math.radians(angle)
    pts = []
    for k in range(13):
        t = k / 12
        arch = math.radians(side * 30) * t * t
        pts.append((base[0] + math.cos(a + arch) * length * t, base[1] + math.sin(a + arch) * length * t))
    rachis = ribbon(pts, [2.4 * (1 - k / 12) + 0.4 for k in range(13)], round_tip=False)
    pinnae = []
    ns = normals(pts)
    for k in range(2, 12):
        t = k / 12
        L = length * 0.22 * (1 - t) ** 0.7 + 3
        for s in (-1, 1):
            n = ns[k]
            tip = (pts[k][0] + n[0] * s * L + (pts[k][0] - pts[k - 1][0]) * 0.8, pts[k][1] + n[1] * s * L + (pts[k][1] - pts[k - 1][1]) * 0.8)
            pinnae.append(ribbon([pts[k], ((pts[k][0] + tip[0]) / 2, (pts[k][1] + tip[1]) / 2), tip], [5.5, 4.2, 0.4], round_tip=False))
    return "".join(f'<path d="{d}"/>' for d in [rachis, *pinnae])


# --- bark ---------------------------------------------------------------------

def bark_patches(rng: random.Random, spine: list[Point], widths: list[float], density: float = 1.0) -> list[tuple[int, str]]:
    """Long, flame-shaped patches laid in overlapping lanes along a stem.

    Coordinates are (u, v): u across the stem from -1 to 1, v along it from 0
    (base) to 1 (top). Each patch is pointed at both ends, longer than wide,
    with ragged sides, so the pattern reads as bark shed in strips.
    """
    ns = normals(spine)
    n = len(spine)

    def world(u: float, v: float) -> Point:
        i = min(n - 2, max(0, int(v * (n - 1))))
        f = v * (n - 1) - i
        p = (spine[i][0] + (spine[i + 1][0] - spine[i][0]) * f, spine[i][1] + (spine[i + 1][1] - spine[i][1]) * f)
        w = widths[i] + (widths[i + 1] - widths[i]) * f
        nn = ns[i]
        return (p[0] + nn[0] * u * w / 2, p[1] + nn[1] * u * w / 2)

    length = sum(math.dist(spine[i], spine[i + 1]) for i in range(n - 1))
    mean_w = sum(widths) / n
    lanes = max(2, int(mean_w / 10 * density))
    out: list[tuple[int, str]] = []
    last = -1
    for lane in range(lanes):
        u0 = -1.15 + 2.3 * (lane + 0.5) / lanes
        v = rng.uniform(-0.05, 0.03)
        while v < 1.0:
            dv = rng.uniform(55, 140) / length
            du = 2.3 / lanes * rng.uniform(0.7, 1.4)
            uc = u0 + rng.uniform(-0.12, 0.12)
            lean = rng.uniform(-0.25, 0.25)
            pts = []
            steps = 7
            for k in range(steps + 1):  # one side up
                t = k / steps
                half = du / 2 * math.sin(math.pi * t) ** 0.7 * (1 + rng.uniform(-0.18, 0.18))
                pts.append((uc + lean * t - half, v + dv * t))
            for k in range(steps, -1, -1):  # the other side down
                t = k / steps
                half = du / 2 * math.sin(math.pi * t) ** 0.7 * (1 + rng.uniform(-0.18, 0.18))
                pts.append((uc + lean * t + half, v + dv * t))
            color = rng.randrange(len(BARK_DEFAULTS))
            if color == last:
                color = (color + rng.randint(1, len(BARK_DEFAULTS) - 1)) % len(BARK_DEFAULTS)
            last = color
            out.append((color, catmull_rom([world(u, min(1.0, max(0.0, vv))) for u, vv in pts], closed=True)))
            v += dv * rng.uniform(0.55, 0.85)
    # Fresh bark is what shows where older bark has peeled away: lay patches from
    # freshest (underneath) to most mature (on top), with some mixing.
    out.sort(key=lambda cp: cp[0] + rng.uniform(-1.6, 1.6))
    return out


def bark_layers(rng: random.Random, tree: Tree) -> tuple[list[str], list[str]]:
    """Clip paths for the bark-bearing wood, and the coloured patches within them."""
    defs, body = [], []
    stems = [tree.branches[0]] + [b for b in tree.branches[1:] if b.depth == 1 and max(b.widths) > 14] + tree.buttresses
    for i, stem in enumerate(stems):
        cid = f"w{i}"
        defs.append(f'<clipPath id="{cid}"><path d="{ribbon(stem.spine, stem.widths)}"/></clipPath>')
        density = 1.0 if stem is tree.branches[0] else 1.4
        patches = bark_patches(rng, stem.spine[::-1] if stem in tree.buttresses else stem.spine,
                               stem.widths[::-1] if stem in tree.buttresses else stem.widths, density)
        body.append(f'<g clip-path="url(#{cid})">' + "".join(f'<path class="bark{c}" d="{d}"/>' for c, d in patches) + "</g>")
    return defs, body


def tree_bounds(tree: Tree) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for b in tree.branches + tree.buttresses:
        for (x, y), w in zip(b.spine, b.widths):
            xs += [x - w, x + w]
            ys += [y - w, y + w]
    for (x, y), _, s in tree.clusters:
        xs += [x - 60 * s, x + 60 * s]
        ys += [y - 40 * s, y + 40 * s]
    xs += [150, 850]
    ys += [GROUND_Y + 10]
    return min(xs), min(ys), max(xs), max(ys)


def draw(seed: int = SEED) -> str:
    tree = build_tree(seed)
    rng = random.Random(seed + 1)
    symbols = [cluster_symbol(rng, v) for v in range(5)]
    wood = [f'<path d="{ribbon(b.spine, b.widths)}"/>' for b in tree.branches + tree.buttresses]
    clip_defs, bark = bark_layers(random.Random(seed + 2), tree)
    uses = [
        f'<use href="#c{rng.randrange(5)}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({s:.2f})"/>'
        for (x, y), a, s in tree.clusters
    ]
    ferns = [fern(b, a, ln, sd) for b, a, ln, sd in tree.ferns]
    style = "".join(f".bark{i}{{fill:{c}}}" for i, c in enumerate(BARK_DEFAULTS))
    x0, y0, x1, y1 = tree_bounds(tree)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x0)} {fmt(y0)} {fmt(x1 - x0)} {fmt(y1 - y0)}" fill="currentColor">',
            "<!-- Rainbow eucalyptus (Eucalyptus deglupta) silhouette. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/deglupta/art/silhouette.py, seed {seed}. -->",
            f"<style>{style}</style>",
            "<defs>",
            *symbols,
            *clip_defs,
            "</defs>",
            *ferns,
            *wood,
            *bark,
            *uses,
            f'<path d="M160 {fmt(GROUND_Y + 10)}Q500 {fmt(GROUND_Y - 14)} 840 {fmt(GROUND_Y + 10)}Z"/>',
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
