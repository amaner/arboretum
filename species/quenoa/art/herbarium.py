#!/usr/bin/env python3
"""Draw the Queñoa (Polylepis tarapacana) herbarium plate as an original SVG.

An engraving-style plate: the same tree as the silhouette (same seed) on the
left, and detail studies on the right. Deterministic, standard library only.

Studies follow genus-level Polylepis traits: trifoliolate leaves crowded at
the branch tips; twigs sheathed by stipules; leaflets with hairy margins;
small wind-pollinated flowers without petals, in hanging racemes, with many
stamens and a fringed stigma; reddish bark peeling in thin layers. No labels:
names are added only after verification (project plan, section 3).

Colours: ink is `currentColor`; shapes that hide what lies behind them use the
class `paper`, styled in the <style> element. A composer replaces that rule
with the target background colour.

Usage: python3 herbarium.py OUTPUT.svg
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from silhouette import (  # noqa: E402
    SEED,
    Point,
    catmull_rom,
    fmt,
    normals,
    ribbon,
    sample_curve,
    build_tree,
    tree_bounds,
)

W, H = 1600, 900
PAPER_DEFAULT = "#202925"


def path(d: str, *, cls: str = "", sw: float | None = None, fill: str | None = None) -> str:
    attrs = [f'd="{d}"']
    if cls:
        attrs.append(f'class="{cls}"')
    if fill is not None:
        attrs.append(f'fill="{fill}"')
    if sw is not None:
        attrs.append(f'stroke="currentColor" stroke-width="{sw:.2f}"')
    return f"<path {' '.join(attrs)}/>"


def polyline(points: list[Point]) -> str:
    return "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in points)


def lines(segments: list[list[Point]], sw: float) -> str:
    d = "".join(polyline(s) for s in segments if len(s) >= 2)
    return f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="{sw:.2f}" stroke-linecap="round"/>'


def rot(p: Point, a: float, origin: Point = (0.0, 0.0)) -> Point:
    c, s = math.cos(a), math.sin(a)
    x, y = p[0] - origin[0], p[1] - origin[1]
    return (origin[0] + x * c - y * s, origin[1] + x * s + y * c)


# --- the engraved tree -------------------------------------------------------

def engraved_tree(rng: random.Random, scale: float) -> list[str]:
    d, stems, pads, _ = build_tree(SEED)
    unit = 1 / scale  # tree units per plate unit
    out: list[str] = []
    hatch_segments: list[list[Point]] = []
    curl_segments: list[list[Point]] = []

    # Children first, so each parent covers the base of the branches it carries.
    for b in reversed(d.branches):
        out.append(path(ribbon(b.spine, b.widths), cls="paper", sw=0.7 * unit))
        wmax = max(b.widths)
        if wmax < 6:
            continue
        ns = normals(b.spine)
        count = max(2, min(16, int(wmax / 4.2)))
        for j in range(count):
            f = -0.42 + 0.84 * (j + 0.5) / count
            # Light from the upper left: lines thin out toward the right edge.
            if f > 0.15 and rng.random() < 0.55:
                continue
            i = rng.randint(0, 3)
            while i < len(b.spine) - 2:
                run = rng.randint(3, 11)
                seg = []
                for k in range(i, min(i + run, len(b.spine))):
                    p, n, w = b.spine[k], ns[k], b.widths[k]
                    wob = f + rng.uniform(-0.015, 0.015)
                    seg.append((p[0] + n[0] * wob * w, p[1] + n[1] * wob * w))
                hatch_segments.append(seg)
                i += run + rng.randint(1, 4)
        # Peeling bark: small curls lifting off the edges of the larger stems.
        if wmax > 14:
            for _ in range(int(len(b.spine) / 5)):
                k = rng.randint(1, len(b.spine) - 2)
                p, n, w = b.spine[k], ns[k], b.widths[k]
                side = rng.choice((-1, 1))
                e = (p[0] + n[0] * side * w / 2, p[1] + n[1] * side * w / 2)
                t = (b.spine[k + 1][0] - p[0], b.spine[k + 1][1] - p[1])
                tl = math.hypot(*t) or 1
                t = (t[0] / tl, t[1] / tl)
                size = rng.uniform(4, 9)
                curl = [e]
                for m in range(1, 7):
                    a = m / 6 * math.pi * 1.1
                    curl.append(
                        (
                            e[0] + t[0] * size * math.sin(a) * 0.8 + n[0] * side * size * (1 - math.cos(a)) * 0.45,
                            e[1] + t[1] * size * math.sin(a) * 0.8 + n[1] * side * size * (1 - math.cos(a)) * 0.45,
                        )
                    )
                curl_segments.append(curl)

    out.append(lines(hatch_segments, 0.42 * unit))
    out.append(lines(curl_segments, 0.5 * unit))

    # Foliage: engraved rosettes over twigs.
    twigs = []
    uses = []
    for tip, rosettes in pads:
        for x, y, r, s, v in rosettes:
            twigs.append([tip, (x, y)])
            uses.append(f'<use href="#e{v}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(r)}) scale({s:.2f})"/>')
    out.append(lines(twigs, 0.75 * unit))
    out.extend(uses)
    return out


def engraved_rosettes(rng: random.Random, stroke: float) -> list[str]:
    """Rosette symbols in outline: paper leaflets, ink edge and midrib."""
    from silhouette import leaflet

    out = []
    for v in range(3):
        fan = rng.randint(4, 6)
        parts = []
        for k in range(fan):
            a = -75 + 150 * k / (fan - 1) + rng.uniform(-10, 10)
            pet = rng.uniform(3.0, 5.0)
            g = [f'<g transform="rotate({fmt(a)})">']
            g.append(f'<path d="M0 0L0 {fmt(-pet)}" fill="none" stroke="currentColor" stroke-width="{stroke:.2f}"/>')
            for la, L, Wd in ((0, 6.5, 3.4), (-58, 5.0, 2.8), (58, 5.0, 2.8)):
                g.append(
                    f'<g transform="translate(0 {fmt(-pet + (0 if la == 0 else 0.4))}) rotate({la})">'
                    f'<path class="paper" d="{leaflet(L, Wd)}" stroke="currentColor" stroke-width="{stroke:.2f}"/>'
                    f'<path d="M0 -0.6L0 {fmt(-0.75 * L)}" fill="none" stroke="currentColor" stroke-width="{stroke * 0.6:.2f}"/>'
                    "</g>"
                )
            g.append("</g>")
            parts.append("".join(g))
        out.append(f'<symbol id="e{v}" overflow="visible">{"".join(parts)}</symbol>')
    return out


def engraved_ground(rng: random.Random) -> list[str]:
    """Rocks, ichu tussocks and a stippled ground line, in tree units."""
    out = []
    hatches: list[list[Point]] = []
    for cx, cy, rx, ry in [(520, 912, 46, 26), (372, 920, 32, 17), (615, 932, 28, 15), (292, 942, 20, 11), (700, 950, 16, 9)]:
        blob = []
        for k in range(16):
            a = math.tau * k / 16
            r = 1 + rng.uniform(-0.1, 0.1)
            blob.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r * (0.75 if math.sin(a) < 0 else 1)))
        out.append(path(catmull_rom(blob, closed=True), cls="paper", sw=1.1))
        # Shade the lower right of each rock with short parallel strokes.
        for m in range(int(rx / 3.5)):
            x = cx - rx * 0.1 + m * 3.5
            if x > cx + rx * 0.85:
                break
            span = ry * math.sqrt(max(0.0, 1 - ((x - cx) / rx) ** 2))
            hatches.append([(x, cy + span * 0.05), (x - 2, cy + span * 0.8)])
    for base, blades, h in [((300, 934), 22, 60), ((612, 936), 18, 55), ((716, 954), 12, 40), ((250, 952), 10, 34), ((395, 922), 8, 30)]:
        for _ in range(blades):
            a = -math.pi / 2 + max(-0.75, min(0.75, rng.gauss(0, 0.4)))
            hh = h * rng.uniform(0.55, 1.1)
            bend = rng.uniform(-0.6, 0.6)
            pts = [base]
            x, y = base
            for k in range(1, 6):
                aa = a + bend * (k / 5) ** 2
                x += math.cos(aa) * hh / 5
                y += math.sin(aa) * hh / 5
                pts.append((x, y))
            hatches.append(pts)
    ground_line = [(170 + k * 20, 966 + 6 * math.sin(k * 0.7) + rng.uniform(-2, 2)) for k in range(33)]
    hatches.append(ground_line)
    for _ in range(140):
        x = rng.uniform(200, 780)
        y = rng.uniform(940, 985) + 0.0004 * (x - 470) ** 2 * 0.1
        hatches.append([(x, y), (x + 1.2, y)])
    out.append(lines(hatches, 0.9))
    return out


# --- detail studies (plate units) ------------------------------------------

def leaflet_outline(L: float, Wd: float, n: int = 28) -> list[Point]:
    """Obovate leaflet, base at (0, 0), apex up; widest about two thirds along."""
    def hw(t: float) -> float:
        return Wd / 2 * math.sin(math.pi * t**1.6) ** 0.62

    left = [(-hw(i / n), -L * i / n) for i in range(n + 1)]
    right = [(hw(i / n), -L * i / n) for i in range(n, -1, -1)]
    return left + right[1:]


def study_leaflet(rng: random.Random, base: Point, angle: float, L: float, Wd: float, *, underside: bool = False) -> list[str]:
    a = math.radians(angle)
    pts = [rot((x + base[0], y + base[1]), a, base) for x, y in leaflet_outline(L, Wd)]
    out = [path(catmull_rom(pts, closed=True), cls="paper", sw=0.9)]
    segs: list[list[Point]] = []
    tf = lambda x, y: rot((base[0] + x, base[1] + y), a, base)  # noqa: E731
    # Midrib and lateral veins.
    segs.append([tf(0, -1), tf(0, -L * 0.93)])
    for k in range(1, 6):
        t = 0.15 + k * 0.13
        hw = Wd / 2 * math.sin(math.pi * t**1.6) ** 0.62
        for side in (-1, 1):
            segs.append([tf(0, -L * t), tf(side * hw * 0.45, -L * (t + 0.06)), tf(side * hw * 0.78, -L * (t + 0.14))])
    # Engraved shading on one half, following the veins.
    for k in range(14):
        t = 0.1 + k * 0.06
        hw = Wd / 2 * math.sin(math.pi * t**1.6) ** 0.62
        segs.append([tf(hw * 0.12, -L * t), tf(hw * 0.7, -L * (t + 0.05))])
    # Hairs along the margin.
    for i in range(1, len(pts) - 1, 1):
        if rng.random() < 0.6:
            p, q = pts[i - 1], pts[i + 1]
            nx, ny = (q[1] - p[1]), -(q[0] - p[0])
            nl = math.hypot(nx, ny) or 1
            ln = rng.uniform(1.5, 3.2)
            o = pts[i]
            segs.append([o, (o[0] - nx / nl * ln, o[1] - ny / nl * ln)])
    out.append(lines(segs, 0.55))
    if underside:
        dots = []
        for _ in range(int(L * Wd / 9)):
            x = rng.uniform(-Wd / 2, Wd / 2)
            t = rng.uniform(0.05, 0.95)
            if abs(x) < Wd / 2 * math.sin(math.pi * t**1.6) ** 0.62 * 0.9:
                p = tf(x, -L * t)
                dots.append([p, (p[0] + 0.6, p[1] + 0.3)])
        out.append(lines(dots, 0.6))
    return out


def study_leaf(rng: random.Random, base: Point, angle: float, size: float, *, petiole: float, underside_terminal: bool = False) -> list[str]:
    """Trifoliolate leaf: a terminal leaflet and one lateral pair on a petiole."""
    a = math.radians(angle)
    tip = rot((base[0], base[1] - petiole), a, base)
    out = [lines([[base, rot((base[0] + petiole * 0.04, base[1] - petiole * 0.5), a, base), tip]], 1.2)]
    out += study_leaflet(rng, tip, angle - 52, size * 0.78, size * 0.42)
    out += study_leaflet(rng, tip, angle + 52, size * 0.78, size * 0.42)
    out += study_leaflet(rng, tip, angle, size, size * 0.5, underside=underside_terminal)
    return out


def sheathed_twig(rng: random.Random, ctrl: list[Point], w0: float, w1: float, sheaths: int) -> tuple[list[str], list[Point], list[Point]]:
    """A twig clothed in overlapping stipular sheaths. Returns parts, spine and normals."""
    spine = sample_curve(ctrl, per_segment=10)
    n = len(spine)
    widths = [w0 + (w1 - w0) * i / (n - 1) for i in range(n)]
    out = [path(ribbon(spine, widths), cls="paper", sw=0.9)]
    ns = normals(spine)
    segs: list[list[Point]] = []
    for s in range(sheaths):
        i0 = int((n - 2) * s / sheaths)
        i1 = min(n - 1, i0 + int((n - 1) / sheaths * 1.35))
        flare = []
        for side in (-1, 1):
            edge = []
            for i in range(i0, i1 + 1):
                t = (i - i0) / max(i1 - i0, 1)
                w = widths[i] / 2 * (1 + 0.55 * t)
                edge.append((spine[i][0] + ns[i][0] * side * w, spine[i][1] + ns[i][1] * side * w))
            flare.append(edge)
        shape = flare[0] + flare[1][::-1]
        out.append(path(catmull_rom(shape, closed=True), cls="paper", sw=0.8))
        for f in (-0.25, 0.05, 0.3):
            segs.append([(spine[i][0] + ns[i][0] * f * widths[i], spine[i][1] + ns[i][1] * f * widths[i]) for i in range(i0 + 1, i1)])
    out.append(lines(segs, 0.45))
    return out, spine, ns


def flower(rng: random.Random, c: Point, size: float, angle: float) -> list[str]:
    """Petal-less flower: four hairy sepals, 9-13 stamens with round anthers
    tufted with hairs, and a fringed style."""
    a0 = math.radians(angle)
    out = []
    segs: list[list[Point]] = []
    hairs: list[list[Point]] = []
    for k in range(4):
        a = a0 + math.tau * k / 4 + 0.3
        tip = (c[0] + math.cos(a) * size * 0.55, c[1] + math.sin(a) * size * 0.55)
        side = (math.cos(a + 1.3) * size * 0.2, math.sin(a + 1.3) * size * 0.2)
        side2 = (math.cos(a - 1.3) * size * 0.2, math.sin(a - 1.3) * size * 0.2)
        mid = (c[0] + math.cos(a) * size * 0.28, c[1] + math.sin(a) * size * 0.28)
        out.append(path(catmull_rom([c, (mid[0] + side[0], mid[1] + side[1]), tip, (mid[0] + side2[0], mid[1] + side2[1])], closed=True), cls="paper", sw=0.6))
        # Villous outer surface: short hairs off the sepal edge.
        for m in range(5):
            t = 0.35 + m * 0.13
            for sgn, sd in ((1, side), (-1, side2)):
                base = (c[0] + math.cos(a) * size * 0.55 * t + sd[0] * (1 - t) * 1.1, c[1] + math.sin(a) * size * 0.55 * t + sd[1] * (1 - t) * 1.1)
                hairs.append([base, (base[0] + sd[0] * 0.18, base[1] + sd[1] * 0.18)])
    anthers = []
    for k in range(rng.randint(9, 13)):
        a = a0 + rng.uniform(-1.9, 1.9)
        ln = size * rng.uniform(0.7, 1.05)
        end = (c[0] + math.cos(a) * ln, c[1] + math.sin(a) * ln)
        bend = (c[0] + math.cos(a + 0.15) * ln * 0.5, c[1] + math.sin(a + 0.15) * ln * 0.5)
        segs.append([c, bend, end])
        anthers.append((end, a))
    out.append(lines(segs, 0.45))
    for (x, y), a in anthers:
        r = size * 0.075
        out.append(f'<circle class="paper" cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" stroke="currentColor" stroke-width="0.5"/>')
        # A tuft of straight hairs on the anther's outer half.
        for m in range(-2, 3):
            aa = a + m * 0.32
            b = (x + math.cos(aa) * r, y + math.sin(aa) * r)
            hairs.append([b, (b[0] + math.cos(aa) * r * 1.1, b[1] + math.sin(aa) * r * 1.1)])
    out.append(lines(hairs, 0.35))
    # Fringed stigma on a short style.
    st = (c[0] + math.cos(a0 - math.pi / 2) * size * 0.35, c[1] + math.sin(a0 - math.pi / 2) * size * 0.35)
    fringe = [[c, st]]
    for k in range(9):
        a = a0 - math.pi / 2 + (k - 4) * 0.28
        fringe.append([st, (st[0] + math.cos(a) * size * 0.18, st[1] + math.sin(a) * size * 0.18)])
    out.append(lines(fringe, 0.4))
    return out


def inflorescence(rng: random.Random, start: Point, length: float, flowers: int, fsize: float, lean: float) -> list[str]:
    """Short pendant inflorescence bearing one or two flowers, each above a narrow bract."""
    pts = [(start[0] + math.sin(t * 1.2) * lean * length * 0.3, start[1] + t * length) for t in [k / 6 for k in range(7)]]
    out = [lines([sample_curve(pts, 3)], 0.8)]
    for k in range(flowers):
        p = pts[-1] if k == 0 else pts[3]
        side = 1 if k == 0 else -1
        fc = (p[0] + side * fsize * 0.15 * k, p[1] + fsize * 0.35)
        bract = [(p[0] - fsize * 0.08, p[1] - fsize * 0.05), (p[0] + side * fsize * 0.45, p[1] - fsize * 0.5), (p[0] + fsize * 0.08, p[1])]
        out.append(path(catmull_rom(bract, closed=True), cls="paper", sw=0.5))
        out += flower(rng, fc, fsize, 90 + side * 15)
    return out


def fruit(rng: random.Random, c: Point, size: float) -> list[str]:
    """Turbinate fruit with irregular flattened ridges bearing spines, densely hairy."""
    top, base = c[1] - size * 0.45, c[1] + size * 0.55
    half = size * 0.32

    def edge(side: int) -> list[Point]:
        return [(c[0] + side * half * (1 - t) ** 0.7 * (1 + rng.uniform(-0.04, 0.04)), top + (base - top) * t) for t in [k / 10 for k in range(11)]]

    body = edge(-1) + edge(1)[::-1]
    crown = [(c[0] + half * math.cos(a) * 1.0, top + half * 0.28 * math.sin(a)) for a in [m * math.pi / 8 for m in range(9)]]
    out = [path(catmull_rom(body, closed=True), cls="paper", sw=0.8)]
    out.append(lines([crown], 0.6))
    segs: list[list[Point]] = []
    spines: list[list[Point]] = []
    # Ridges: two on the flanks, one or two across the face.
    for side in (-1, 1):
        wing = edge(side)
        flange = [(x + side * size * 0.08 * (1 - i / 10) * (1 + rng.uniform(-0.3, 0.3)), y) for i, (x, y) in enumerate(wing)]
        segs.append(flange)
        for i in range(0, 9):
            x, y = flange[i]
            ln = size * rng.uniform(0.07, 0.13)
            spines.append([(x, y), (x + side * ln, y - ln * 0.35)])
    for fx in (-0.25, 0.22):
        ridge = [(c[0] + fx * half * (1 - t) ** 0.7 * 2.2 + rng.uniform(-0.8, 0.8), top + (base - top) * t) for t in [k / 10 for k in range(11)]]
        segs.append(ridge)
        for i in range(1, 9, 2):
            x, y = ridge[i]
            ln = size * rng.uniform(0.05, 0.09)
            spines.append([(x, y), (x + ln * 0.6, y - ln)])
    # Villous surface: fine stipple.
    for _ in range(70):
        t = rng.uniform(0.08, 0.9)
        x = c[0] + rng.uniform(-1, 1) * half * (1 - t) ** 0.7 * 0.85
        y = top + (base - top) * t
        segs.append([(x, y), (x + 0.6, y + 0.4)])
    out.append(lines(segs, 0.5))
    out.append(lines(spines, 0.6))
    return out


def elevation_vignette(rng: random.Random, x0: float, base_y: float, width: float, height: float, treeline_m: int) -> list[str]:
    """An engraved volcano with the treeline marked: queñoa scattered below it.

    Proportions only, unlabelled apart from the treeline: the cone stands for a
    western-Andean volcano rising from the Altiplano (about 4,200 m) to about
    6,500 m.
    """
    plateau_m, peak_m = 4200, 6500
    peak = (x0 + width * 0.47, base_y - height)

    def y_at(m: float) -> float:
        return base_y - height * (m - plateau_m) / (peak_m - plateau_m)

    def flank(side: int, y: float) -> float:
        t = (base_y - y) / height  # 0 at the base, 1 at the summit
        # Concave flanks rising to a flat crater rim.
        spread = (width * 0.43 if side < 0 else width * 0.49) * (1 - t) ** 1.45
        return peak[0] + side * (spread + width * 0.05)

    ys = [base_y - height * k / 24 for k in range(25)]
    left = [(flank(-1, y), y) for y in ys]
    right = [(flank(1, y), y) for y in ys[::-1]]
    out = [path(catmull_rom(left + right, closed=True), cls="paper", sw=0.8)]
    segs: list[list[Point]] = []
    # Snowfield: dense horizontal strokes high on the cone, ragged lower edge.
    snow_y = y_at(5700)
    y = peak[1] + 2.5
    while y < snow_y:
        lx, rx = flank(-1, y), flank(1, y)
        lower = snow_y + 4 * math.sin(y * 0.9)
        if y < lower:
            segs.append([(lx + 1.5, y), (rx - 1.5, y)])
        y += 2.2
    # Shade the right flank with descending strokes.
    for k in range(14):
        t = 0.08 + k * 0.06
        yy = base_y - height * t
        x = flank(1, yy)
        segs.append([(x - 2, yy + 1), (x - width * 0.12 * (1 - t), yy + height * 0.08)])
    # Plateau line.
    segs.append([(x0 - 20, base_y), (x0 + width + 20, base_y)])
    out.append(lines(segs, 0.45))
    # Treeline: dashed, with its elevation.
    ty = y_at(treeline_m)
    dashes = []
    x = flank(-1, ty) - 10
    while x < flank(1, ty) + 34:
        dashes.append([(x, ty), (x + 4, ty)])
        x += 7
    out.append(lines(dashes, 0.6))
    # Tiny queñoa marks on the slopes below the treeline.
    trees = []
    for _ in range(14):
        yy = rng.uniform(ty + 4, base_y - 2)
        lx, rx = flank(-1, yy), flank(1, yy)
        xx = rng.uniform(lx + 3, rx - 3)
        trees.append([(xx, yy), (xx + 0.4, yy - 3.2)])
        trees.append([(xx - 2.2, yy - 3.6), (xx + 2.6, yy - 3.8)])
    out.append(lines(trees, 0.8))
    return out, (flank(1, ty) + 38, ty)


def text(x: float, y: float, content: str, size: float, *, italic: bool = False, anchor: str = "middle", spacing: float = 0) -> str:
    from xml.sax.saxutils import escape

    style = ' font-style="italic"' if italic else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{fmt(x)}" y="{fmt(y)}" font-family="EB Garamond, Noto Serif, Liberation Serif, serif" '
        f'font-size="{size}"{style}{ls} text-anchor="{anchor}" fill="currentColor" stroke="none">{escape(content)}</text>'
    )


def species_data() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parent.parent / "species.toml", "rb") as f:
        return tomllib.load(f)


def bark_curl(rng: random.Random, x0: float, y0: float, w: float, h: float) -> list[str]:
    """A torn bark fragment with thin strips peeling away and curling at the top."""
    out: list[str] = []
    defs: list[str] = []

    def torn(a: Point, b: Point, steps: int, amp: float) -> list[Point]:
        return [
            (a[0] + (b[0] - a[0]) * k / steps + rng.uniform(-amp, amp) * 0.4,
             a[1] + (b[1] - a[1]) * k / steps + rng.uniform(-amp, amp))
            for k in range(1, steps)
        ]

    def grain(clip_id: str, shape_d: str, left: float, right: float, top: float, bottom: float, pitch: float) -> None:
        defs.append(f'<clipPath id="{clip_id}"><path d="{shape_d}"/></clipPath>')
        segs = []
        k = 0
        x = left
        while x < right:
            pts = [(x + math.sin(m * 0.6 + k) * 1.8, top + (bottom - top) * m / 18) for m in range(19)]
            i = 0
            while i < len(pts) - 1:
                run = rng.randint(3, 9)
                segs.append(pts[i : i + run])
                i += run + rng.randint(0, 2)
            x += pitch * rng.uniform(0.8, 1.2)
            k += 1
        out.append(f'<g clip-path="url(#{clip_id})">{lines(segs, 0.45)}</g>')

    # The slab: straight-ish sides, torn top and bottom.
    tl, tr, br, bl = (x0, y0 + 14), (x0 + w, y0), (x0 + w - 6, y0 + h), (x0 + 4, y0 + h + 10)
    slab = [tl] + torn(tl, tr, 7, 12) + [tr] + torn(tr, br, 12, 9) + [br] + torn(br, bl, 7, 14) + [bl] + torn(bl, tl, 12, 9)
    d = catmull_rom(slab, closed=True)
    out.append(path(d, cls="paper", sw=1.0))
    grain("bk0", d, x0 - 4, x0 + w + 4, y0 - 20, y0 + h + 24, 3.4)

    # Peeling strips: attached low on the slab, lifting away and curling outward at the top.
    for j, (fx, fw, lift) in enumerate(((0.05, 0.3, 0.55), (0.62, 0.3, 0.85))):
        sx = x0 + w * fx
        sw = w * fw
        base_y = y0 + h * (0.62 if j == 0 else 0.5)
        top_y = y0 - h * 0.04 * lift
        curl_dir = -1 if j == 0 else 1
        left_edge, right_edge = [], []
        steps = 14
        for k in range(steps + 1):
            t = k / steps  # 0 at the attachment, 1 at the top
            y = base_y + (top_y - base_y) * t
            out_x = curl_dir * lift * 95 * t ** 2.2
            wid = sw * (1 - 0.45 * t) * (1 + rng.uniform(-0.05, 0.05))
            left_edge.append((sx + out_x, y))
            right_edge.append((sx + out_x + wid, y))
        tip = right_edge[-1] if curl_dir > 0 else left_edge[-1]
        strip = left_edge + torn(left_edge[-1], right_edge[-1], 4, 5) + right_edge[::-1]
        d = catmull_rom(strip, closed=True)
        out.append(path(d, cls="paper", sw=0.9))
        grain(f"bk{j + 1}", d, sx - 30, sx + sw + 60, top_y - 20, base_y + 10, 3.0)
        # Rolled lip at the top: a small spiral.
        cx, cy = tip[0] + curl_dir * 5, tip[1] + 6
        spiral = [(cx + curl_dir * math.cos(a) * (11 - a * 1.2), cy - math.sin(a) * (11 - a * 1.2)) for a in [m * 0.45 for m in range(17)]]
        out.append(lines([spiral], 0.9))
        # Shadow line where the strip leaves the slab.
        out.append(lines([[(sx - 2, base_y + 4), (sx + sw * 0.5, base_y + 7), (sx + sw + 2, base_y + 4)]], 0.8))
    return defs + out


def frame() -> list[str]:
    return [
        f'<rect x="14" y="14" width="{W - 28}" height="{H - 28}" fill="none" stroke="currentColor" stroke-width="1.4"/>',
        f'<rect x="21" y="21" width="{W - 42}" height="{H - 42}" fill="none" stroke="currentColor" stroke-width="0.6"/>',
    ]


# --- composition ------------------------------------------------------------

def draw() -> str:
    rng = random.Random(SEED + 7)

    # Tree, contained in the left two thirds of the plate.
    x0, y0, x1, y1 = tree_bounds(build_tree(SEED)[0])
    box = (50, 50, 1070, 815)
    scale = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    tx = box[0] - x0 * scale + ((box[2] - box[0]) - (x1 - x0) * scale) / 2
    ty = box[3] - y1 * scale
    tree = engraved_tree(rng, scale)
    ground = engraved_ground(rng)
    rosettes = engraved_rosettes(rng, stroke=0.42 / (scale * 1.1))

    studies: list[str] = []
    # I. Flowering shoot: sheathed twig, leaf rosette, hanging raceme.
    parts, spine, ns = sheathed_twig(rng, [(1120, 470), (1180, 410), (1240, 350), (1290, 300)], 12, 9, sheaths=5)
    studies += parts
    tip = spine[-1]
    for i, ang in ((int(len(spine) * 0.5), -50), (int(len(spine) * 0.72), 115)):
        studies += study_leaf(rng, spine[i], ang, 38, petiole=22)
    for frac, ln, fl, lean in ((0.88, 70, 2, 0.6), (0.62, 52, 1, -0.4)):
        px, py = spine[int(len(spine) * frac)]
        studies += inflorescence(rng, (px + 4, py + 6), ln, fl, 17, lean)
    for k, ang in enumerate((-72, -30, 12, 52, 92)):
        studies += study_leaf(rng, tip, ang, 62 - abs(ang - 12) * 0.1, petiole=36 + k % 2 * 10)

    # II. Single leaf, with the underside of its terminal leaflet.
    studies += study_leaf(rng, (1140, 852), -6, 128, petiole=72, underside_terminal=True)
    studies += sheathed_twig(rng, [(1140, 872), (1141, 850), (1142, 828)], 10, 8, sheaths=1)[0]

    # III. Flower, enlarged.
    studies.append(lines([[(1345, 610), (1342, 660), (1336, 700)]], 1.1))
    studies += flower(rng, (1345, 610), 64, 90)

    # IV. Peeling bark.
    studies += bark_curl(rng, 1420, 430, 110, 390)

    # V. Fruit, enlarged.
    studies += fruit(rng, (1295, 790), 84)

    # Caption and elevation, from species.toml.
    sp = species_data()
    plate_fact = next((f["plate"] for f in sp.get("fact", []) if f.get("plate")), "")
    cx = (box[0] + box[2]) / 2 - 40
    caption = [
        text(cx, 850, sp["scientific_name"], 21, italic=True),
        text(cx, 869, " · ".join(v for v in (sp.get("authority", ""), sp["family"].upper(), plate_fact) if v), 10.5, spacing=1.6),
    ]
    vignette, label_at = elevation_vignette(rng, 760, 815, 250, 120, sp["elevation_m"][1])
    caption.append(text(label_at[0], label_at[1] + 3.5, f"{sp['elevation_m'][1]:,} m".replace(",", " "), 10, italic=True, anchor="start"))

    defs = [d for d in studies if d.startswith("<clipPath")]
    body = [s for s in studies if not s.startswith("<clipPath")]

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round">',
            "<!-- Queñoa (Polylepis tarapacana) herbarium plate. Arboretum original artwork, CC0 1.0.",
            f"     Generated by species/quenoa/art/herbarium.py, seed {SEED}. -->",
            f"<style>.paper{{fill:{PAPER_DEFAULT}}}</style>",
            "<defs>",
            *rosettes,
            *defs,
            "</defs>",
            f'<rect class="paper" width="{W}" height="{H}"/>',
            *frame(),
            f'<g transform="translate({fmt(tx)} {fmt(ty)}) scale({scale:.4f})">',
            *ground,
            *tree,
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
