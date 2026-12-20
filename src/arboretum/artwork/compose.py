"""Compose wallpaper SVGs from species assets.

Assets use semantic colours: ink is `currentColor` (the palette's
`[<mode>.art] ink`, or its accent), background-coloured shapes use the class
`paper`, shapes in the accent use `accent` (fill) or `accent-line` (stroke),
and polychrome shapes use `bark0`, `bark1`, ... filled from the palette's
optional `[<mode>.art] bark` list
(docs/artwork-policy.md). Composition resolves
both from the species palette and places the asset on the canvas without
stretching it.

- silhouette: the subject stands on the bottom margin. Its height is
  `subject_scale` of the canvas, reduced if it would not fit the width. It is
  placed horizontally by `anchor`.
- herbarium: the whole plate is contained in the canvas and centred, with
  paper filling any remaining space (letterboxing on other aspect ratios).
"""

from __future__ import annotations

import re

from ..models import Species

STYLES = {"silhouette": "silhouette", "herbarium": "specimen"}  # style -> asset key
ANCHOR_X = {"left": 0.36, "center": 0.5, "bottom": 0.5, "right": 0.64}
BOTTOM_MARGIN = 0.06  # of canvas height
SIDE_MARGIN = 0.03  # of canvas width

_ROOT = re.compile(r"<svg\b[^>]*>")
_VIEWBOX = re.compile(r'viewBox="([^"]+)"')
_PAPER_RULE = re.compile(r"\.paper\{fill:[^}]*\}")
_BARK_RULE = re.compile(r"\.bark(\d+)\{fill:[^}]*\}")
_ACCENT_RULE = re.compile(r"\.accent\{fill:[^}]*\}")
_ACCENT_LINE_RULE = re.compile(r"\.accent-line\{stroke:[^}]*\}")


def compose(species: Species, style: str, width: int, height: int, mode: str | None = None) -> str:
    """Return a standalone wallpaper SVG of exactly width x height."""
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; expected one of {', '.join(STYLES)}")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    palette = species.palettes[mode or species.primary_mode]
    ink, paper = palette.art_ink, palette.roles["background"]

    src = species.assets[STYLES[style]].read_text(encoding="utf-8")
    root = _ROOT.search(src)
    vb_match = _VIEWBOX.search(root.group(0)) if root else None
    if root is None or vb_match is None:
        raise ValueError(f"{style} asset has no root <svg> with a viewBox")
    vb = [float(v) for v in vb_match.group(1).replace(",", " ").split()]
    body = src[root.end() : src.rindex("</svg>")]
    body = _PAPER_RULE.sub(f".paper{{fill:{paper}}}", body)
    body = _ACCENT_RULE.sub(f".accent{{fill:{palette.roles['accent']}}}", body)
    body = _ACCENT_LINE_RULE.sub(f".accent-line{{stroke:{palette.roles['accent']}}}", body)
    if palette.bark:
        # Polychrome artwork: shapes of class barkN take the palette's Nth bark colour.
        body = _BARK_RULE.sub(lambda m: f".bark{m.group(1)}{{fill:{palette.bark[int(m.group(1)) % len(palette.bark)]}}}", body)

    if style == "silhouette":
        x, y, w, h = _place_subject(species, vb, width, height)
    else:
        x, y, w, h = _contain(vb, width, height)

    attrs = re.sub(r'\s(xmlns|viewBox|width|height|x|y|color)="[^"]*"', "", root.group(0)[4:-1])
    nested = (
        f'<svg x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'viewBox="{vb_match.group(1)}" color="{ink}"{attrs}>'
    )
    return "".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">',
            f'<rect width="{width}" height="{height}" fill="{paper}"/>',
            nested,
            body,
            "</svg></svg>\n",
        ]
    )


def _place_subject(species: Species, vb: list[float], width: int, height: int) -> tuple[float, float, float, float]:
    comp = species.composition
    aspect = vb[2] / vb[3]
    h = height * comp.subject_scale
    w = h * aspect
    max_w = width * (1 - 2 * SIDE_MARGIN)
    if w > max_w:
        w, h = max_w, max_w / aspect
    x = width * ANCHOR_X[comp.anchor] - w / 2
    x = min(max(x, width * SIDE_MARGIN), width * (1 - SIDE_MARGIN) - w)
    y = height - h - height * BOTTOM_MARGIN
    return x, y, w, h


def _contain(vb: list[float], width: int, height: int) -> tuple[float, float, float, float]:
    s = min(width / vb[2], height / vb[3])
    w, h = vb[2] * s, vb[3] * s
    return (width - w) / 2, (height - h) / 2, w, h
