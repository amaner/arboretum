#!/usr/bin/env python3
"""Draw the Socotra dragon's blood tree (Dracaena cinnabari) herbarium plate as an original SVG.

An engraving-style plate: the same tree as the silhouette (same seed) on the
left, and detail studies on the right. Deterministic.

Studies follow the traits in species.toml and its references: a terminal tuft
of stiff sword-shaped leaves; a branched terminal panicle of small flowers;
small berries with one to three seeds, ripening from green through black to
orange-red; a flower and bud enlarged (six tepals and six stamens, as in the
genus); smooth bark with dark red resin seeping from a wound. A vignette shows
monsoon fog drifting over a limestone escarpment, where the crowns catch it.

Colours: ink is `currentColor`; shapes that hide what lies behind them use the
class `paper`, styled in the <style> element. A composer replaces that rule
with the target background colour.

Usage: uv run python species/socotra/art/herbarium.py OUTPUT.svg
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
from silhouette import SEED, build_tree, tree_bounds  # noqa: E402

W, H = 1600, 900
PAPER_DEFAULT = "#142B30"


# --- leaves -------------------------------------------------------------------

def sword_leaf_shape(length: float, width: float, droop: float, side: int) -> tuple[list[Point], list[float]]:
    """Spine and widths of a stiff sword leaf from (0, 0), pointing up, bending to `side`."""
    spine, widths = [], []
    for k in range(13):
        t = k / 12
        spine.append((side * droop * t * t, -length * t))
        # Narrow at the clasping base, widest about a fifth along, tapering to a point.
        widths.append(width * (0.55 + 0.45 * min(1.0, t / 0.2)) * (1 - t) ** 0.85 + 0.15)
    return spine, widths


def engraved_leaf(angle: float, length: float, width: float, droop: float, stroke: float) -> str:
    side = 1 if angle >= 0 else -1
    spine, widths = sword_leaf_shape(length, width, droop, side)
    spine = [rot(p, math.radians(angle)) for p in spine]
    outline = path(ribbon(spine, widths, round_tip=False), cls="paper", sw=stroke)
    rib = lines([spine[1:-2]], stroke * 0.6)
    return outline + rib


def rosette(rng: random.Random, count: int, length: float, width: float, stroke: float, spread: float = 150) -> list[str]:
    """A tuft of sword leaves around (0, 0): outer, drooping leaves first, upright ones on top."""
    leaves = []
    for k in range(count):
        a = -spread + 2 * spread * (k + rng.uniform(0.2, 0.8)) / count
        leaves.append(a)
    leaves.sort(key=lambda a: -abs(a))
    out = []
    for a in leaves:
        reach = abs(a) / spread
        ln = length * (1 - 0.45 * reach ** 1.5) * rng.uniform(0.85, 1.05)
        out.append(engraved_leaf(a, ln, width, reach ** 2 * length * 0.22, stroke))
    return out


def tuft_symbols(rng: random.Random, stroke: float) -> list[str]:
    out = []
    for v in range(3):
        leaves = rosette(rng, rng.randint(10, 12), 72, 9, stroke)
        out.append(f'<symbol id="e{v}" overflow="visible">{"".join(leaves)}</symbol>')
    return out


# --- the engraved tree (tree units) -------------------------------------------

def engraved_tree(rng: random.Random, scale: float) -> tuple[list[str], list[str]]:
    tree = build_tree(SEED)
    unit = 1 / scale
    out: list[str] = []
    hatch: list[list[Point]] = []

    # Stroke every limb, then fill them all on top: the outline of the whole tree, without seams.
    shapes = [ribbon(seg.spine, seg.widths) for seg in tree.segments]
    out.append(f'<path d="{"".join(shapes)}" fill="none" stroke="currentColor" stroke-width="{1.6 * unit:.2f}"/>')
    out.append(f'<path class="paper" d="{"".join(shapes)}"/>')
    for seg in reversed(tree.segments):
        wmax = max(seg.widths)
        ns = normals(seg.spine)
        # Smooth bark: a few long lines, crowded toward the shaded right side.
        count = max(1, min(9, int(wmax / 9)))
        for j in range(count):
            f = 0.05 + 0.4 * ((j + 0.5) / count) ** 0.7
            if f < 0.2 and rng.random() < 0.5:
                continue
            i = rng.randint(0, 2)
            while i < len(seg.spine) - 1:
                run = rng.randint(5, 14)
                line = []
                for k in range(i, min(i + run, len(seg.spine))):
                    p, n, w = seg.spine[k], ns[k], seg.widths[k]
                    # The right-hand edge, whichever way the branch leans.
                    side = 1 if n[0] >= 0 else -1
                    line.append((p[0] + n[0] * side * f * w, p[1] + n[1] * side * f * w))
                hatch.append(line)
                i += run + rng.randint(1, 3)
    out.append(lines(hatch, 0.5 * unit))

    tufts = []
    for (x, y), a in tree.tips:
        r = math.degrees(a + math.pi / 2) * 0.35 + rng.gauss(0, 6)
        tufts.append(f'<use href="#e{rng.randrange(3)}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(r)}) scale({rng.uniform(0.85, 1.05):.2f})"/>')
    return out, tufts


def engraved_ground(rng: random.Random) -> list[str]:
    """Limestone blocks, low shrubs and a stippled ground line, in tree units."""
    out = []
    marks: list[list[Point]] = []
    for cx, cy, rx, ry in [(330, 918, 46, 22), (650, 918, 38, 18), (775, 934, 24, 12), (225, 940, 20, 10), (470, 930, 18, 8)]:
        top = cy - ry
        block = [(cx - rx, cy + ry * 0.6), (cx - rx * 0.92, top + 4), (cx - rx * 0.5, top), (cx + rx * 0.4, top + 2),
                 (cx + rx * 0.95, top + 6), (cx + rx, cy + ry * 0.6)]
        out.append(path(catmull_rom(block, closed=True), cls="paper", sw=1.1))
        # Bedding planes, and shade on the right.
        for m in range(2):
            y = top + ry * (0.55 + 0.45 * m)
            marks.append([(cx - rx * 0.8, y), (cx - rx * 0.1, y + 1), (cx + rx * 0.7, y - 1)])
        x = cx + rx * 0.35
        while x < cx + rx * 0.9:
            marks.append([(x, top + 6), (x - 2, cy + ry * 0.5)])
            x += 4
    for (bx, by), size, stems in [((265, 920), 32, 9), ((712, 918), 28, 8), ((860, 940), 20, 6), ((160, 950), 16, 5)]:
        for k in range(stems):
            a = math.radians(-150 + 120 * (k + rng.uniform(0.2, 0.8)) / stems)
            twig(rng, marks, (bx, by), a, size * rng.uniform(0.7, 1.1), 1)
    marks.append([(110 + k * 22, 958 + 5 * math.sin(k * 0.6) + rng.uniform(-2, 2)) for k in range(39)])
    for _ in range(160):
        x = rng.uniform(140, 920)
        y = rng.uniform(948, 990)
        marks.append([(x, y), (x + 1.3, y)])
    out.append(lines(marks, 0.95))
    return out


def twig(rng: random.Random, marks: list[list[Point]], p: Point, a: float, length: float, depth: int) -> None:
    end = (p[0] + math.cos(a) * length, p[1] + math.sin(a) * length)
    marks.append([p, ((p[0] + end[0]) / 2 + rng.uniform(-2, 2), (p[1] + end[1]) / 2), end])
    if depth >= 3:
        return
    for _ in range(rng.randint(2, 3)):
        twig(rng, marks, end, a + rng.uniform(-0.7, 0.7), length * rng.uniform(0.5, 0.7), depth + 1)


# --- detail studies (plate units) ---------------------------------------------

def stem(spine: list[Point], w0: float, w1: float, sw: float = 1.0) -> list[str]:
    widths = [w0 + (w1 - w0) * k / (len(spine) - 1) for k in range(len(spine))]
    out = [path(ribbon(spine, widths), cls="paper", sw=sw)]
    ns = normals(spine)
    shade = [(p[0] + n[0] * w * 0.28, p[1] + n[1] * w * 0.28) for p, n, w in zip(spine, ns, widths)]
    out.append(lines([shade[1:-1]], 0.45))
    return out


def study_rosette(rng: random.Random, base: Point) -> list[str]:
    """I. A leaf tuft at a branch tip, with the ringed stub below it."""
    out = []
    spine = sample_curve([(base[0] - 12, base[1] + 160), (base[0] - 4, base[1] + 80), (base[0], base[1] + 30)], per_segment=8)
    out += stem(spine, 26, 22)
    # Leaf scars ring the stub.
    ns = normals(spine)
    for k in range(3, len(spine) - 2, 3):
        p, n = spine[k], ns[k]
        out.append(lines([[(p[0] - n[0] * 11, p[1] - n[1] * 11), (p[0], p[1] + 2.5), (p[0] + n[0] * 11, p[1] + n[1] * 11)]], 0.6))
    # Leaves clasp the stem in a tight spiral: older, drooping ones lower down, young ones upright at the top.
    count, spread, length = 30, 140, 150
    angles = sorted((-spread + 2 * spread * (k + rng.uniform(0.2, 0.8)) / count for k in range(count)), key=lambda a: -abs(a))
    for a in angles:
        reach = abs(a) / spread
        ln = length * (1 - 0.4 * reach ** 1.5) * rng.uniform(0.85, 1.05)
        leaf = engraved_leaf(a, ln, 19, reach ** 2 * length * 0.22, 0.9)
        y = base[1] + 4 + reach ** 1.4 * 34
        out.append(f'<g transform="translate({fmt(base[0] + a / spread * 3)} {fmt(y)})">{leaf}</g>')
    return out


def flower(c: Point, size: float, angle: float, sw: float) -> list[str]:
    """A small open flower: six narrow tepals, six stamens and a style."""
    out = []
    a0 = math.radians(angle)
    for k in range(6):
        a = a0 + math.tau * k / 6 + (0.1 if k % 2 else 0)
        L, Wd = size, size * 0.26
        pts = []
        for m in range(13):
            t = m / 12
            hw = Wd * math.sin(math.pi * t) ** 0.8 * (1 - 0.3 * t)
            pts.append((t * L, hw))
        outline = pts + [(x, -y) for x, y in pts[::-1]]
        outline = [rot(p, a, (0, 0)) for p in outline]
        outline = [(c[0] + x, c[1] + y) for x, y in outline]
        out.append(path(catmull_rom(outline, closed=True), cls="paper", sw=sw))
        out.append(lines([[(c[0] + math.cos(a) * size * 0.15, c[1] + math.sin(a) * size * 0.15),
                           (c[0] + math.cos(a) * size * 0.7, c[1] + math.sin(a) * size * 0.7)]], sw * 0.5))
    fil, anth = [], []
    for k in range(6):
        a = a0 + math.tau * (k + 0.5) / 6
        tip = (c[0] + math.cos(a) * size * 0.42, c[1] + math.sin(a) * size * 0.42)
        fil.append([c, ((c[0] + tip[0]) / 2 + math.sin(a) * size * 0.04, (c[1] + tip[1]) / 2), tip])
        anth.append(tip)
    out.append(lines(fil, sw * 0.8))
    for x, y in anth:
        r = max(0.9, size * 0.05)
        out.append(f'<ellipse cx="{fmt(x)}" cy="{fmt(y)}" rx="{fmt(r)}" ry="{fmt(r * 0.6)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>')
    out.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(size * 0.12)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>')
    return out


def bud(c: Point, size: float, angle: float, sw: float) -> list[str]:
    pts = []
    for m in range(13):
        t = m / 12
        pts.append((t * size, size * 0.3 * math.sin(math.pi * t) ** 0.7 * (1 - 0.35 * t)))
    outline = pts + [(x, -y) for x, y in pts[::-1]]
    outline = [rot(p, math.radians(angle)) for p in outline]
    outline = [(c[0] + x, c[1] + y) for x, y in outline]
    seams = [[(c[0] + math.cos(math.radians(angle)) * size * t + math.sin(math.radians(angle)) * size * 0.08 * s,
               c[1] + math.sin(math.radians(angle)) * size * t - math.cos(math.radians(angle)) * size * 0.08 * s) for t in (0.2, 0.6, 0.95)]
             for s in (-1, 1)]
    return [path(catmull_rom(outline, closed=True), cls="paper", sw=sw), lines(seams, sw * 0.6)]


def study_panicle(rng: random.Random, base: Point, height: float) -> list[str]:
    """II. A terminal panicle: a stout axis branching into many small flowers."""
    axis = sample_curve([base, (base[0] + 4, base[1] - height * 0.5), (base[0] - 2, base[1] - height)], per_segment=10)
    twigs: list[list[Point]] = [axis]
    blooms: list[tuple[Point, float]] = []
    n = 7
    for k in range(n):
        t = 0.18 + 0.78 * k / (n - 1)
        p = axis[int(t * (len(axis) - 1))]
        side = -1 if k % 2 else 1
        reach = height * 0.38 * (1 - t * 0.75)
        a = math.radians(-90 + side * rng.uniform(48, 62))
        end = (p[0] + math.cos(a) * reach, p[1] + math.sin(a) * reach)
        branch = sample_curve([p, ((p[0] + end[0]) / 2, (p[1] + end[1]) / 2 + reach * 0.08), end], per_segment=5)
        twigs.append(branch)
        # Short side-twigs along each branch, each ending in a flower or bud.
        for m in range(1, 5):
            q = branch[int(m / 4.5 * (len(branch) - 1))]
            for s in (-1, 1):
                if rng.random() < 0.25:
                    continue
                aa = a + s * rng.uniform(0.6, 1.0)
                ln = rng.uniform(9, 15)
                tip = (q[0] + math.cos(aa) * ln, q[1] + math.sin(aa) * ln)
                twigs.append([q, tip])
                blooms.append((tip, math.degrees(aa)))
        blooms.append((end, math.degrees(a)))
    blooms.append((axis[-1], -90))
    out = [lines(twigs[:1], 2.2), lines(twigs[1:], 0.9)]
    for k, (p, a) in enumerate(blooms):
        if k % 3 == 0:
            out += bud(p, 9, a, 0.6)
        else:
            out += flower(p, 7.6, a + 15, 0.55)
    return out


def berry(c: Point, r: float, stage: int, sw: float) -> list[str]:
    """Stage 0 green (pale, outlined), 1 black (solid), 2 ripe (shaded)."""
    if stage == 1:
        hx, hy = c[0] - r * 0.38, c[1] - r * 0.38
        return [f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r)}" fill="currentColor"/>',
                f'<ellipse cx="{fmt(hx)}" cy="{fmt(hy)}" rx="{fmt(r * 0.28)}" ry="{fmt(r * 0.16)}" transform="rotate(-40 {fmt(hx)} {fmt(hy)})" class="paper"/>']
    out = [f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1])}" r="{fmt(r)}" class="paper" stroke="currentColor" stroke-width="{sw:.2f}"/>']
    if stage == 2:
        arcs = []
        for k in range(4):
            rr = r * (0.88 - k * 0.12)
            arcs.append([(c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr) for a in [math.radians(d) for d in range(-10, 110, 12)]])
        out.append(lines(arcs, sw * 0.6))
    # The tiny scar of the style at the top.
    out.append(lines([[(c[0] - r * 0.12, c[1] - r * 0.82), (c[0] + r * 0.12, c[1] - r * 0.82)]], sw * 0.8))
    return out


def study_berries(rng: random.Random, base: Point) -> list[str]:
    """III. A fruiting branchlet with berries at every stage, and one cut open."""
    out = []
    axis = sample_curve([base, (base[0] + 20, base[1] - 60), (base[0] + 30, base[1] - 130)], per_segment=8)
    stalks: list[list[Point]] = [axis]
    berries: list[tuple[Point, float, int]] = []
    for k in range(4):
        p = axis[int((0.3 + 0.2 * k) * (len(axis) - 1))]
        side = -1 if k % 2 else 1
        a = math.radians(-90 + side * 62)
        ln = 44 - k * 6
        end = (p[0] + math.cos(a) * ln, p[1] + math.sin(a) * ln)
        stalks.append([p, end])
        fan = 3 if k < 2 else 2
        for m in range(fan):
            aa = a + math.radians((m - (fan - 1) / 2) * 62)
            q = (end[0] + math.cos(aa) * 22, end[1] + math.sin(aa) * 22)
            stalks.append([end, q])
            berries.append((q, rng.uniform(9, 10.5), (k + m) % 3))
    out.append(lines(stalks[:1], 2.0))
    out.append(lines(stalks[1:], 0.9))
    for q, r, stage in berries:
        out += berry(q, r, stage, 0.8)
    # Cut berry, enlarged: two seeds.
    cx, cy, r = base[0] + 120, base[1] - 10, 24
    out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{r}" class="paper" stroke="currentColor" stroke-width="1.1"/>')
    out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{r - 4}" fill="none" stroke="currentColor" stroke-width="0.5"/>')
    for sx, sa in ((-7.5, 20), (7.5, -20)):
        out.append(f'<ellipse cx="{fmt(cx + sx)}" cy="{fmt(cy + 1)}" rx="7" ry="10" transform="rotate({sa} {fmt(cx + sx)} {fmt(cy + 1)})" class="paper" stroke="currentColor" stroke-width="0.9"/>')
        out.append(lines([[(cx + sx - 1.5, cy - 5), (cx + sx + 2, cy + 6)]], 0.5))
    return out


def study_bark(rng: random.Random, x0: float, y0: float, w: float, h: float) -> list[str]:
    """V. Smooth bark with a wound, and resin running from it in drops."""
    defs: list[str] = []
    out: list[str] = []

    def ragged(a: Point, b: Point, steps: int, amp: float) -> list[Point]:
        return [(a[0] + (b[0] - a[0]) * k / steps + rng.uniform(-amp, amp) * 0.3,
                 a[1] + (b[1] - a[1]) * k / steps + rng.uniform(-amp, amp)) for k in range(1, steps)]

    tl, tr, br, bl = (x0, y0 + 10), (x0 + w, y0), (x0 + w - 4, y0 + h), (x0 + 3, y0 + h + 8)
    slab = [tl] + ragged(tl, tr, 6, 9) + [tr, br] + ragged(br, bl, 6, 10) + [bl]
    d = catmull_rom(slab, closed=True)
    out.append(path(d, cls="paper", sw=1.0))
    # Smooth bark: fine, widely spaced vertical lines, denser at the shaded right; faint rings.
    defs.append(f'<clipPath id="bk0"><path d="{d}"/></clipPath>')
    segs = []
    x = x0 + 4
    while x < x0 + w:
        f = (x - x0) / w
        y = y0 - 10
        while y < y0 + h + 10:
            run = rng.uniform(30, 90) * (1.3 - f)
            segs.append([(x + math.sin(y * 0.03) * 1.2, y), (x + math.sin((y + run) * 0.03) * 1.2, y + run)])
            y += run + rng.uniform(6, 30) * (1.2 - f)
        x += 10 - 6 * f
    out.append(f'<g clip-path="url(#bk0)">{lines(segs, 0.45)}</g>')
    # The wound: an almond-shaped split with a rolled lip.
    cx, cy = x0 + w * 0.48, y0 + h * 0.3
    wound = [(cx + 1, cy - 34), (cx + 6, cy - 18), (cx + 9, cy - 2), (cx + 5, cy + 14), (cx + 1, cy + 26), (cx - 5, cy + 12), (cx - 8, cy - 6), (cx - 4, cy - 20)]
    wd = catmull_rom(wound, closed=True)
    out.append(f'<path d="{wd}" fill="currentColor" stroke="currentColor" stroke-width="1.2"/>')
    lips = [sample_curve([(cx + 1, cy - 40), (cx - 9, cy - 16), (cx - 12, cy + 4), (cx - 4, cy + 32)], per_segment=4),
            sample_curve([(cx + 3, cy - 39), (cx + 12, cy - 12), (cx + 12, cy + 8), (cx + 4, cy + 31)], per_segment=4)]
    out.append(lines(lips, 0.8))
    # Resin running down the bark and gathering in drops.
    for dx, length, r in ((-3, 62, 4.2), (4, 118, 5.2), (1, 30, 3.4)):
        top = (cx + dx, cy + 20)
        bottom = (cx + dx + rng.uniform(-4, 4), cy + 30 + length)
        rill = sample_curve([top, ((top[0] + bottom[0]) / 2 + rng.uniform(-3, 3), (top[1] + bottom[1]) / 2), bottom], per_segment=6)
        out.append(path(ribbon(rill, [2.6 - 0.8 * math.sin(math.pi * k / len(rill)) for k in range(len(rill))]), fill="currentColor"))
        # A teardrop at the end, with a pale highlight.
        bx, by = bottom
        drop = [(bx, by - 3), (bx + r, by + r * 0.9), (bx, by + r * 2), (bx - r, by + r * 0.9)]
        out.append(path(catmull_rom(drop, closed=True), fill="currentColor"))
        out.append(path(f"M{fmt(bx - r * 0.45)} {fmt(by + r * 0.6)}Q{fmt(bx - r * 0.5)} {fmt(by + r * 1.3)} {fmt(bx - r * 0.1)} {fmt(by + r * 1.55)}", cls="paper"))
    return defs + out


def fog_vignette(rng: random.Random, x0: float, base_y: float, width: float, height: float) -> list[str]:
    """Monsoon fog rolling in from the sea and up a limestone escarpment.

    Unlabelled. The sea and a low coast on the left; a steep scarp with bedding
    planes; the plateau on the right, where small umbrella crowns stand. The
    cloud laps over the scarp edge, and drops fall beneath the crowns it reaches.
    """
    out: list[str] = []
    marks: list[list[Point]] = []
    scarp_x = x0 + width * 0.4
    top_y = base_y - height * 0.6
    right = x0 + width

    def plateau_y(x: float) -> float:
        return top_y - 5 * (x - scarp_x) / (right - scarp_x)

    land = [(x0 + width * 0.06, base_y), (x0 + width * 0.2, base_y - 4), (scarp_x - 32, base_y - height * 0.18),
            (scarp_x - 12, base_y - height * 0.36), (scarp_x - 5, top_y + 9), (scarp_x + 8, top_y)]
    land += [(x, plateau_y(x)) for x in (scarp_x + 40, scarp_x + 90, right)]
    out.append(path("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in land) + f"L{fmt(right)} {fmt(base_y)}Z", cls="paper"))
    marks.append(land)
    # Bedding planes across the cliff face, and its shading.
    for k in range(5):
        y = top_y + 7 + k * height * 0.055
        marks.append([(scarp_x - 6 - k * 2.5, y), (scarp_x + 30 - k * 3, y + 1.2)])
    for k in range(9):
        x = scarp_x - 4 + k * 3.4
        marks.append([(x, top_y + 4), (x - 5, top_y + height * 0.33)])
    for _ in range(24):
        x = rng.uniform(scarp_x - 32, scarp_x - 8)
        yy = rng.uniform(base_y - height * 0.32, base_y - height * 0.1)
        marks.append([(x, yy), (x - 2.4, yy + 1.6)])
    # Sea: level strokes off the coast.
    for k in range(5):
        y = base_y - 1 - k * 3.4
        marks.append([(x0 + k * 5, y), (x0 + width * 0.18 - k * 9, y)])
    out.append(lines(marks, 0.5))

    # Umbrella crowns along the plateau.
    trees = []
    for k in range(8):
        x = scarp_x + 16 + k * (right - scarp_x - 28) / 7 + rng.uniform(-3, 3)
        trees.append((x, plateau_y(x), rng.uniform(0.85, 1.15)))

    def umbrella(x: float, gy: float, s: float) -> list[str]:
        h = 11 * s
        crown = [(x - 7 * s, gy - h + 1.2), (x - 4.5 * s, gy - h - 3 * s), (x, gy - h - 3.8 * s),
                 (x + 4.5 * s, gy - h - 3 * s), (x + 7 * s, gy - h + 1.2), (x, gy - h + 2.4)]
        return [lines([[(x, gy), (x + 0.3, gy - h)]], 0.8), path(catmull_rom(crown, closed=True), fill="currentColor")]

    # The cloud: tall over the sea, climbing the scarp, its tongue thinning across the plateau.
    reach = scarp_x + (right - scarp_x) * 0.55
    top = []
    n = 12
    for k in range(n + 1):
        t = k / n
        x = x0 + (reach - x0) * t
        lift = height * (0.82 - 0.1 * t) if x < scarp_x else (plateau_y(x) - top_y) + height * 0.46 * (1 - (x - scarp_x) / (reach - scarp_x)) ** 0.8
        top.append((x, base_y - lift + rng.uniform(-2, 2) if x < scarp_x else top_y - lift + height * 0.0 + rng.uniform(-1.5, 1.5)))
    top[-1] = (reach, plateau_y(reach))
    billows = []
    for (ax, ay), (bx, by) in zip(top, top[1:]):
        bulge = (bx - ax) * 0.42
        billows.append(f"Q{fmt((ax + bx) / 2)} {fmt(min(ay, by) - bulge)} {fmt(bx)} {fmt(by)}")
    edge = f"M{fmt(top[0][0])} {fmt(top[0][1])}" + "".join(billows)
    # Fill down to the land beneath (no outline along the bottom), then ink only the billowing top.
    under = [(x, plateau_y(x)) for x in (reach, scarp_x + 8)] + [(scarp_x - 5, top_y + 9), (scarp_x - 12, base_y - height * 0.36),
                                                                  (scarp_x - 32, base_y - height * 0.18), (x0 + width * 0.2, base_y - 4), (x0, base_y - 4)]
    out.append(f'<path class="paper" d="{edge}' + "".join(f"L{fmt(x)} {fmt(y)}" for x, y in under) + 'Z"/>')
    out.append(f'<path d="{edge}" fill="none" stroke="currentColor" stroke-width="0.8"/>')
    # Inner billows and level wisps give the cloud body.
    wisps = []
    for k in range(6):
        y = top[0][1] + height * (0.14 + 0.1 * k)
        x1 = x0 + 8 + rng.uniform(0, 12) + k * 5
        x2 = min(scarp_x + 20 - k * 10, x1 + width * rng.uniform(0.2, 0.32))
        wisps.append([(x1, y), ((x1 + x2) / 2, y - 1), (x2, y)])
    out.append(lines(wisps, 0.4))
    # Crowns: drawn last, those inside the cloud with drops falling beneath them.
    drops = []
    for x, gy, s in trees:
        out += umbrella(x, gy, s)
        if x < reach - 6:
            for m in range(4):
                dx = -5 * s + m * 3.3 * s
                dy = gy - 11 * s + 4.5 + (m % 2) * 2.6
                drops.append([(dx + x, dy), (dx + x, dy + 1.5)])
    out.append(lines(drops, 0.75))
    return out


def species_data() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parent.parent / "species.toml", "rb") as f:
        return tomllib.load(f)


# --- composition --------------------------------------------------------------

def draw() -> str:
    rng = random.Random(SEED + 7)

    x0, y0, x1, y1 = tree_bounds(build_tree(SEED))
    box = (40, 40, 1000, 815)
    scale = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    tx = box[0] - x0 * scale + ((box[2] - box[0]) - (x1 - x0) * scale) / 2
    ty = box[3] - y1 * scale
    tufts_defs = tuft_symbols(rng, stroke=0.5 / scale)
    tree, tufts = engraved_tree(rng, scale)
    ground = engraved_ground(rng)

    studies: list[str] = []
    studies += study_rosette(rng, (1135, 300))  # I
    studies += study_panicle(rng, (1395, 420), 330)  # II
    studies += study_berries(rng, (1075, 655))  # III
    studies.append(lines([[(1318, 600), (1312, 640), (1302, 672)]], 1.0))
    studies += flower((1318, 590), 44, -90, 1.0)  # IV
    studies.append(lines([[(1385, 640), (1380, 672)]], 0.9))
    studies += bud((1385, 640), 30, -96, 0.9)
    studies += study_bark(rng, 1450, 470, 112, 300)  # V

    sp = species_data()
    plate_fact = next((f["plate"] for f in sp.get("fact", []) if f.get("plate")), "")
    cx = (box[0] + box[2]) / 2
    caption = [
        text(cx, 850, sp["scientific_name"], 21, italic=True),
        text(cx, 869, " · ".join(v for v in (sp.get("authority", ""), sp["family"].upper(), plate_fact) if v), 10.5, spacing=1.6),
    ]
    vignette = fog_vignette(rng, 1060, 815, 330, 100)

    defs = [d for d in studies if d.startswith("<clipPath")]
    body = [s for s in studies if not s.startswith("<clipPath")]

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round">',
            "<!-- Socotra dragon's blood tree (Dracaena cinnabari) herbarium plate. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/socotra/art/herbarium.py, seed {SEED}. -->",
            f"<style>.paper{{fill:{PAPER_DEFAULT}}}</style>",
            "<defs>",
            *tufts_defs,
            *defs,
            "</defs>",
            f'<rect class="paper" width="{W}" height="{H}"/>',
            *frame(W, H),
            f'<g transform="translate({fmt(tx)} {fmt(ty)}) scale({scale:.4f})">',
            *ground,
            *tree,
            *tufts,
            "</g>",
            *vignette,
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
