#!/usr/bin/env python3
"""Draw the Ginkgo (Ginkgo biloba) herbarium plate as an original SVG.

An engraving-style plate: the same tree as the silhouette (same seed) on the
left, and detail studies on the right. Deterministic.

Studies follow the Gymnosperm Database description: a fan-shaped leaf whose
veins fork in two again and again (drawn recursively); a short shoot carrying
its cluster of leaves; catkin-like pollen cones on a male short shoot; ovules
in pairs at the tips of long stalks on a female short shoot, usually only one
ripening; the seed with its fleshy outer coat, cut to show the hard ridged
shell. No flowers or fruit: the tree has neither. A vignette shows a fossil
ginkgo leaf in layered rock.

Colours: ink is `currentColor`; shapes that hide what lies behind them use the
class `paper`, styled in the <style> element. A composer replaces that rule
with the target background colour.

Usage: uv run python species/ginkgo/art/herbarium.py OUTPUT.svg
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
PAPER_DEFAULT = "#252A35"


# --- the leaf -----------------------------------------------------------------

def blade_radius(t: float, radius: float, notch: float) -> float:
    """Distance from the leaf base to the margin, `t` from 0 (left) to 1 (right)."""
    r = radius * (1 - notch * math.exp(-((t - 0.5) / 0.04) ** 2))
    r *= 1 + 0.018 * math.sin(t * math.pi * 14)
    r *= 0.9 + 0.1 * math.sin(math.pi * t) ** 0.6
    return r


def blade_outline(radius: float, spread: float, notch: float) -> list[Point]:
    """Fan blade with its base at (0, 0), opening upward."""
    a0, a1 = -90 - spread, -90 + spread

    def side(a_edge: float, s: float) -> Point:
        # Near the base the edge points steeply up, then sweeps out: a concave wedge.
        a = math.radians(a_edge + (-90 - a_edge) * 0.55 * (1 - s) ** 1.4)
        r = radius * 0.9 * s
        return (math.cos(a) * r, math.sin(a) * r)

    pts: list[Point] = [(0.0, 0.0)]
    pts += [side(a0, s) for s in (0.15, 0.35, 0.6, 0.85)]
    n = 48
    for k in range(n + 1):
        t = k / n
        a = math.radians(a0 + (a1 - a0) * t)
        r = blade_radius(t, radius, notch)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    pts += [side(a1, s) for s in (0.85, 0.6, 0.35, 0.15)]
    return pts


def veins(radius: float, spread: float, notch: float, depth: int) -> list[list[Point]]:
    """Dichotomous venation: two strands enter from the petiole and fork again and again.

    Each strand covers an angular interval of the fan. At each fork it splits
    into two strands, each heading for the middle of half the interval. Fork
    radii grow outward, so the veins run nearly parallel near the margin.
    """
    a0, a1 = -90 - spread, -90 + spread
    out: list[list[Point]] = []

    def at(r: float, a: float) -> Point:
        return (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r)

    def polar(p: Point) -> tuple[float, float]:
        return math.hypot(*p), math.degrees(math.atan2(p[1], p[0]))

    def arc(start: Point, end: Point) -> list[Point]:
        (r0, b0), (r1, b1) = polar(start), polar(end)
        if r0 < 1e-6:
            b0 = b1
        return [at(r0 + (r1 - r0) * u, b0 + (b1 - b0) * min(1.0, u * 1.8)) for u in (k / 6 for k in range(7))]

    def strand(start: Point, lo: float, hi: float, level: int) -> None:
        mid = (lo + hi) / 2
        t = (mid - a0) / (a1 - a0)
        margin = blade_radius(t, radius, notch) * 0.985
        if level >= depth:
            out.append(arc(start, at(margin, mid)))
            return
        # Forks crowd toward the base; outer veins run almost parallel to the margin.
        fork_r = radius * (0.05 + 0.62 * (level / depth) ** 1.7)
        fork = at(min(fork_r, margin * 0.9), mid)
        out.append(arc(start, fork))
        strand(fork, lo, mid, level + 1)
        strand(fork, mid, hi, level + 1)

    strand((0.0, 0.0), a0, -90, 1)
    strand((0.0, 0.0), -90, a1, 1)
    return out


def study_leaf(x: float, y: float, angle: float, radius: float, *, spread: float = 62, notch: float = 0.3,
               depth: int = 6, petiole: float = 0.8, sw: float = 1.0, bend: float = 0.0) -> list[str]:
    """A leaf at (x, y) (the petiole's foot), rotated by `angle` degrees."""
    outline = blade_outline(radius, spread, notch)
    vein_lines = veins(radius, spread, notch, depth)
    plen = radius * petiole
    pet = sample_curve([(0, plen), (bend * plen * 0.3, plen * 0.5), (0, 0)], per_segment=6)
    g = [
        path(ribbon(pet, [sw * 2.4] * len(pet), round_tip=False), cls="paper", sw=sw * 0.8),
        path(catmull_rom(outline, closed=True), cls="paper", sw=sw),
        lines(vein_lines, sw * 0.32),
    ]
    return [f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(angle)}) translate(0 {fmt(-plen)})">{"".join(g)}</g>']


