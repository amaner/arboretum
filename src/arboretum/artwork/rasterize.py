"""Rasterize composed SVGs with a pinned resvg binary.

Not implemented yet. resvg is an external tool; record its version in build
manifests so output stays reproducible (project plan, sections 4 and 7).
"""

from __future__ import annotations

from pathlib import Path


def rasterize(svg_path: Path, png_path: Path, width: int, height: int) -> None:
    raise NotImplementedError("rasterization is not implemented yet")
