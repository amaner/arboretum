"""Keep the hand-built Queñoa reference theme in step with both Omarchy schemas
and with palette.toml, so the future adapter has a correct golden target."""

import tomllib
from pathlib import Path

from .conftest import REPO, SPECIES_ROOT

FIXTURES = REPO / "tests" / "fixtures" / "omarchy"
REFERENCE = FIXTURES / "reference" / "quenoa" / "colors.toml"

LEGACY_KEYS = {
    "accent", "cursor", "foreground", "background",
    "selection_foreground", "selection_background",
    "active_border_color", "active_tab_background",
    *(f"color{i}" for i in range(16)),
}


def load(path: Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)


def test_reference_has_every_461_key():
    stock = load(FIXTURES / "4.6.1" / "everforest" / "colors.toml")
    missing = set(stock) - set(load(REFERENCE))
    assert not missing


def test_reference_has_every_3x_key():
    assert not LEGACY_KEYS - set(load(REFERENCE))


def test_reference_matches_palette():
    ref = {k: v.upper() for k, v in load(REFERENCE).items()}
    dark = load(SPECIES_ROOT / "quenoa" / "palette.toml")["dark"]
    normal, bright = dark["ansi"]["normal"], dark["ansi"]["bright"]

    assert ref["accent"] == ref["orange"] == ref["active_border_color"] == dark["accent"]
    assert ref["background"] == dark["background"]
    assert ref["lighter_background"] == dark["surface"]
    assert ref["selection"] == ref["selection_background"] == dark["selection"]
    assert ref["foreground"] == ref["bright_foreground"] == ref["cursor"] == dark["foreground"]
    assert ref["dark_foreground"] == dark["muted"]
    assert ref["light_foreground"] == normal[7]
    assert ref["muted"] == bright[0]
    names = ["red", "green", "yellow", "blue", "magenta", "cyan"]
    for i, name in enumerate(names, 1):
        assert ref[name] == normal[i]
        assert ref[f"bright_{name}"] == bright[i]
    for i in range(8):
        assert ref[f"color{i}"] == normal[i]
        assert ref[f"color{i + 8}"] == bright[i]