def cluster_symbols(rng: random.Random, stroke: float) -> list[str]:
    """Engraved leaf clusters for the tree: outlined fans with a few veins."""
    out = []
    for v in range(4):
        parts = []
        count = rng.randint(4, 5)
        for k in range(count):
            a = -65 + 130 * (k + rng.uniform(0.25, 0.75)) / count
            pet = rng.uniform(9, 13)
            r = rng.uniform(10, 13)
            notch = rng.choice((0.0, 0.2, 0.32))
            tip = (math.sin(math.radians(a)) * pet, -math.cos(math.radians(a)) * pet)
            outline = blade_outline(r, rng.uniform(52, 62), notch)
            vs = veins(r, 58, notch, 3)
            parts.append(f'<path d="M0 0L{fmt(tip[0])} {fmt(tip[1])}" fill="none" stroke="currentColor" stroke-width="{stroke:.2f}"/>')
            parts.append(
                f'<g transform="translate({fmt(tip[0])} {fmt(tip[1])}) rotate({fmt(a)})">'
                f'{path(catmull_rom(outline, closed=True), cls="paper", sw=stroke)}{lines(vs, stroke * 0.45)}</g>'
            )
        out.append(f'<symbol id="e{v}" overflow="visible">{"".join(parts)}</symbol>')
    return out


# --- the engraved tree (tree units) -------------------------------------------

def engraved_tree(rng: random.Random, scale: float) -> tuple[list[str], list[str]]:
    tree = build_tree(SEED)
    unit = 1 / scale
    shapes = [ribbon(b.spine, b.widths) for b in tree.branches]
    out = [
        f'<path d="{"".join(shapes)}" fill="none" stroke="currentColor" stroke-width="{1.7 * unit:.2f}"/>',
        f'<path class="paper" d="{"".join(shapes)}"/>',
    ]
    hatch: list[list[Point]] = []
    for b in tree.branches:
        wmax = max(b.widths)
        if wmax < 5:
            continue
        ns = normals(b.spine)
        count = max(1, min(12, int(wmax / 5)))
        for j in range(count):
            f = -0.38 + 0.8 * (j + 0.5) / count
            # Light from the upper left: furrows crowd toward the shaded side.
            if f < 0.05 and rng.random() < 0.6:
                continue
            i = rng.randint(0, 2)
            while i < len(b.spine) - 1:
                run = rng.randint(2, 6)  # short, irregular furrows
                seg = []
                for k in range(i, min(i + run, len(b.spine))):
                    p, n, w = b.spine[k], ns[k], b.widths[k]
                    side = 1 if n[0] >= 0 else -1
                    wob = f + rng.uniform(-0.03, 0.03)
                    seg.append((p[0] + n[0] * side * wob * w, p[1] + n[1] * side * wob * w))
                hatch.append(seg)
                i += run + rng.randint(1, 3)
    out.append(lines(hatch, 0.55 * unit))
    uses = [
        f'<use href="#e{rng.randrange(4)}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({s:.2f})"/>'
        for (x, y), a, s in tree.clusters
    ]
    return out, uses


