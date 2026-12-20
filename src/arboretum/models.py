"""Normalized species model. Built only from data that passed validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PaletteVariant:
    roles: dict[str, str]
    ansi_normal: tuple[str, ...]
    ansi_bright: tuple[str, ...]
    names: dict[str, str] = field(default_factory=dict)  # role -> evocative name
    bark: tuple[str, ...] = ()  # optional artwork colours for `.barkN` shapes ([<mode>.art] bark)
    ink: str = ""  # optional artwork ink ([<mode>.art] ink); the accent when empty

    @property
    def art_ink(self) -> str:
        return self.ink or self.roles["accent"]


@dataclass(frozen=True)
class Composition:
    subject_scale: float = 0.65
    anchor: str = "center"
    texture_intensity: float = 0.0


@dataclass(frozen=True)
class Reference:
    id: str
    citation: str
    url: str = ""


@dataclass(frozen=True)
class Fact:
    text: str
    source: str  # a Reference id
    verified: bool
    plate: str = ""  # short form engraved on the herbarium plate, if any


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
    authority: str = ""
    status: str = ""  # one-line progress note, shown in the README gallery
    elevation_m: tuple[int, int] | None = None
    facts: tuple[Fact, ...] = ()
    references: tuple[Reference, ...] = ()

    @property
    def primary_mode(self) -> str:
        """The palette a theme is built from: dark when there is one, else light."""
        return "dark" if "dark" in self.palettes else "light"

    @property
    def primary(self) -> PaletteVariant:
        return self.palettes[self.primary_mode]

    @property
    def dark(self) -> PaletteVariant:
        return self.palettes["dark"]

    @property
    def light(self) -> PaletteVariant | None:
        return self.palettes.get("light")
