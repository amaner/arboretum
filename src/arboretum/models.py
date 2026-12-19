"""Normalized species model. Built only from data that passed validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PaletteVariant:
    roles: dict[str, str]
    ansi_normal: tuple[str, ...]
    ansi_bright: tuple[str, ...]


@dataclass(frozen=True)
class Composition:
    subject_scale: float = 0.65
    anchor: str = "center"
    texture_intensity: float = 0.0


@dataclass(frozen=True)
class Species:
    id: str
    name: str
    scientific_name: str
    family: str
    region: str
    directory: Path
    morphology: dict[str, str] = field(default_factory=dict)
    assets: dict[str, Path] = field(default_factory=dict)
    composition: Composition = field(default_factory=Composition)
    palettes: dict[str, PaletteVariant] = field(default_factory=dict)

    @property
    def dark(self) -> PaletteVariant:
        return self.palettes["dark"]

    @property
    def light(self) -> PaletteVariant | None:
        return self.palettes.get("light")