def engraved_ground(rng: random.Random) -> list[str]:
    from silhouette import GROUND_Y

    out = []
    marks: list[list[Point]] = []
    # Root buttresses, as in the silhouette.
    for dx, reach, h in ((-1, 120, 60), (-1, 70, 40), (1, 135, 55), (1, 85, 35)):
        top = (383 + dx * 16, GROUND_Y - h)
        mid = (383 + dx * (16 + reach * 0.45), GROUND_Y - h * 0.25)
        end = (383 + dx * (16 + reach), GROUND_Y + 6)
        spine = sample_curve([top, mid, end], per_segment=6)
        widths = [30 * (1 - k / len(spine)) + 3 for k in range(len(spine))]
        out.append(path(ribbon(spine, widths), cls="paper", sw=1.3))
        ns = normals(spine)
        marks.append([(p[0] + n[0] * w * 0.25 * dx, p[1] + n[1] * w * 0.25 * dx) for p, n, w in zip(spine[1:-2], ns[1:-2], widths[1:-2])])
    for cx, cy, rx, ry in ((560, GROUND_Y + 2, 24, 12), (250, GROUND_Y + 6, 18, 9), (640, GROUND_Y + 12, 12, 6)):
        blob = [(cx + math.cos(a) * rx * rng.uniform(0.92, 1.08), cy + math.sin(a) * ry * (0.7 if math.sin(a) < 0 else 1)) for a in (math.tau * k / 14 for k in range(14))]
        out.append(path(catmull_rom(blob, closed=True), cls="paper", sw=1.1))
        x = cx + rx * 0.2
        while x < cx + rx * 0.85:
            marks.append([(x, cy - ry * 0.3), (x - 2, cy + ry * 0.6)])
            x += 3.5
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
            marks.append(pts)
    marks.append([(150 + k * 20, GROUND_Y + 16 + 4 * math.sin(k * 0.7) + rng.uniform(-2, 2)) for k in range(29)])
    for _ in range(130):
        x = rng.uniform(170, 690)
        y = rng.uniform(GROUND_Y + 8, GROUND_Y + 40)
        marks.append([(x, y), (x + 1.3, y)])
    out.append(lines(marks, 1.0))
    return out


# --- other studies (plate units) ----------------------------------------------

def twig(spine: list[Point], w0: float, w1: float, sw: float = 1.0) -> list[str]:
    widths = [w0 + (w1 - w0) * k / (len(spine) - 1) for k in range(len(spine))]
    ns = normals(spine)
    shade = [(p[0] + n[0] * w * 0.3, p[1] + n[1] * w * 0.3) for p, n, w in zip(spine, ns, widths)]
    return [path(ribbon(spine, widths), cls="paper", sw=sw), lines([shade[1:-1]], 0.45)]


def short_shoot(base: Point, angle: float, length: float, width: float, sw: float = 0.9) -> tuple[list[str], Point]:
    """A stubby, knobbed spur, ringed with the scars of past years' leaves."""
    a = math.radians(angle)
    end = (base[0] + math.cos(a) * length, base[1] + math.sin(a) * length)
    spine = sample_curve([base, ((base[0] + end[0]) / 2, (base[1] + end[1]) / 2), end], per_segment=4)
    out = twig(spine, width, width * 0.9, sw)
    nx, ny = -math.sin(a), math.cos(a)
    rings = []
    for k in range(1, 5):
        t = k / 5
        p = (base[0] + (end[0] - base[0]) * t, base[1] + (end[1] - base[1]) * t)
        rings.append([(p[0] - nx * width * 0.48, p[1] - ny * width * 0.48),
                      (p[0] + math.cos(a) * 1.8, p[1] + math.sin(a) * 1.8),
                      (p[0] + nx * width * 0.48, p[1] + ny * width * 0.48)])
    out.append(lines(rings, 0.6))
    return out, end


def study_shoot(rng: random.Random, origin: Point) -> list[str]:
    """II. A length of long shoot with a short shoot and its cluster of leaves."""
    out = []
    spine = sample_curve([(origin[0] - 120, origin[1] + 160), (origin[0] - 20, origin[1] + 110), (origin[0] + 110, origin[1] + 90)], per_segment=8)
    out += twig(spine, 13, 9)
    # A bud on the long shoot, and the short shoot rising from it.
    k = int(len(spine) * 0.55)
    leaves_at: list[str] = []
    spur, tip = short_shoot(spine[k], -80, 34, 12)
    for a, r, nt in ((-74, 50, 0.34), (-38, 56, 0.0), (-4, 60, 0.38), (32, 56, 0.22), (68, 48, 0.0)):
        leaves_at += study_leaf(tip[0], tip[1], a, r, spread=58, notch=nt, depth=5, petiole=1.7, sw=0.9, bend=rng.uniform(-0.3, 0.3))
    out += spur + leaves_at
    out.append(f'<ellipse cx="{fmt(spine[-1][0] + 5)}" cy="{fmt(spine[-1][1] - 1)}" rx="6" ry="4.5" class="paper" stroke="currentColor" stroke-width="0.9"/>')
    return out


