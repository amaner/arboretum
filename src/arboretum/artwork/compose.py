"""Compose wallpaper SVGs from species assets and layout templates.

Not implemented yet. Planned (project plan, section 7):
- logical coordinate system with safe margins and aspect-ratio-aware layout;
- `contain` scaling for the subject, never stretching botanical geometry;
- semantic color placeholders resolved before rasterization;
- silhouette and herbarium layouts, templates in `templates/`.
"""

from __future__ import annotations

from pathlib import Path

from ..models import Species


def compose(species: Species, style: str, width: int, height: int) -> str:
    """Return the SVG document for one wallpaper."""
    raise NotImplementedError("artwork composition is not implemented yet")


def write_svg(svg: str, destination: Path) -> None:
    raise NotImplementedError("artwork composition is not implemented yet")
