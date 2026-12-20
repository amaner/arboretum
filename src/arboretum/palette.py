"""Color parsing and WCAG contrast helpers. No knowledge of any desktop target."""

from __future__ import annotations

import re

HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")

# Semantic roles every palette variant must define (project plan, section 5).
REQUIRED_ROLES = (
    "background",
    "surface",
    "selection",
    "foreground",
    "muted",
    "accent",
    "accent_bright",
    "secondary",
    "info",
    "error",
    "warning",
    "success",
)

ANSI_LENGTH = 8

# Contrast targets, checked against `background`. These are heuristics
# (project plan, section 10): body text at 4.5:1, meaningful UI colors at 3:1.
TEXT_ROLES = ("foreground", "muted")
UI_ROLES = ("accent", "accent_bright", "secondary", "info", "error", "warning", "success")
TEXT_CONTRAST = 4.5
UI_CONTRAST = 3.0


def is_hex_color(value: object) -> bool:
    return isinstance(value, str) and bool(HEX_COLOR.match(value))


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    if not is_hex_color(value):
        raise ValueError(f"not a #RRGGBB color: {value!r}")
    h = value[1:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def relative_luminance(value: str) -> float:
    """WCAG 2.x relative luminance of an sRGB hex color."""

    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: str, b: str) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(start: str, end: str, percent: float) -> str:
    """Blend `start` toward `end` by `percent` (0-100), rounding half up per
    channel: the same arithmetic as Omarchy's resolver, so derived shades match."""
    scaled = max(0, min(10000, round(percent * 100)))
    a, b = hex_to_rgb(start), hex_to_rgb(end)
    channels = ((x * (10000 - scaled) + y * scaled + 5000) // 10000 for x, y in zip(a, b))
    return "#" + "".join(f"{c:02X}" for c in channels)