def study_pollen_cones(rng: random.Random, base: Point) -> list[str]:
    """III. A male short shoot with catkin-like pollen cones."""
    out, tip = short_shoot(base, -95, 30, 12)
    cones = []
    for a, ln in ((-160, 122), (-128, 132), (-52, 128), (-20, 116)):
        rad = math.radians(a)
        ctrl = [tip, (tip[0] + math.cos(rad) * ln * 0.2, tip[1] + math.sin(rad) * ln * 0.2)]
        # Cones arch out, then hang.
        ctrl.append((ctrl[1][0] + math.cos(rad) * ln * 0.3, ctrl[1][1] + ln * 0.12))
        ctrl.append((ctrl[2][0] + math.cos(rad) * ln * 0.08, ctrl[2][1] + ln * 0.6))
        axis = sample_curve(ctrl, per_segment=12)
        cones.append(lines([axis[:6]], 0.9))
        # Microsporangia: small paired sacs, spirally set along the axis.
        for k in range(6, len(axis) - 1):
            p = axis[k]
            for s in (-1, 1):
                off = 2.9 + 0.4 * math.sin(k * 1.7)
                cx, cy = p[0] + s * off, p[1] + (0.8 if s > 0 else -0.8)
                cones.append(f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="2.2" ry="1.5" class="paper" stroke="currentColor" stroke-width="0.5"/>')
    return out + cones


def study_ovules(rng: random.Random, base: Point) -> list[str]:
    """IV. A female short shoot: long stalks, each tipped with a pair of ovules."""
    out, tip = short_shoot(base, -92, 30, 12)
    stalks, heads = [], []
    for a, ln, big in ((-118, 120, 0), (-95, 140, 1), (-70, 112, 1)):
        rad = math.radians(a)
        end = (tip[0] + math.cos(rad) * ln, tip[1] + math.sin(rad) * ln)
        stalk = sample_curve([tip, ((tip[0] + end[0]) / 2 + math.cos(rad) * 6, (tip[1] + end[1]) / 2), end], per_segment=6)
        stalks.append(stalk)
        # Two ovules on a short fork: usually only one enlarges.
        for s, r in ((-1, 8.5 if big == 0 else 12.5), (1, 7)):
            c = (end[0] + s * 10, end[1] - 8)
            stalks.append([end, (c[0] - s * 2, c[1] + r * 0.6)])
            heads.append(f'<circle cx="{fmt(c[0])}" cy="{fmt(c[1] - r * 0.3)}" r="{fmt(r)}" class="paper" stroke="currentColor" stroke-width="0.9"/>')
            heads.append(lines([[(c[0] - r * 0.5, c[1] + r * 0.4), (c[0] - s * 0.5, c[1] + r * 0.7), (c[0] + r * 0.5, c[1] + r * 0.4)]], 0.6))
            heads.append(lines([[(c[0] - 1, c[1] - r * 1.3), (c[0], c[1] - r * 1.45), (c[0] + 1, c[1] - r * 1.3)]], 0.7))
    return out + [lines(stalks, 0.9)] + heads


def stipple(rng: random.Random, cx: float, cy: float, rx: float, ry: float, count: int, bias: float = 0.6) -> list[list[Point]]:
    """Dots inside an ellipse, crowded toward the lower right for shade."""
    dots = []
    while len(dots) < count:
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if u * u + v * v > 1:
            continue
        if rng.random() > 0.25 + bias * max(0.0, (u + v) / 2 + 0.2):
            continue
        x, y = cx + u * rx, cy + v * ry
        dots.append([(x, y), (x + 0.6, y + 0.3)])
    return dots


def study_seeds(rng: random.Random, x: float, y: float) -> list[str]:
    """V. Seeds: whole, with its fleshy coat; halved to the hard ridged shell; the shell alone."""
    out = []
    # Whole seed on its stalk, with the apical scar.
    cx, cy, rx, ry = x + 60, y + 50, 40, 47
    out.append(lines([[(cx + 4, cy - ry - 30), (cx + 2, cy - ry - 10), (cx, cy - ry + 2)]], 1.3))
    out.append(f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="{rx}" ry="{ry}" class="paper" stroke="currentColor" stroke-width="1.1"/>')
    out.append(lines(stipple(rng, cx, cy, rx * 0.94, ry * 0.94, 260), 1.1))
    out.append(f'<ellipse cx="{fmt(cx - 12)}" cy="{fmt(cy - 18)}" rx="9" ry="5" transform="rotate(-35 {fmt(cx - 12)} {fmt(cy - 18)})" class="paper"/>')
    out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy + ry - 3)}" r="3" fill="none" stroke="currentColor" stroke-width="0.8"/>')
    # Halved seed: fleshy coat around the shell.
    cx2, cy2 = x + 160, y + 170
    out.append(f'<ellipse cx="{fmt(cx2)}" cy="{fmt(cy2)}" rx="{rx}" ry="{ry}" class="paper" stroke="currentColor" stroke-width="1.1"/>')
    out.append(lines(stipple(rng, cx2, cy2, rx * 0.95, ry * 0.95, 120, bias=0.2), 0.9))
    out += shell(cx2, cy2 + 2, 26, 33, 1.0, paper=True)
    # The shell alone, as sold: "white nut".
    out += shell(x + 50, y + 180, 24, 31, 1.0, paper=True, tilt=-25)
    return out


