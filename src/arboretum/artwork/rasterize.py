"""Rasterize composed SVGs to PNG.

Uses librsvg's `rsvg-convert` for now. The plan calls for a pinned resvg; the
backend is isolated here so it can be swapped, and its version is recorded
in build manifests so output can be reproduced.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

TOOL = "rsvg-convert"


class RasterizerMissing(RuntimeError):
    pass


def tool_version() -> str:
    exe = shutil.which(TOOL)
    if exe is None:
        raise RasterizerMissing(f"{TOOL} not found; install librsvg to render wallpapers")
    out = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()[0].strip()


def rasterize(svg: str, png_path: Path, width: int, height: int) -> None:
    exe = shutil.which(TOOL)
    if exe is None:
        raise RasterizerMissing(f"{TOOL} not found; install librsvg to render wallpapers")
    png_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [exe, "--width", str(width), "--height", str(height), "--format", "png", "--output", str(png_path), "-"],
        input=svg.encode("utf-8"),
        check=True,
    )
