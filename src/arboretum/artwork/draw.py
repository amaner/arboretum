"""Shared drawing helpers for species artwork scripts.

Pure geometry and SVG formatting: no randomness, so moving code here never
changes a script's output. Coordinates are formatted to one decimal place.
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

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


def text(x: float, y: float, content: str, size: float, *, italic: bool = False, anchor: str = "middle", spacing: float = 0) -> str:
    style = ' font-style="italic"' if italic else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{fmt(x)}" y="{fmt(y)}" font-family="EB Garamond, Noto Serif, Liberation Serif, serif" '
        f'font-size="{size}"{style}{ls} text-anchor="{anchor}" fill="currentColor" stroke="none">{escape(content)}</text>'
    )


def frame(width: float, height: float) -> list[str]:
    """Double rule just inside the plate edge."""
    return [
        f'<rect x="14" y="14" width="{width - 28}" height="{height - 28}" fill="none" stroke="currentColor" stroke-width="1.4"/>',
        f'<rect x="21" y="21" width="{width - 42}" height="{height - 42}" fill="none" stroke="currentColor" stroke-width="0.6"/>',
    ]