def shell(cx: float, cy: float, rx: float, ry: float, sw: float, *, paper: bool, tilt: float = 0) -> list[str]:
    """The hard middle layer: pointed at both ends, with a ridge down its length."""
    pts = []
    for k in range(32):
        a = math.tau * k / 32
        sx, sy = math.cos(a), math.sin(a)
        pinch = 1 - 0.18 * abs(sy) ** 6
        pts.append((cx + sx * rx * pinch, cy + sy * ry))
    pts = [rot(p, math.radians(tilt), (cx, cy)) for p in pts]
    ridge = [rot((cx + 2 * math.sin(t * math.pi), cy - ry * 0.96 + 2 * ry * 0.96 * t), math.radians(tilt), (cx, cy)) for t in (k / 8 for k in range(9))]
    shade = [rot((cx + rx * 0.45 + 2 * math.sin(t * math.pi), cy - ry * 0.7 + 1.4 * ry * t), math.radians(tilt), (cx, cy)) for t in (k / 8 for k in range(9))]
    return [path(catmull_rom(pts, closed=True), cls="paper" if paper else "", sw=sw), lines([ridge], 0.8), lines([shade], 0.5)]


def fossil_vignette(rng: random.Random, x0: float, y0: float, w: float, h: float) -> list[str]:
    """A split slab of layered shale with a ginkgo leaf preserved on its face."""
    out: list[str] = []
    defs: list[str] = []
    # A chunky, broken slab: an irregular face, with its split edge showing below.
    face = [(x0 + 18, y0 + 8), (x0 + w * 0.3, y0 - 4), (x0 + w * 0.46, y0 + 10), (x0 + w * 0.7, y0 + 2),
            (x0 + w - 6, y0 + 14), (x0 + w + 4, y0 + h * 0.55), (x0 + w - 14, y0 + h), (x0 + w * 0.55, y0 + h + 4),
            (x0 + w * 0.2, y0 + h - 2), (x0 - 4, y0 + h * 0.8), (x0 + 4, y0 + h * 0.35)]
    edge = [face[5], (face[5][0] - 2, face[5][1] + 14), (face[6][0] - 2, face[6][1] + 13), (face[7][0], face[7][1] + 12),
            (face[8][0], face[8][1] + 12), (face[9][0] + 2, face[9][1] + 11), face[9], face[8], face[7], face[6]]
    out.append(path("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in edge) + "Z", cls="paper", sw=1.0))
    d = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in face) + "Z"
    out.append(path(d, cls="paper", sw=1.1))
    # Bedding planes, and the thickness of the slab along its lower edge.
    defs.append(f'<clipPath id="slab"><path d="{d}"/></clipPath>')
    beds = []
    y = y0 + 9
    while y < y0 + h:
        beds.append([(x0 - 5 + k * w / 14, y + 1.6 * math.sin(k * 0.9 + y)) for k in range(16)])
        y += rng.uniform(7, 13)
    out.append(f'<g clip-path="url(#slab)">{lines(beds, 0.35)}</g>')
    # Layers exposed on the split edge.
    strata = []
    for k in range(3):
        f = 0.3 + 0.25 * k
        strata.append([(face[i][0] + (0 if i in (5, 6) else 0), face[i][1] + 12 * f) for i in (5, 6, 7, 8, 9)])
    out.append(lines(strata, 0.45))
    # The fossil: a leaf impression, darker than the rock around it, with a shallower notch.
    leaf_x, leaf_y = x0 + w * 0.36, y0 + h * 0.86
    outline = blade_outline(52, 66, 0.22)
    vs = veins(52, 66, 0.22, 5)
    leaf = (
        f'<g transform="translate({fmt(leaf_x)} {fmt(leaf_y)}) rotate(-24) translate(0 -22)">'
        f'<path d="M0 22L0 0" stroke="currentColor" stroke-width="2.4" fill="none"/>'
        f'{path(catmull_rom(outline, closed=True), cls="paper", sw=1.0)}'
        f'{lines(vs, 0.42)}</g>'
    )
    out.append(leaf)
    # A second, broken fragment toward the right.
    frag = blade_outline(34, 60, 0.3)[: 30]
    vs2 = [v for v in veins(34, 60, 0.3, 4) if v[-1][0] < 0]
    out.append(
        f'<g transform="translate({fmt(x0 + w * 0.76)} {fmt(y0 + h * 0.74)}) rotate(38)">'
        f'{path(catmull_rom(frag, closed=True), cls="paper", sw=0.8)}{lines(vs2, 0.35)}</g>'
    )
    return defs + out


def species_data() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parent.parent / "species.toml", "rb") as f:
        return tomllib.load(f)


