"""The README Themes gallery is generated from species data and kept current."""

import pytest

from arboretum import gallery
from arboretum.validate import validate_all, validate_species

from .conftest import REPO, SPECIES_ROOT


def all_species():
    reports = validate_all(SPECIES_ROOT, release=True)
    assert all(r.ok for r in reports)
    return sorted((r.species for r in reports), key=lambda s: s.name)


def test_readme_gallery_is_current():
    problems = gallery.stale(REPO, all_species())
    assert not problems, f"run `uv run arboretum readme`: {problems}"


def test_every_species_is_in_the_gallery():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    for s in all_species():
        assert f"### {s.name} · *{s.scientific_name}*" in readme
        assert s.status, f"{s.id}: set a one-line status in species.toml"


def test_palette_card_shows_every_role_name_and_value():
    s = validate_species(SPECIES_ROOT / "socotra").species
    svg = gallery.palette_svg(s)
    for role in gallery.SWATCH_ROLES:
        assert s.dark.roles[role].upper() in svg
    assert "Cinnabar" in svg and "<script" not in svg


def test_replace_section_needs_markers():
    with pytest.raises(ValueError):
        gallery.replace_section("# no markers here\n", "x")
    text = f"head\n{gallery.START}\nold\n{gallery.END}\ntail\n"
    assert gallery.replace_section(text, f"{gallery.START}\nnew\n{gallery.END}") == f"head\n{gallery.START}\nnew\n{gallery.END}\ntail\n"


def test_wrap_names():
    assert gallery.wrap("Volcanic Obsidian", 11) == ["Volcanic", "Obsidian"]
    assert gallery.wrap("Basalt", 11) == ["Basalt"]


def test_status_must_be_one_short_line(species_copy):
    toml = species_copy / "species.toml"
    toml.write_text(toml.read_text().replace('status = "', 'status = "' + "x" * 130, 1))
    report = validate_species(species_copy)
    assert any("status must be a single line" in str(e) for e in report.errors)
