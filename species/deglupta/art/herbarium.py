#!/usr/bin/env python3
"""Draw the rainbow eucalyptus (Eucalyptus deglupta) herbarium plate as an original SVG.

An engraving-style plate: the same tree as the silhouette (same seed) on the
left, and detail studies on the right. Deterministic.

Studies follow the World Agroforestry factsheet (Orwa et al. 2009): smooth
bark shedding in strips, freshly exposed bark green; a four-sided, winged
twig with opposite leaves held near horizontal; an ovate, pointed leaf with
fine side veins meeting a vein inside the margin, as in eucalypts; umbels of
flowers whose buds are capped by an operculum and whose many white stamens
spread when it falls; a small capsule with three or four protruding valves;
minute seeds with a small wing. A vignette shows the tree as a river pioneer:
a young stand on fresh silt beside a flooding river, older forest behind.

Colour: one ink (`currentColor`) and the class `paper`, except the bark, whose
patches use classes `bark0`..`bark5` filled from the palette's
`[dark.art] bark` list.

Usage: uv run python species/deglupta/art/herbarium.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arboretum.artwork.draw import (  # noqa: E402
    Point,
    catmull_rom,
    fmt,
    frame,
    lines,
    normals,
    path,
    ribbon,
    rot,
    sample_curve,
    text,
)
from silhouette import BARK_DEFAULTS, GROUND_Y, SEED, bark_patches, build_tree, fern, leaf_shape, tree_bounds  # noqa: E402

W, H = 1600, 900
PAPER_DEFAULT = "#282632"


# --- the engraved tree (tree units) -------------------------------------------

def engraved_leaf_symbols(rng: random.Random, stroke: float) -> list[str]:
    out = []
    for v in range(4):
        parts = []
        length = rng.uniform(40, 50)
        parts.append(f'<path d="M0 0L{fmt(length)} 0" fill="none" stroke="currentColor" stroke-width="{stroke * 1.4:.2f}"/>')
        leaves = []
        for k in range(rng.randint(2, 3)):
            x = length * (0.3 + 0.6 * k / 3)
            for s in (-1, 1):
                leaves.append((x, s * rng.uniform(40, 70), rng.uniform(34, 44), rng.uniform(12, 15), 0.18 * s))
        for a in (-22, 18):
            leaves.append((length, a + rng.uniform(-6, 6), rng.uniform(34, 42), 12.5, 0.15 if a > 0 else -0.15))
        for x, a, L, wd, droop in leaves:
            mid = [(L * t, droop * t * t * L) for t in (0.05, 0.5, 0.85)]
            parts.append(
                f'<g transform="translate({fmt(x)} 0) rotate({fmt(a)})">'
                f'<path class="paper" d="{leaf_shape(L, wd, droop)}" stroke="currentColor" stroke-width="{stroke:.2f}"/>'
                f'{lines([mid], stroke * 0.6)}</g>'
            )
        out.append(f'<symbol id="e{v}" overflow="visible">{"".join(parts)}</symbol>')
    return out


def engraved_tree(rng: random.Random, scale: float) -> tuple[list[str], list[str], list[str]]:
    """Returns (defs, wood and bark, leaf uses)."""
    tree = build_tree(SEED)
    unit = 1 / scale
    stems = tree.branches + tree.buttresses
    shapes = [ribbon(b.spine, b.widths) for b in stems]
    defs: list[str] = []
    out = [
        f'<path d="{"".join(shapes)}" fill="none" stroke="currentColor" stroke-width="{1.8 * unit:.2f}"/>',
        f'<path class="paper" d="{"".join(shapes)}"/>',
    ]
    # Coloured bark on the trunk, buttresses and heavy limbs; the twigs stay engraved.
    bark_rng = random.Random(SEED + 2)
    bearing = [tree.branches[0]] + [b for b in tree.branches[1:] if b.depth == 1 and max(b.widths) > 14] + tree.buttresses
    for i, stem in enumerate(bearing):
        cid = f"tw{i}"
        defs.append(f'<clipPath id="{cid}"><path d="{ribbon(stem.spine, stem.widths)}"/></clipPath>')
        flip = stem in tree.buttresses
        patches = bark_patches(bark_rng, stem.spine[::-1] if flip else stem.spine, stem.widths[::-1] if flip else stem.widths, 1.0 if i == 0 else 1.4)
        out.append(
            f'<g clip-path="url(#{cid})">'
            + "".join(f'<path class="bark{c}" d="{d}" stroke="currentColor" stroke-width="{0.5 * unit:.2f}"/>' for c, d in patches)
            + "</g>"
        )
    # Engraved shading on the twigs, and a contour line down the shaded side of the trunk.
    hatch = []
    for b in tree.branches:
        if b in bearing or max(b.widths) < 4:
            continue
        ns = normals(b.spine)
        hatch.append([(p[0] + n[0] * w * 0.25, p[1] + n[1] * w * 0.25) for p, n, w in zip(b.spine[1:-1], ns[1:-1], b.widths[1:-1])])
    out.append(lines(hatch, 0.5 * unit))
    out.append(f'<path d="{"".join(shapes[:1])}" fill="none" stroke="currentColor" stroke-width="{1.2 * unit:.2f}"/>')
    uses = [
        f'<use href="#e{rng.randrange(4)}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({s:.2f})"/>'
        for (x, y), a, s in tree.clusters
    ]
    ferns = [f'<g class="paper" stroke="currentColor" stroke-width="{0.6 * unit:.2f}">{fern(b, a, ln, sd)}</g>' for b, a, ln, sd in tree.ferns]
    ground = [lines([[(150 + k * 23, GROUND_Y + 8 + 4 * math.sin(k * 0.8)) for k in range(31)]], unit)]
    for _ in range(140):
        x, y = rng.uniform(170, 830), rng.uniform(GROUND_Y + 12, GROUND_Y + 40)
        ground.append(lines([[(x, y), (x + 1.4, y)]], unit))
    return defs, ferns + out + ground, uses


# --- studies (plate units) ----------------------------------------------------

def study_bark(rng: random.Random, x0: float, y0: float, w: float, h: float) -> list[str]:
    """I. A section of trunk: coloured patches, and strips of old bark curling away."""
    out: list[str] = []
    slab = [(x0, y0 + 8), (x0 + w * 0.5, y0 - 4), (x0 + w, y0 + 6), (x0 + w + 3, y0 + h * 0.5), (x0 + w, y0 + h - 6),
            (x0 + w * 0.5, y0 + h + 6), (x0, y0 + h - 4), (x0 - 3, y0 + h * 0.5)]
    d = catmull_rom(slab, closed=True)
    defs = [f'<clipPath id="bs"><path d="{d}"/></clipPath>']
    out.append(path(d, cls="paper", sw=1.2))
    spine = [(x0 + w / 2, y0 + h + 10 - (h + 20) * t) for t in (k / 20 for k in range(21))]
    patches = bark_patches(rng, spine, [w * 1.05] * len(spine), density=0.9)
    out.append('<g clip-path="url(#bs)">' + "".join(f'<path class="bark{c}" d="{d2}" stroke="currentColor" stroke-width="0.6"/>' for c, d2 in patches) + "</g>")
    # Fine longitudinal grain over everything.
    grain = []
    x = x0 + 5
    while x < x0 + w - 3:
        y = y0 + rng.uniform(0, 30)
        while y < y0 + h - 10:
            run = rng.uniform(20, 60)
            grain.append([(x, y), (x + rng.uniform(-1.5, 1.5), y + run)])
            y += run + rng.uniform(10, 40)
        x += rng.uniform(7, 12)
    out.append(f'<g clip-path="url(#bs)">{lines(grain, 0.35)}</g>')
    out.append(path(d, sw=1.2))
    # Strips of old bark lifting from the top edge and curling outward.
    for sx, wd, side, lift in ((x0 + w * 0.14, 18, -1, 0.7), (x0 + w * 0.66, 20, 1, 0.55)):
        left, right = [], []
        for k in range(11):
            t = k / 10  # 0 attached, 1 the free end
            yy = y0 + 60 - 64 * t
            off = side * 40 * lift * t ** 2.2
            ww = wd * (1 - 0.4 * t)
            left.append((sx + off, yy))
            right.append((sx + off + ww, yy))
        out.append(path(catmull_rom(left + right[::-1], closed=True), cls="bark5" if side < 0 else "bark4", sw=0.9))
        tip = left[-1] if side < 0 else right[-1]
        out.append(lines([[(tip[0] + side * (math.cos(a) * (8 - a) - 8), tip[1] + 6 - math.sin(a) * (8 - a)) for a in (m * 0.5 for m in range(13))]], 0.9))
        out.append(lines([[(sx - 2, y0 + 62), (sx + wd / 2, y0 + 65), (sx + wd + 2, y0 + 62)]], 0.8))
    return defs + out


def winged_twig(points: list[Point], w: float, sw: float = 1.0) -> tuple[list[str], list[Point]]:
    """A four-sided twig: a stem with two thin wings showing along its edges."""
    spine = sample_curve(points, per_segment=8)
    ns = normals(spine)
    out = [path(ribbon(spine, [w] * len(spine)), cls="paper", sw=sw)]
    wings = []
    for s in (-1, 1):
        wings.append([(p[0] + n[0] * s * (w / 2 + 2.2), p[1] + n[1] * s * (w / 2 + 2.2)) for p, n in zip(spine[1:-1], ns[1:-1])])
    out.append(lines(wings, 0.6))
    out.append(lines([[(p[0] + n[0] * w * 0.2, p[1] + n[1] * w * 0.2) for p, n in zip(spine[1:-1], ns[1:-1])]], 0.45))
    return out, spine


def study_leaf(x: float, y: float, angle: float, length: float, width: float, *, droop: float = 0.1, sw: float = 1.0, veins: int = 12, petiole: float = 0.12) -> list[str]:
    """A pointed ovate leaf with fine side veins and a vein just inside the margin."""
    spine = [(length * t, droop * t * t * length) for t in (k / 20 for k in range(21))]
    widths = [width * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.75 * (1 - t) ** 0.35 + 0.2 for t in (k / 20 for k in range(21))]
    ns = normals(spine)
    outline = ribbon(spine, widths, round_tip=False)
    side_veins, margin_veins = [], []
    for s in (-1, 1):
        inner = [(p[0] + n[0] * s * wd * 0.42, p[1] + n[1] * s * wd * 0.42) for p, n, wd in zip(spine[1:-1], ns[1:-1], widths[1:-1])]
        margin_veins.append(inner)
        for k in range(veins):
            t = 0.08 + 0.84 * k / veins
            i = int(t * 20)
            p, n, wd = spine[i], ns[i], widths[i]
            j = min(19, i + 2)
            q, m, wq = spine[j], ns[j], widths[j]
            side_veins.append([p, (q[0] + m[0] * s * wq * 0.42, q[1] + m[1] * s * wq * 0.42)])
    plen = length * petiole
    pet = [(-plen, 0), (0, 0)]
    g = [
        lines([pet], sw * 1.6),
        path(outline, cls="paper", sw=sw),
        lines([spine[:-1]], sw * 0.8),
        lines(side_veins, sw * 0.35),
        lines(margin_veins, sw * 0.35),
    ]
    return [f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(angle)}) translate({fmt(plen)} 0)">{"".join(g)}</g>']


def study_branch(rng: random.Random) -> list[str]:
    """II. A leafy shoot: a winged twig with opposite pairs of leaves held near horizontal."""
    out, spine = winged_twig([(880, 370), (980, 300), (1080, 240), (1190, 190), (1300, 160)], 9)
    for frac, ln, wd in ((0.18, 120, 46), (0.42, 128, 50), (0.66, 112, 44), (0.88, 92, 36)):
        i = int(frac * (len(spine) - 1))
        p = spine[i]
        a = math.degrees(math.atan2(spine[i + 1][1] - p[1], spine[i + 1][0] - p[0]))
        # Opposite pair: one leaf each side, dipping toward the horizontal.
        out += study_leaf(p[0], p[1], a - 58 + rng.uniform(-6, 6), ln, wd, droop=0.06, sw=0.9, veins=10)
        out += study_leaf(p[0], p[1], a + 52 + rng.uniform(-6, 6), ln * 0.95, wd * 0.95, droop=-0.08, sw=0.9, veins=10)
    tip = spine[-1]
    out += study_leaf(tip[0], tip[1], -30, 74, 26, droop=0.05, sw=0.85, veins=7)
    out += study_leaf(tip[0], tip[1], 10, 66, 22, droop=-0.06, sw=0.85, veins=7)
    return out


def opercular_bud(c: Point, r: float, angle: float, sw: float, *, lifting: bool = False) -> list[str]:
    """A bud: a cup (the hypanthium) capped by a hemispherical lid with a small point."""
    a = math.radians(angle)
    out = []
    cup = []
    for k in range(13):
        t = k / 12
        x = -r + 2 * r * t
        cup.append((x, r * 0.15 + r * 0.95 * (1 - (x / r) ** 2) ** 0.7))
    cup = [(-r, -r * 0.05)] + cup + [(r, -r * 0.05)]
    lid_off = -r * 0.55 if lifting else 0.0
    lid = [(r * math.cos(t), lid_off - r * 0.9 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))]
    lid.insert(8, (0, lid_off - r * 1.25))
    def place(pts: list[Point]) -> list[Point]:
        return [(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
    out.append(path(catmull_rom(place(cup), closed=True), cls="paper", sw=sw))
    if lifting:
        # Stamens unfolding from under the lifting lid.
        tips = [(r * 0.95 * math.cos(t), -r * 0.2 - r * 0.5 * math.sin(t)) for t in (math.pi * k / 10 for k in range(11))]
        out.append(lines([[place([(x * 0.3, -r * 0.05)])[0], place([(x, y)])[0]] for x, y in tips], sw * 0.5))
    out.append(path(catmull_rom(place(lid), closed=True), cls="paper", sw=sw))
    out.append(lines([place([(-r * 0.6, lid_off - r * 0.3), (0, lid_off - r * 0.45), (r * 0.6, lid_off - r * 0.3)])], sw * 0.5))
    return out


def flower(c: Point, r: float, sw: float) -> list[str]:
    """An open flower seen from above: a shallow cup and a halo of many stamens."""
    out = []
    stamens, anthers = [], []
    for k in range(44):
        a = math.tau * k / 44 + (0.04 if k % 2 else 0)
        rr = r * (0.82 + 0.18 * ((k * 7) % 5) / 4)
        tip = (c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr)
        base = (c[0] + math.cos(a) * r * 0.3, c[1] + math.sin(a) * r * 0.3)
        stamens.append([base, tip])
        anthers.append(tip)
    out.append(lines(stamens, sw * 0.45))
    for x, y in anthers:
        out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(max(0.9, r * 0.05))}" fill="currentColor"/>')
    out.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r * 0.3)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>')
    out.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r * 0.08)}" fill="currentColor"/>')
    return out


def study_umbels(rng: random.Random, base: Point) -> list[str]:
    """IV. A panicle of umbels: stalked buds with their lids, and open flowers."""
    out = []
    axis = sample_curve([base, (base[0] + 40, base[1] - 70), (base[0] + 70, base[1] - 150)], per_segment=6)
    stalks: list[list[Point]] = [axis]
    buds, flowers = [], []
    for k, (frac, side) in enumerate(((0.35, -1), (0.6, 1), (0.95, -1))):
        p = axis[int(frac * (len(axis) - 1))]
        hub = (p[0] + side * 34, p[1] - 22)
        stalks.append([p, hub])
        for m in range(5):
            a = math.radians(-90 + side * 15 + (m - 2) * 28)
            ln = rng.uniform(26, 34)
            q = (hub[0] + math.cos(a) * ln, hub[1] + math.sin(a) * ln)
            stalks.append([hub, q])
            if (k + m) % 3 == 0:
                flowers.append(q)
            else:
                buds.append((q, math.degrees(a) + 90))
    out.append(lines(stalks[:1], 1.6))
    out.append(lines(stalks[1:], 0.9))
    for q, ang in buds:
        out += opercular_bud(q, 8, ang, 0.8)
    for q in flowers:
        out += flower(q, 24, 0.9)
    return out


def capsule(c: Point, r: float, sw: float) -> list[str]:
    """V. The fruit: a small hemispherical cup with three or four valves standing out of it."""
    out = []
    cup = [(c[0] + r * math.cos(t), c[1] + r * 0.9 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))]
    cup = [(c[0] - r, c[1] - r * 0.05)] + cup + [(c[0] + r, c[1] - r * 0.05)]
    out.append(lines([[(c[0], c[1] + r * 0.9), (c[0] + 2, c[1] + r * 1.9)]], sw * 1.4))
    out.append(path(catmull_rom(cup, closed=True), cls="paper", sw=sw))
    out.append(f'<ellipse cx="{fmt(c[0])}" cy="{fmt(c[1] - r * 0.05)}" rx="{fmt(r)}" ry="{fmt(r * 0.28)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>')
    for a in (-55, 0, 55):
        tip = (c[0] + math.sin(math.radians(a)) * r * 0.62, c[1] - r * 0.05 - math.cos(math.radians(a)) * r * 0.62)
        wing = [(c[0] + math.sin(math.radians(a - 28)) * r * 0.25, c[1] - r * 0.05 - math.cos(math.radians(a - 28)) * r * 0.12), tip,
                (c[0] + math.sin(math.radians(a + 28)) * r * 0.25, c[1] - r * 0.05 - math.cos(math.radians(a + 28)) * r * 0.12)]
        out.append(path("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in wing) + "Z", cls="paper", sw=sw))
    # Shading strokes on the cup.
    out.append(lines([[(c[0] + r * 0.3 + k * 4, c[1] + r * 0.2), (c[0] + r * 0.2 + k * 4, c[1] + r * 0.7)] for k in range(4)], sw * 0.4))
    return out


def seed(c: Point, size: float, angle: float, sw: float) -> list[str]:
    """A minute, flattened seed with a small wing at one end."""
    body = [(-size * 0.5, 0), (-size * 0.2, -size * 0.32), (size * 0.25, -size * 0.25), (size * 0.75, -size * 0.12),
            (size * 0.85, size * 0.05), (size * 0.3, size * 0.25), (-size * 0.25, size * 0.28)]
    body = [rot(p, math.radians(angle)) for p in body]
    body = [(c[0] + x, c[1] + y) for x, y in body]
    return [path(catmull_rom(body, closed=True), cls="paper", sw=sw),
            lines([[body[0], ((body[0][0] + body[3][0]) / 2, (body[0][1] + body[3][1]) / 2)]], sw * 0.5)]


def river_vignette(rng: random.Random, x0: float, base_y: float, width: float, height: float) -> list[str]:
    """A young stand on new silt beside a flooding river, with older forest behind.

    Unlabelled. Floodwater on the left; a fresh, bare bank of silt; a dense,
    even-aged stand of tall straight young trees on it; and the rounded crowns
    of the older forest on higher ground behind.
    """
    out: list[str] = []
    marks: list[list[Point]] = []
    # Older forest behind: a row of rounded, billowing crowns.
    bumps = []
    x = x0 + width * 0.32
    while x < x0 + width:
        r = rng.uniform(10, 18)
        bumps.append((x, base_y - height * 0.72 - rng.uniform(0, 10), r))
        x += r * 1.4
    canopy = f"M{fmt(x0 + width * 0.3)} {fmt(base_y - height * 0.45)}"
    for bx, by, r in bumps:
        canopy += f"Q{fmt(bx - r)} {fmt(by - r * 1.2)} {fmt(bx + r * 0.4)} {fmt(by)}"
    out.append(path(canopy, sw=0.6))
    for _ in range(60):
        bx = rng.uniform(x0 + width * 0.34, x0 + width - 4)
        by = rng.uniform(base_y - height * 0.66, base_y - height * 0.47)
        marks.append([(bx, by), (bx + 2.5, by + 1.5)])
    # The bank: a low wedge of fresh silt.
    bank = [(x0 + width * 0.18, base_y), (x0 + width * 0.32, base_y - height * 0.2), (x0 + width, base_y - height * 0.26), (x0 + width, base_y)]
    out.append(path("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in bank) + "Z", cls="paper", sw=0.7))
    for _ in range(90):
        bx = rng.uniform(x0 + width * 0.3, x0 + width - 3)
        by = rng.uniform(base_y - height * 0.18, base_y - 2)
        marks.append([(bx, by), (bx + 1.1, by)])
    # The young stand: straight, slender trunks of one age, with small high crowns.
    for k in range(13):
        tx = x0 + width * (0.36 + 0.046 * k) + rng.uniform(-3, 3)
        ground = base_y - height * (0.2 + 0.06 * (tx - x0 - width * 0.32) / (width * 0.68))
        th = height * rng.uniform(0.55, 0.7)
        out.append(lines([[(tx, ground), (tx + rng.uniform(-0.6, 0.6), ground - th)]], 1.1))
        top = ground - th
        for tier in range(3):
            ty = top + tier * 7
            spread = 5 + tier * 2.2
            out.append(lines([[(tx - spread, ty + 3), (tx, ty), (tx + spread, ty + 3)]], 0.9))
    # The river in flood: level strokes, broken by ripples, lapping at the bank.
    for k in range(7):
        y = base_y - 2 - k * 4.2
        xa = x0 + rng.uniform(0, 8)
        xb = x0 + width * (0.18 + 0.13 * (k / 6)) - rng.uniform(0, 6)
        x = xa
        while x < xb:
            run = rng.uniform(10, 26)
            marks.append([(x, y), (x + run / 2, y - 0.8), (min(xb, x + run), y)])
            x += run + rng.uniform(3, 7)
    # A seed-laden drift line where the flood left silt.
    for _ in range(20):
        bx = rng.uniform(x0 + width * 0.2, x0 + width * 0.34)
        by = base_y - (bx - x0 - width * 0.18) / (width * 0.14) * height * 0.2 + rng.uniform(-1, 2)
        marks.append([(bx, by), (bx + 0.9, by + 0.4)])
    out.append(lines(marks, 0.5))
    return out


def species_data() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parent.parent / "species.toml", "rb") as f:
        return tomllib.load(f)


# --- composition --------------------------------------------------------------

def draw() -> str:
    rng = random.Random(SEED + 7)

    x0, y0, x1, y1 = tree_bounds(build_tree(SEED))
    box = (40, 40, 660, 815)
    scale = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    tx = box[0] - x0 * scale + ((box[2] - box[0]) - (x1 - x0) * scale) / 2
    ty = box[3] - y1 * scale
    leaf_defs = engraved_leaf_symbols(rng, stroke=0.5 / scale)
    tree_defs, tree, leaves = engraved_tree(rng, scale)

    studies: list[str] = []
    studies += study_bark(rng, 692, 350, 112, 420)  # I
    studies += study_branch(rng)  # II
    studies += study_leaf(1490, 500, -94, 380, 124, droop=0.04, sw=1.1, veins=20, petiole=0.08)  # III
    studies += study_umbels(rng, (920, 720))  # IV
    studies.append(lines([[(1150, 520), (1148, 568)]], 1.2))
    studies += opercular_bud((1150, 500), 30, 0, 1.1, lifting=True)  # V
    studies += capsule((1265, 505), 32, 1.1)  # VI
    for sx, sy, a in ((1205, 620, -20), (1250, 640, 35), (1300, 615, 160)):
        studies += seed((sx, sy), 22, a, 0.9)  # VII
    vignette = river_vignette(rng, 1110, 830, 360, 110)

    sp = species_data()
    plate_fact = next((f["plate"] for f in sp.get("fact", []) if f.get("plate")), "")
    cx = (box[0] + box[2]) / 2 + 20
    caption = [
        text(cx, 850, sp["scientific_name"], 21, italic=True),
        text(cx, 869, " · ".join(v for v in (sp.get("authority", ""), sp["family"].upper(), plate_fact) if v), 10.5, spacing=1.6),
    ]

    parts = studies + vignette
    defs = [d for d in parts if d.startswith("<clipPath")]
    body = [s for s in parts if not s.startswith("<clipPath")]
    style = f".paper{{fill:{PAPER_DEFAULT}}}" + "".join(f".bark{i}{{fill:{c}}}" for i, c in enumerate(BARK_DEFAULTS))

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round">',
            "<!-- Rainbow eucalyptus (Eucalyptus deglupta) herbarium plate. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/deglupta/art/herbarium.py, seed {SEED}. -->",
            f"<style>{style}</style>",
            "<defs>",
            *leaf_defs,
            *tree_defs,
            *defs,
            "</defs>",
            f'<rect class="paper" width="{W}" height="{H}"/>',
            *frame(W, H),
            f'<g transform="translate({fmt(tx)} {fmt(ty)}) scale({scale:.4f})">',
            *tree,
            *leaves,
            "</g>",
            *body,
            *caption,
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