# --- composition --------------------------------------------------------------

def draw() -> str:
    rng = random.Random(SEED + 7)

    x0, y0, x1, y1 = tree_bounds(build_tree(SEED))
    box = (40, 40, 920, 815)
    scale = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    tx = box[0] - x0 * scale + ((box[2] - box[0]) - (x1 - x0) * scale) / 2
    ty = box[3] - y1 * scale
    symbols = cluster_symbols(rng, stroke=0.45 / scale)
    tree, clusters = engraved_tree(rng, scale)
    ground = engraved_ground(rng)

    studies: list[str] = []
    studies += study_leaf(1095, 430, -8, 165, spread=64, notch=0.32, depth=7, petiole=0.9, sw=1.1, bend=0.3)  # I
    studies += study_shoot(rng, (1430, 190))  # II
    studies += study_pollen_cones(rng, (1040, 625))  # III
    studies += study_ovules(rng, (1190, 665))  # IV
    studies += study_seeds(rng, 1300, 470)  # V
    vignette = fossil_vignette(rng, 1080, 742, 330, 84)

    sp = species_data()
    plate_fact = next((f["plate"] for f in sp.get("fact", []) if f.get("plate")), "")
    cx = (box[0] + box[2]) / 2
    caption = [
        text(cx, 850, sp["scientific_name"], 21, italic=True),
        text(cx, 869, " · ".join(v for v in (sp.get("authority", ""), sp["family"].upper(), plate_fact) if v), 10.5, spacing=1.6),
    ]

    parts = studies + vignette
    defs = [d for d in parts if d.startswith("<clipPath")]
    body = [s for s in parts if not s.startswith("<clipPath")]

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round">',
            "<!-- Ginkgo (Ginkgo biloba) herbarium plate. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/ginkgo/art/herbarium.py, seed {SEED}. -->",
            f"<style>.paper{{fill:{PAPER_DEFAULT}}}</style>",
            "<defs>",
            *symbols,
            *defs,
            "</defs>",
            f'<rect class="paper" width="{W}" height="{H}"/>',
            *frame(W, H),
            f'<g transform="translate({fmt(tx)} {fmt(ty)}) scale({scale:.4f})">',
            *ground,
            *tree,
            *clusters,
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
