"""Load and validate species directories, collecting actionable diagnostics.

Validation never stops at the first problem: it gathers every issue so a
contributor can fix them in one pass. A normalized `Species` is returned only
when there are no errors.

Two strictness levels:
- development (default): missing asset files and placeholder provenance are
  warnings, so a species can be worked on before its artwork exists.
- release: those become errors.
"""

from __future__ import annotations

import hashlib
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .models import Composition, Fact, PaletteVariant, Reference, Species
from .palette import (
    ANSI_LENGTH,
    REQUIRED_ROLES,
    TEXT_CONTRAST,
    TEXT_ROLES,
    UI_CONTRAST,
    UI_ROLES,
    contrast_ratio,
    is_hex_color,
)

SCHEMA_VERSION = 1
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
ANCHORS = ("center", "left", "right", "bottom")
PLACEHOLDER = "TBD"
REQUIRED_TEXT_FIELDS = ("id", "name", "scientific_name", "family", "region")
PROVENANCE_FIELDS = ("file", "creator", "source_url", "license", "sha256", "method")
FACT_MAX_CHARS = 320
STATUS_MAX_CHARS = 120
BARK_MAX = 8
PLATE_MAX_CHARS = 40

# Crude SVG safety screen; full sanitization happens at acquisition time.
SVG_SCRIPT = re.compile(r"<\s*script\b|\bon[a-z]+\s*=", re.IGNORECASE)
SVG_EXTERNAL_REF = re.compile(
    r"""(?:href|src)\s*=\s*["'](?!#|data:)[^"']+["']|url\(\s*["']?(?!#)[^)"']+""",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Issue:
    level: str  # "error" or "warning"
    file: str
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.file}: {self.message}"


@dataclass
class Report:
    species_id: str
    issues: list[Issue] = field(default_factory=list)
    species: Species | None = None

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors


def discover(species_root: Path) -> list[Path]:
    """Species directories under `species_root`, sorted by name."""
    if not species_root.is_dir():
        return []
    return sorted(p for p in species_root.iterdir() if p.is_dir() and not p.name.startswith("."))


def validate_species(directory: Path, *, release: bool = False) -> Report:
    directory = directory.resolve()
    report = Report(species_id=directory.name)
    v = _Validator(directory, report, release)
    v.run()
    return report


def validate_all(species_root: Path, *, release: bool = False) -> list[Report]:
    reports = [validate_species(d, release=release) for d in discover(species_root)]
    seen: dict[str, str] = {}
    for r in reports:
        if r.species is None:
            continue
        if r.species.id in seen:
            r.issues.append(
                Issue("error", "species.toml", f"id {r.species.id!r} is also used by {seen[r.species.id]}/")
            )
            r.species = None
        else:
            seen[r.species.id] = r.species_id
    return reports


