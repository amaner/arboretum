#!/usr/bin/env python3
"""Draw the Illawarra flame tree (Brachychiton acerifolius) herbarium plate as an original SVG.

An engraving-style plate: the same tree as the silhouette (same seed) on the
left, and detail studies on the right. Deterministic.

Studies follow the sources in species.toml: a flowering spray of hanging
bells, leafless (RFK); an adult leaf, shallowly three-lobed, and a juvenile
leaf, deeply five-lobed, each with the midrib and main veins radiating from
the base, on long stalks (PlantNET, RFK); a flower from the side, a
bell-shaped perianth tube, and end-on, star-shaped (RFK, Wikipedia); a closed
follicle, boat-shaped on a long stalk, and an open one split along one side
to show two rows of seeds among stiff hairs (PlantNET, Wikipedia). A
vignette follows one branch through the year: in leaf, leafless and in
flower (October to December, RFK), and in fruit (May to August, Wikipedia).

Colour: the artwork ink (`currentColor`) and the class `paper`, with the
flowers and buds in the accent (classes `accent` and `accent-line`).

Usage: uv run python species/illawarra/art/herbarium.py OUTPUT.svg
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
    sample_curve,
    text,
)
from silhouette import ACCENT_DEFAULT, GROUND_Y, SEED, bell, build_tree, fern, spray_symbol, spray_use, tree_bounds  # noqa: E402

W, H = 1600, 900
PAPER_DEFAULT = "#F3EDE3"


# --- leaves -------------------------------------------------------------------

def palmate_outline(size: float, lobes: list[tuple[float, float]], sinus: float, width: float) -> list[Point]:
    """Points around a palmately lobed blade whose base is at (0, 0) and axis along +x.

    `lobes` are (angle in degrees, relative length); `sinus` is how far the cuts
    between lobes reach (1 = no cut), `width` the angular half-width of a lobe.
    """
    pts = []
    lo = min(a for a, _ in lobes) - width * 1.6
    hi = max(a for a, _ in lobes) + width * 1.6
    for k in range(121):
        th = lo + (hi - lo) * k / 120
        bump = max(max(0.0, 1 - abs(th - a) / width) ** 1.5 * ln for a, ln in lobes)
        edge = min(1.0, (th - lo) / (width * 1.2), (hi - th) / (width * 1.2))  # round into the heart-shaped base
        r = size * (sinus * max(ln for _, ln in lobes) * edge ** 0.6 + (1 - sinus) * bump)
        r = max(r, size * 0.08)
        pts.append((math.cos(math.radians(th)) * r, math.sin(math.radians(th)) * r))
    return pts


def leaf(x: float, y: float, angle: float, size: float, *, juvenile: bool, sw: float = 1.0, stalk: float = 0.8) -> list[str]:
    """A long-stalked leaf: the stalk from (x, y), the blade beyond it, veins radiating from its base."""
    if juvenile:
        lobes = [(-74, 0.72), (-38, 0.9), (0, 1.0), (38, 0.9), (74, 0.72)]
        outline = palmate_outline(size, lobes, 0.36, 26)
    else:
        lobes = [(-42, 0.78), (0, 1.0), (42, 0.78)]
        outline = palmate_outline(size, lobes, 0.8, 40)
    plen = size * stalk
    veins: list[list[Point]] = []
    for a, ln in lobes:
        tip = (math.cos(math.radians(a)) * size * ln * 0.94, math.sin(math.radians(a)) * size * ln * 0.94)
        veins.append([(0, 0), tip])
    # Secondary veins: from each main vein toward the margin on either side.
    minor: list[list[Point]] = []
    for a, ln in lobes:
        for t in (0.3, 0.5, 0.7):
            p = (math.cos(math.radians(a)) * size * ln * t, math.sin(math.radians(a)) * size * ln * t)
            for s in (-1, 1):
                b = math.radians(a + s * 42)
                q = (p[0] + math.cos(b) * size * ln * 0.2 * (1.1 - t), p[1] + math.sin(b) * size * ln * 0.2 * (1.1 - t))
                minor.append([p, q])
    g = [
        lines([[(-plen, 0), (-plen * 0.5, -plen * 0.04), (0, 0)]], sw * 1.5),
        path(catmull_rom(outline, closed=True), cls="paper", sw=sw),
        lines(veins, sw * 0.75),
        lines(minor, sw * 0.35),
    ]
    return [f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(angle)}) translate({fmt(plen)} 0)">{"".join(g)}</g>']


# --- the engraved tree (tree units) ---------------------------------------------

def engraved_tree(rng: random.Random, scale: float) -> tuple[list[str], list[str]]:
    """Returns (wood, ground and ferns; flowers and the few leaves)."""
    tree = build_tree(SEED)
    unit = 1 / scale
    stems = tree.branches + tree.roots
    shapes = [ribbon(b.spine, b.widths) for b in stems]
    out = [
        f'<path d="{"".join(shapes)}" fill="none" stroke="currentColor" stroke-width="{1.8 * unit:.2f}"/>',
        f'<path class="paper" d="{"".join(shapes)}"/>',
    ]
    # Engraved shading: a hatch down the shaded side of every limb, and rings of
    # fine strokes around the smooth trunk.
    hatch = []
    for b in tree.branches:
        if max(b.widths) < 3:
            continue
        ns = normals(b.spine)
        hatch.append([(p[0] + n[0] * w * 0.28, p[1] + n[1] * w * 0.28) for p, n, w in zip(b.spine[1:-1], ns[1:-1], b.widths[1:-1])])
    trunk = tree.branches[0]
    for i in range(2, len(trunk.spine) - 2, 2):
        (x, y), w = trunk.spine[i], trunk.widths[i]
        for k in range(5):
            u = 0.12 + 0.07 * k + rng.uniform(-0.02, 0.02)
            hatch.append([(x + w * u, y + rng.uniform(-3, 3)), (x + w * (u + 0.05), y + 7 + rng.uniform(-2, 2))])
    out.append(lines(hatch, 0.5 * unit))
    out.append(f'<path d="{"".join(shapes[:1])}" fill="none" stroke="currentColor" stroke-width="{1.2 * unit:.2f}"/>')
    ferns = [f'<g class="paper" stroke="currentColor" stroke-width="{0.6 * unit:.2f}">{fern(b, a, ln, sd)}</g>' for b, a, ln, sd in tree.ferns]
    ground = [lines([[(170 + k * 22, GROUND_Y + 8 + 4 * math.sin(k * 0.8)) for k in range(31)]], unit)]
    for _ in range(140):
        x, y = rng.uniform(190, 810), rng.uniform(GROUND_Y + 12, GROUND_Y + 40)
        ground.append(lines([[(x, y), (x + 1.4, y)]], unit))
    for _ in range(26):
        x = rng.gauss(500, 140)
        if 210 < x < 800:
            a = rng.choice((-90, 90)) + rng.uniform(-35, 35)
            ground.append(f'<path class="accent" transform="translate({fmt(x)} {fmt(GROUND_Y + rng.uniform(4, 14))}) rotate({fmt(a)})" d="{bell(11, 9)}"/>')
    sprays = [spray_use(rng, x, y, a, s) for (x, y), a, s in tree.sprays]
    leaves = []
    for (x, y), a, s in tree.leaves:
        leaves += leaf(x, y, a, 9 * s, juvenile=False, sw=0.5 * unit, stalk=0.9)
    return ferns + out + ground, leaves + sprays


# --- studies (plate units) ------------------------------------------------------

def flowering_spray(rng: random.Random, start: Point, end: Point) -> list[str]:
    """A leafless twig carrying branched sprays of hanging bells and buds."""
    twig = sample_curve([start, ((start[0] * 2 + end[0]) / 3, (start[1] * 2 + end[1]) / 3 - 14), ((start[0] + end[0] * 2) / 3, (start[1] + end[1] * 2) / 3 - 8), end], per_segment=8)
    widths = [7 - 4.5 * k / (len(twig) - 1) for k in range(len(twig))]
    out = [path(ribbon(twig, widths), cls="paper", sw=1.0)]
    out.append(lines([[(p[0] + n[0] * w * 0.2, p[1] + n[1] * w * 0.2) for p, n, w in zip(twig[1:-1], normals(twig)[1:-1], widths[1:-1])]], 0.45))
    # Lenticels: short marks along the twig.
    for k in range(3, len(twig) - 3, 3):
        p = twig[k]
        out.append(lines([[(p[0] - 1.5, p[1]), (p[0] + 1.5, p[1])]], 0.6))
    flowers: list[tuple[Point, bool]] = []
    stalks: list[list[Point]] = []
    for frac, side in ((0.28, 1), (0.5, 1), (0.66, -1), (0.82, 1), (1.0, 1)):
        i = min(len(twig) - 1, int(frac * (len(twig) - 1)))
        base = twig[i]
        a = heading_deg = math.degrees(math.atan2(twig[min(i + 1, len(twig) - 1)][1] - twig[i - 1][1], twig[min(i + 1, len(twig) - 1)][0] - twig[i - 1][0]))
        axis_a = math.radians(heading_deg + side * rng.uniform(25, 45))
        ln = rng.uniform(60, 80)
        axis = [(base[0] + math.cos(axis_a) * ln * t, base[1] + math.sin(axis_a) * ln * t + 14 * t * t) for t in (k / 6 for k in range(7))]
        stalks.append(axis)
        for k in range(1, 7):
            p = axis[k] if k < 6 else axis[-1]
            hang = rng.uniform(14, 24)
            q = (p[0] + rng.uniform(-6, 6), p[1] + hang)
            stalks.append([p, q])
            flowers.append((q, rng.random() < 0.3 or k == 1))
        del a
    out.append(f'<path class="accent-line" d="{"".join("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in s) for s in stalks)}" fill="none" stroke-width="1.3"/>')
    for (x, y), bud in flowers:
        if bud:
            out.append(f'<ellipse class="accent" cx="{fmt(x)}" cy="{fmt(y + 5)}" rx="4" ry="5.5" stroke="currentColor" stroke-width="0.5"/>')
        else:
            out.append(f'<path class="accent" transform="translate({fmt(x)} {fmt(y)})" d="{bell(20, 16)}" stroke="currentColor" stroke-width="0.5"/>')
            out.append(lines([[(x - 2.5, y + 4), (x - 3.5, y + 17)], [(x + 2.5, y + 4), (x + 3.5, y + 17)]], 0.4))
    return out


def flower_side(c: Point, length: float, sw: float) -> list[str]:
    """One flower from the side: a stalked bell, the perianth tube, opening into five pointed lobes."""
    x, y = c
    width = length * 0.78
    out = [f'<path class="accent-line" d="M{fmt(x)} {fmt(y - length * 0.45)}Q{fmt(x + 6)} {fmt(y - length * 0.2)} {fmt(x)} {fmt(y)}" fill="none" stroke-width="{sw * 1.6:.2f}"/>']
    left, right = [], []
    for k in range(13):
        t = k / 12
        half = width / 2 * (0.24 + 0.6 * t ** 1.3)
        left.append((x - half, y + length * t))
        right.append((x + half, y + length * t))
    # The five lobes, the outer ones turned outward.
    mouth = []
    for k, (dx, dy) in enumerate(((-0.5, 0.12), (-0.25, 0.2), (0.0, 0.23), (0.25, 0.2), (0.5, 0.12))):
        mouth.append((x + dx * width, y + length * (1 + dy)))
        if k < 4:
            mouth.append((x + (dx + 0.125) * width, y + length * 1.02))
    pts = left + mouth + right[::-1] + [(x, y - width * 0.07)]
    out.append(path(catmull_rom(pts, closed=True), cls="accent", sw=sw))
    # Engraved lines down the tube and onto each lobe.
    ribs = []
    for k, (dx, dy) in enumerate(((-0.5, 0.12), (-0.25, 0.2), (0.0, 0.23), (0.25, 0.2), (0.5, 0.12))):
        top = (x + dx * width * 0.15, y + length * 0.06)
        ribs.append([top, (x + dx * width * 0.36, y + length * 0.6), (x + dx * width * 0.8, y + length * (1 + dy * 0.45))])
    out.append(lines(ribs, sw * 0.45))
    return out


def flower_end(c: Point, r: float, sw: float) -> list[str]:
    """The same flower end-on: star-shaped, five lobes around the open throat."""
    pts = []
    for k in range(10):
        a = math.radians(-90 + 36 * k)
        rr = r if k % 2 == 0 else r * 0.5
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    out = [path(catmull_rom(pts, closed=True), cls="accent", sw=sw)]
    out.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r * 0.26)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>')
    out.append(lines([[(c[0] + math.cos(math.radians(-90 + 72 * k)) * r * 0.3, c[1] + math.sin(math.radians(-90 + 72 * k)) * r * 0.3),
                       (c[0] + math.cos(math.radians(-90 + 72 * k)) * r * 0.85, c[1] + math.sin(math.radians(-90 + 72 * k)) * r * 0.85)] for k in range(5)], sw * 0.45))
    out.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r * 0.08)}" fill="currentColor"/>')
    return out


def follicle_shape(length: float, width: float) -> list[Point]:
    """A boat-shaped pod from its stalk end (0, 0) to a short beak along +x."""
    top, bottom = [], []
    for k in range(17):
        t = k / 16
        half = width / 2 * math.sin(math.pi * t ** 0.9) ** 0.8
        keel = width * 0.12 * math.sin(math.pi * t)
        top.append((length * t, -half + keel))
        bottom.append((length * t, half * 0.9 + keel))
    beak = (length * 1.08, -width * 0.12)
    return top + [beak] + bottom[::-1]


_clip_ids = iter(range(1000))


def follicle(x: float, y: float, angle: float, length: float, *, open_: bool, rng: random.Random, sw: float = 1.0) -> list[str]:
    """A woody follicle on its long stalk; closed and hatched dark, or split open along one side."""
    width = length * 0.42
    stalk = length * 0.68
    shape = follicle_shape(length, width)
    g = [lines([sample_curve([(-stalk, 0), (-stalk * 0.5, stalk * 0.06), (0, 0)], per_segment=8)], sw * 1.6)]
    if not open_:
        d = catmull_rom(shape, closed=True)
        cid = f"fc{next(_clip_ids)}"
        g.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath>')
        g.append(path(d, cls="paper", sw=sw))
        # Close lengthwise hatching, following the pod's curve, for the dark woody
        # surface; a second, lighter set near the top for its sheen; the seam.
        hatch = []
        step = max(1.2, width / 26)
        off = -width * 0.6
        while off < width * 0.6:
            hatch.append([(length * t, off * math.sin(math.pi * t ** 0.9) ** 0.5 + width * 0.12 * math.sin(math.pi * t)) for t in (m / 14 for m in range(15))])
            off += step
        g.append(f'<g clip-path="url(#{cid})">{lines(hatch, sw * 0.5)}</g>')
        g.append(path(d, sw=sw))
        g.append(lines([[(length * t, width * 0.12 * math.sin(math.pi * t) + width * 0.18 * math.sin(math.pi * t ** 0.9) ** 0.8) for t in (m / 12 for m in range(1, 12))]], sw * 0.9))
    else:
        g.append(path(catmull_rom(shape, closed=True), cls="paper", sw=sw))
        # The inner face, split open: a hollow with two rows of seeds among hairs.
        inner = [(length * (0.08 + 0.84 * t), -width * 0.32 * math.sin(math.pi * t) + width * 0.05) for t in (k / 12 for k in range(13))]
        inner += [(length * (0.08 + 0.84 * t), width * 0.3 * math.sin(math.pi * t) + width * 0.05) for t in (k / 12 for k in range(12, -1, -1))]
        g.append(path(catmull_rom(inner, closed=True), cls="paper", sw=sw * 0.8))
        hairs = []
        for _ in range(140):
            t = rng.uniform(0.12, 0.88)
            yy = rng.uniform(-0.26, 0.25) * width * math.sin(math.pi * t) + width * 0.05
            xx = length * (0.08 + 0.84 * t)
            a = rng.uniform(0, math.tau)
            hairs.append([(xx, yy), (xx + math.cos(a) * 2.6, yy + math.sin(a) * 2.6)])
        g.append(lines(hairs, sw * 0.3))
        for row in (-1, 1):
            for k in range(7):
                t = 0.2 + 0.6 * k / 6
                sx = length * (0.08 + 0.84 * t)
                sy = width * 0.05 + row * width * 0.13 * math.sin(math.pi * t)
                g.append(f'<ellipse cx="{fmt(sx)}" cy="{fmt(sy)}" rx="{fmt(length * 0.045)}" ry="{fmt(width * 0.1)}" class="paper" stroke="currentColor" stroke-width="{sw * 0.8:.2f}"/>')
                g.append(lines([[(sx - length * 0.02, sy - width * 0.03), (sx + length * 0.01, sy - width * 0.05)]], sw * 0.35))
    return [f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(angle)}) translate({fmt(stalk)} 0)">{"".join(g)}</g>']


# --- vignette: one branch through the year ------------------------------------

def year_branch(rng: random.Random, x0: float, y0: float, stage: str) -> list[str]:
    """The same small branch in leaf, in flower (leafless) and in fruit."""
    twig = sample_curve([(x0, y0), (x0 + 50, y0 - 16), (x0 + 110, y0 - 22), (x0 + 170, y0 - 14)], per_segment=6)
    widths = [4.4 - 3 * k / (len(twig) - 1) for k in range(len(twig))]
    out = [path(ribbon(twig, widths), cls="paper", sw=0.8)]
    side = [(0.3, -1, 40), (0.55, 1, 30), (0.8, -1, 30)]
    if stage == "leaf":
        for frac, s, ln in side + [(1.0, 1, 30)]:
            p = twig[int(frac * (len(twig) - 1))]
            out += leaf(p[0], p[1], 90 * s + (-30 if s < 0 else 20) + rng.uniform(-10, 10) if frac < 1 else -10, 22, juvenile=False, sw=0.6, stalk=0.8)
    elif stage == "flower":
        stalks, bells = [], []
        for frac, s, ln in side + [(1.0, 1, 26)]:
            p = twig[int(frac * (len(twig) - 1))]
            axis = [(p[0] + 18 * t * (1 if frac == 1 else 0.6), p[1] + ln * t * 0.7 + (6 if frac == 1 else 0) * t) for t in (k / 4 for k in range(5))]
            stalks.append(axis)
            for q in axis[1:]:
                hang = (q[0] + rng.uniform(-4, 4), q[1] + rng.uniform(8, 13))
                stalks.append([q, hang])
                bells.append(hang)
        out.append(f'<path class="accent-line" d="{"".join("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in s) for s in stalks)}" fill="none" stroke-width="0.9"/>')
        out += [f'<path class="accent" transform="translate({fmt(x)} {fmt(y)})" d="{bell(10, 8)}"/>' for x, y in bells]
    else:
        for frac, s, ln in side:
            p = twig[int(frac * (len(twig) - 1))]
            out += follicle(p[0], p[1], 78 + rng.uniform(-10, 10), 30, open_=False, rng=rng, sw=0.55)
        p = twig[-1]
        out += leaf(p[0], p[1], -20, 20, juvenile=False, sw=0.6, stalk=0.8)
    return out


def species_data() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parent.parent / "species.toml", "rb") as f:
        return tomllib.load(f)


# --- composition ----------------------------------------------------------------

def draw() -> str:
    rng = random.Random(SEED + 7)

    x0, y0, x1, y1 = tree_bounds(build_tree(SEED))
    box = (40, 40, 660, 815)
    scale = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    tx = box[0] - x0 * scale + ((box[2] - box[0]) - (x1 - x0) * scale) / 2
    ty = box[3] - y1 * scale
    sym_rng = random.Random(SEED + 1)
    symbols = [spray_symbol(sym_rng, v) for v in range(6)]
    tree, crown = engraved_tree(rng, scale)

    studies: list[str] = []
    studies += flowering_spray(rng, (700, 120), (1040, 88))  # a leafless flowering twig
    studies += leaf(1150, 300, -62, 118, juvenile=False, sw=1.0, stalk=0.75)  # adult leaf
    studies += leaf(1410, 315, -100, 112, juvenile=True, sw=1.0, stalk=0.6)  # juvenile leaf
    studies += flower_side((760, 400), 96, 1.1)
    studies += flower_end((900, 470), 56, 1.1)
    studies += follicle(1000, 540, -32, 150, open_=False, rng=rng)
    studies += follicle(1215, 520, -14, 178, open_=True, rng=rng)

    vignette = []
    labels = (("leaf", "in leaf"), ("flower", "in flower, Oct – Dec"), ("fruit", "in fruit, May – Aug"))
    for k, (stage, label) in enumerate(labels):
        bx = 720 + k * 285
        vignette += year_branch(rng, bx, 720, stage)
        vignette.append(text(bx + 90, 815, label, 13, italic=True))
    vignette.append(lines([[(705, 680), (705, 825)], [(990, 680), (990, 825)], [(1275, 680), (1275, 825)]], 0.5))

    sp = species_data()
    plate_fact = next((f["plate"] for f in sp.get("fact", []) if f.get("plate")), "")
    cx = (box[0] + box[2]) / 2 + 20
    caption = [
        text(cx, 850, sp["scientific_name"], 21, italic=True),
        text(cx, 869, " · ".join(v for v in (sp.get("authority", ""), sp["family"].upper(), plate_fact) if v), 10.5, spacing=1.6),
    ]
    style = f".paper{{fill:{PAPER_DEFAULT}}}.accent{{fill:{ACCENT_DEFAULT}}}.accent-line{{stroke:{ACCENT_DEFAULT}}}"

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round">',
            "<!-- Illawarra flame tree (Brachychiton acerifolius) herbarium plate. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/illawarra/art/herbarium.py, seed {SEED}. -->",
            f"<style>{style}</style>",
            "<defs>",
            *symbols,
            "</defs>",
            f'<rect class="paper" width="{W}" height="{H}"/>',
            *frame(W, H),
            f'<g transform="translate({fmt(tx)} {fmt(ty)}) scale({scale:.4f})">',
            *tree,
            *crown,
            "</g>",
            *studies,
            *vignette,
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