class _Validator:
    def __init__(self, directory: Path, report: Report, release: bool) -> None:
        self.dir = directory
        self.report = report
        self.release = release

    # -- helpers ---------------------------------------------------------

    def error(self, file: str, message: str) -> None:
        self.report.issues.append(Issue("error", file, message))

    def warn(self, file: str, message: str) -> None:
        self.report.issues.append(Issue("warning", file, message))

    def release_issue(self, file: str, message: str) -> None:
        (self.error if self.release else self.warn)(file, message)

    def load_toml(self, name: str, *, required: bool = True) -> dict | None:
        path = self.dir / name
        if not path.is_file():
            if required:
                self.error(name, "file is missing")
            return None
        try:
            with path.open("rb") as f:
                return tomllib.load(f)
        except tomllib.TOMLDecodeError as exc:
            self.error(name, f"invalid TOML: {exc}")
            return None

    def check_schema_version(self, name: str, data: dict) -> bool:
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            self.error(name, f"schema_version must be {SCHEMA_VERSION}, found {version!r}")
            return False
        return True

    def confined_path(self, file: str, key: str, value: object) -> Path | None:
        if not isinstance(value, str) or not value:
            self.error(file, f"{key} must be a relative path string")
            return None
        rel = Path(value)
        if rel.is_absolute():
            self.error(file, f"{key} = {value!r} must be relative to the species directory")
            return None
        resolved = (self.dir / rel).resolve()
        if not resolved.is_relative_to(self.dir):
            self.error(file, f"{key} = {value!r} points outside the species directory")
            return None
        return resolved

    # -- checks ------------------------------------------------------------

    def run(self) -> None:
        if not SLUG.match(self.dir.name) or not self.dir.name.isascii():
            self.error(
                self.dir.name + "/",
                "directory name must be a lowercase ASCII slug (letters, digits, hyphens)",
            )

        meta = self.load_toml("species.toml")
        palette = self.load_toml("palette.toml")
        provenance = self.load_toml("provenance.toml")

        species_fields = self.check_species(meta) if meta is not None else None
        palettes = self.check_palette(palette) if palette is not None else None
        assets = species_fields["assets"] if species_fields else {}
        if provenance is not None:
            self.check_provenance(provenance, assets)

        if species_fields is not None and palettes is not None and self.report.ok:
            self.report.species = Species(directory=self.dir, palettes=palettes, **species_fields)

    def check_species(self, data: dict) -> dict | None:
        f = "species.toml"
        if not self.check_schema_version(f, data):
            return None

        fields: dict = {}
        for key in REQUIRED_TEXT_FIELDS:
            value = data.get(key)
            if not isinstance(value, str) or not value.strip():
                self.error(f, f"{key} is required and must be a non-empty string")
            else:
                fields[key] = value
        if "id" in fields and fields["id"] != self.dir.name:
            self.error(f, f"id {fields['id']!r} must match the directory name {self.dir.name!r}")

        morphology = data.get("morphology", {})
        if not isinstance(morphology, dict) or not all(isinstance(v, str) for v in morphology.values()):
            self.error(f, "[morphology] values must be strings")
            morphology = {}
        fields["morphology"] = dict(morphology)

        fields["assets"] = self.check_assets(data.get("assets", {}))
        fields["composition"] = self.check_composition(data.get("composition", {}))
        required = len(fields)

        authority = data.get("authority", "")
        if not isinstance(authority, str):
            self.error(f, "authority must be a string")
        else:
            fields["authority"] = authority
        status = data.get("status", "")
        if not isinstance(status, str) or len(status) > STATUS_MAX_CHARS or "\n" in status:
            self.error(f, f"status must be a single line of at most {STATUS_MAX_CHARS} characters")
        else:
            fields["status"] = status
        fields["elevation_m"] = self.check_elevation(data.get("elevation_m"))
        fields["references"] = self.check_references(data.get("reference", []))
        fields["facts"] = self.check_facts(data.get("fact", []), {r.id for r in fields["references"]})

        if required < len(REQUIRED_TEXT_FIELDS) + 3 or not self.report.ok:
            return None
        return fields

    def check_elevation(self, value: object) -> tuple[int, int] | None:
        if value is None:
            return None
        ok = (
            isinstance(value, list)
            and len(value) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) for v in value)
            and 0 <= value[0] <= value[1] <= 9000
        )
        if not ok:
            self.error("species.toml", f"elevation_m must be [min, max] whole metres within 0-9000, found {value!r}")
            return None
        return (value[0], value[1])

    def check_references(self, refs: object) -> tuple[Reference, ...]:
        f = "species.toml"
        if not isinstance(refs, list):
            self.error(f, "[[reference]] entries must be an array of tables")
            return ()
        out: list[Reference] = []
        seen: set[str] = set()
        for n, r in enumerate(refs, 1):
            label = f"[[reference]] #{n}"
            if not isinstance(r, dict):
                self.error(f, f"{label} must be a table")
                continue
            rid, citation, url = r.get("id"), r.get("citation"), r.get("url", "")
            if not isinstance(rid, str) or not SLUG.match(rid):
                self.error(f, f"{label} id must be a lowercase slug, found {rid!r}")
                continue
            if rid in seen:
                self.error(f, f"{label} id {rid!r} is used twice")
            seen.add(rid)
            if not isinstance(citation, str) or not citation.strip():
                self.error(f, f"{label} ({rid}) needs a citation")
                continue
            if not isinstance(url, str):
                self.error(f, f"{label} ({rid}) url must be a string")
                url = ""
            out.append(Reference(rid, citation, url))
        return tuple(out)

    def check_facts(self, facts: object, reference_ids: set[str]) -> tuple[Fact, ...]:
        f = "species.toml"
        if not isinstance(facts, list):
            self.error(f, "[[fact]] entries must be an array of tables")
            return ()
        out: list[Fact] = []
        for n, fact in enumerate(facts, 1):
            label = f"[[fact]] #{n}"
            if not isinstance(fact, dict):
                self.error(f, f"{label} must be a table")
                continue
            text, source = fact.get("text"), fact.get("source")
            verified, plate = fact.get("verified", False), fact.get("plate", "")
            if not isinstance(text, str) or not text.strip():
                self.error(f, f"{label} needs text")
                continue
            if len(text) > FACT_MAX_CHARS:
                self.warn(f, f"{label} is {len(text)} characters; keep facts under {FACT_MAX_CHARS}")
            if not isinstance(source, str) or source not in reference_ids:
                self.error(f, f"{label} source {source!r} does not match any [[reference]] id")
                continue
            if not isinstance(verified, bool):
                self.error(f, f"{label} verified must be true or false")
                continue
            if not verified:
                self.release_issue(f, f"{label} is not verified against its source yet")
            if not isinstance(plate, str) or len(plate) > PLATE_MAX_CHARS:
                self.error(f, f"{label} plate must be a string of at most {PLATE_MAX_CHARS} characters")
                continue
            out.append(Fact(text, source, verified, plate))
        return tuple(out)

    def check_assets(self, assets: object) -> dict[str, Path]:
        f = "species.toml"
        if not isinstance(assets, dict):
            self.error(f, "[assets] must be a table")
            return {}
        if "silhouette" not in assets:
            self.error(f, "[assets] must define silhouette")
        result: dict[str, Path] = {}
        for key, value in assets.items():
            path = self.confined_path(f, f"assets.{key}", value)
            if path is None:
                continue
            result[key] = path
            if not path.is_file():
                self.release_issue(f, f"assets.{key}: {value} does not exist yet")
            elif path.suffix.lower() == ".svg":
                self.check_svg(value, path)
        return result

    def check_svg(self, rel: str, path: Path) -> None:
        text = path.read_text(encoding="utf-8", errors="replace")
        if SVG_SCRIPT.search(text):
            self.error(rel, "SVG contains a script or event handler")
        if SVG_EXTERNAL_REF.search(text):
            self.error(rel, "SVG references an external resource")
        if "viewBox" not in text:
            self.warn(rel, "SVG has no viewBox; scaling may be unreliable")

    def check_composition(self, comp: object) -> Composition:
        f = "species.toml"
        if not isinstance(comp, dict):
            self.error(f, "[composition] must be a table")
            return Composition()
        defaults = Composition()
        scale = comp.get("subject_scale", defaults.subject_scale)
        anchor = comp.get("anchor", defaults.anchor)
        texture = comp.get("texture_intensity", defaults.texture_intensity)

        if not _is_number(scale) or not 0 < scale <= 1:
            self.error(f, f"composition.subject_scale must be in (0, 1], found {scale!r}")
            scale = defaults.subject_scale
        if anchor not in ANCHORS:
            self.error(f, f"composition.anchor must be one of {', '.join(ANCHORS)}, found {anchor!r}")
            anchor = defaults.anchor
        if not _is_number(texture) or not 0 <= texture <= 1:
            self.error(f, f"composition.texture_intensity must be in [0, 1], found {texture!r}")
            texture = defaults.texture_intensity
        return Composition(float(scale), anchor, float(texture))

    def check_palette(self, data: dict) -> dict[str, PaletteVariant] | None:
        f = "palette.toml"
        if not self.check_schema_version(f, data):
            return None
        if "dark" not in data and "light" not in data:
            self.error(f, "a [dark] or [light] palette is required")
        unknown = set(data) - {"schema_version", "dark", "light"}
        for key in sorted(unknown):
            self.error(f, f"unknown section [{key}]; expected [dark], [light] or both")

        variants: dict[str, PaletteVariant] = {}
        for mode in ("dark", "light"):
            section = data.get(mode)
            if section is None:
                continue
            variant = self.check_variant(mode, section)
            if variant is not None:
                variants[mode] = variant
        return variants or None

    def check_variant(self, mode: str, section: object) -> PaletteVariant | None:
        f = "palette.toml"
        if not isinstance(section, dict):
            self.error(f, f"[{mode}] must be a table")
            return None
        start = len(self.report.errors)

        roles: dict[str, str] = {}
        for role in REQUIRED_ROLES:
            if role not in section:
                self.error(f, f"[{mode}] is missing role {role!r}")
        names = self.check_names(mode, section.get("names", {}))
        for key, value in section.items():
            if key in ("ansi", "names", "art"):
                continue
            if not is_hex_color(value):
                self.error(f, f"[{mode}] {key} = {value!r} is not a #RRGGBB color")
            else:
                roles[key] = value

        ansi = section.get("ansi")
        normal: list[str] = []
        bright: list[str] = []
        if not isinstance(ansi, dict):
            self.error(f, f"[{mode}.ansi] is required with normal and bright arrays")
        else:
            normal = self.check_ansi(mode, "normal", ansi.get("normal"))
            bright = self.check_ansi(mode, "bright", ansi.get("bright"))

        bark, ink = self.check_art(mode, section.get("art", {}))

        if len(self.report.errors) > start:
            return None
        self.check_contrast(mode, roles)
        if ink and contrast_ratio(ink, roles["background"]) < UI_CONTRAST:
            self.warn(f, f"[{mode}.art] ink on background is {contrast_ratio(ink, roles['background']):.2f}:1, below the {UI_CONTRAST}:1 target")
        return PaletteVariant(roles=roles, ansi_normal=tuple(normal), ansi_bright=tuple(bright), names=names, bark=bark, ink=ink)

    def check_art(self, mode: str, art: object) -> tuple[tuple[str, ...], str]:
        """Optional artwork colours.

        `bark` fills shapes of class bark0, bark1, ... in order; `ink` replaces
        the accent as the artwork's line colour (shapes of class `accent` keep
        the accent).
        """
        f = "palette.toml"
        if not isinstance(art, dict):
            self.error(f, f"[{mode}.art] must be a table")
            return (), ""
        for key in sorted(set(art) - {"bark", "ink"}):
            self.error(f, f"[{mode}.art] unknown key {key!r}; expected bark or ink")
        ink = art.get("ink", "")
        if ink and not is_hex_color(ink):
            self.error(f, f"[{mode}.art] ink = {ink!r} is not a #RRGGBB color")
            ink = ""
        bark = art.get("bark", [])
        if not isinstance(bark, list) or not (bark == [] or 2 <= len(bark) <= BARK_MAX):
            self.error(f, f"[{mode}.art] bark must be a list of 2-{BARK_MAX} colors")
            return (), ink
        bad = [f"{i}: {c!r}" for i, c in enumerate(bark) if not is_hex_color(c)]
        if bad:
            self.error(f, f"[{mode}.art] bark has invalid colors ({', '.join(bad)})")
            return (), ink
        return tuple(bark), ink

    def check_names(self, mode: str, names: object) -> dict[str, str]:
        f = "palette.toml"
        if not isinstance(names, dict):
            self.error(f, f"[{mode}.names] must be a table of role = \"name\"")
            return {}
        out = {}
        for role, name in names.items():
            if role not in REQUIRED_ROLES:
                self.error(f, f"[{mode}.names] names unknown role {role!r}")
            elif not isinstance(name, str) or not name.strip():
                self.error(f, f"[{mode}.names] {role} must be a non-empty string")
            else:
                out[role] = name
        return out

    def check_ansi(self, mode: str, name: str, value: object) -> list[str]:
        f = "palette.toml"
        if not isinstance(value, list) or len(value) != ANSI_LENGTH:
            count = len(value) if isinstance(value, list) else "no"
            self.error(f, f"[{mode}.ansi] {name} must hold exactly {ANSI_LENGTH} colors, found {count}")
            return []
        bad = [f"{i}: {c!r}" for i, c in enumerate(value) if not is_hex_color(c)]
        if bad:
            self.error(f, f"[{mode}.ansi] {name} has invalid colors ({', '.join(bad)})")
            return []
        return list(value)

    def check_contrast(self, mode: str, roles: dict[str, str]) -> None:
        bg = roles["background"]
        for role, target in [(r, TEXT_CONTRAST) for r in TEXT_ROLES] + [(r, UI_CONTRAST) for r in UI_ROLES]:
            ratio = contrast_ratio(roles[role], bg)
            if ratio < target:
                self.warn(
                    "palette.toml",
                    f"[{mode}] {role} on background is {ratio:.2f}:1, below the {target}:1 target",
                )

    def check_provenance(self, data: dict, assets: dict[str, Path]) -> None:
        f = "provenance.toml"
        entries = data.get("asset", [])
        if not isinstance(entries, list):
            self.error(f, "[[asset]] entries must be an array of tables")
            return

        covered: set[Path] = set()
        for n, entry in enumerate(entries, 1):
            label = f"[[asset]] #{n}"
            if not isinstance(entry, dict):
                self.error(f, f"{label} must be a table")
                continue
            for key in PROVENANCE_FIELDS:
                if key not in entry or not isinstance(entry[key], str):
                    self.error(f, f"{label} is missing {key}")
            path = self.confined_path(f, f"{label} file", entry.get("file"))
            if path is None:
                continue
            covered.add(path)
            label = f"{label} ({entry['file']})"

            placeholders = [k for k in PROVENANCE_FIELDS if entry.get(k) == PLACEHOLDER]
            if placeholders:
                self.release_issue(f, f"{label} has placeholder values: {', '.join(placeholders)}")

            sha = entry.get("sha256")
            if path.is_file() and isinstance(sha, str) and sha != PLACEHOLDER:
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                if sha.lower() != actual:
                    self.error(f, f"{label} sha256 does not match the file (actual {actual})")

        for key, path in assets.items():
            if path not in covered:
                self.error(f, f"assets.{key} ({path.relative_to(self.dir)}) has no [[asset]] entry")


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)
