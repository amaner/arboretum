from pathlib import Path

from arboretum.validate import validate_all, validate_species

from .conftest import SPECIES_ROOT


def messages(report):
    return [str(i) for i in report.issues]


def write(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text, old
    path.write_text(text.replace(old, new, 1))


def test_quenoa_valid_in_development():
    report = validate_species(SPECIES_ROOT / "quenoa")
    assert report.ok, messages(report)
    s = report.species
    assert s.id == "quenoa"
    assert s.scientific_name == "Polylepis tarapacana"
    assert s.dark.roles["accent"] == "#C17B50"
    assert len(s.dark.ansi_normal) == len(s.dark.ansi_bright) == 8
    assert s.light is None
    assert s.composition.subject_scale == 0.82


def test_quenoa_passes_release():
    report = validate_species(SPECIES_ROOT / "quenoa", release=True)
    assert report.ok, messages(report)
    assert not report.warnings, messages(report)


def test_missing_asset_and_placeholders_fail_release(species_copy):
    (species_copy / "assets" / "specimen.svg").unlink()
    text = (species_copy / "provenance.toml").read_text()
    (species_copy / "provenance.toml").write_text(text.replace('license = "CC0-1.0"', 'license = "TBD"', 1))
    assert validate_species(species_copy).ok
    report = validate_species(species_copy, release=True)
    joined = "\n".join(messages(report))
    assert "does not exist yet" in joined
    assert "placeholder values: license" in joined


def test_ansi_must_have_eight_colors(species_copy):
    write(species_copy / "palette.toml", '"#D5D9CF"]', "]")
    report = validate_species(species_copy)
    assert not report.ok
    assert any("exactly 8 colors, found 7" in m for m in messages(report))


def test_invalid_hex_reported(species_copy):
    write(species_copy / "palette.toml", 'accent = "#C17B50"', 'accent = "copper"')
    report = validate_species(species_copy)
    assert any("accent = 'copper' is not a #RRGGBB color" in m for m in messages(report))


def test_missing_role_reported(species_copy):
    write(species_copy / "palette.toml", 'success = "#B1C39B"', "")
    report = validate_species(species_copy)
    assert any("missing role 'success'" in m for m in messages(report))


def test_asset_path_must_stay_inside_species(species_copy):
    write(species_copy / "species.toml", '"assets/silhouette.svg"', '"../../etc/passwd"')
    report = validate_species(species_copy)
    assert any("outside the species directory" in m for m in messages(report))


def test_composition_bounds(species_copy):
    write(species_copy / "species.toml", "subject_scale = 0.82", "subject_scale = 1.5")
    write(species_copy / "species.toml", 'anchor = "left"', 'anchor = "middle"')
    report = validate_species(species_copy)
    text = "\n".join(messages(report))
    assert "subject_scale must be in (0, 1]" in text
    assert "anchor must be one of" in text


def test_id_must_match_directory(species_copy):
    write(species_copy / "species.toml", 'id = "quenoa"', 'id = "socotra"')
    report = validate_species(species_copy)
    assert any("must match the directory name" in m for m in messages(report))


def test_unsafe_svg_rejected(species_copy):
    (species_copy / "assets" / "silhouette.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
        '<image href="https://example.com/x.png"/><script>alert(1)</script></svg>'
    )
    report = validate_species(species_copy)
    text = "\n".join(messages(report))
    assert "script" in text
    assert "external resource" in text


def test_checksum_mismatch_detected(species_copy):
    svg = species_copy / "assets" / "silhouette.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"/>')
    report = validate_species(species_copy)
    assert any("sha256 does not match" in m for m in messages(report))


def test_low_contrast_is_a_warning(species_copy):
    write(species_copy / "palette.toml", 'muted = "#B2B8AA"', 'muted = "#2A332E"')
    report = validate_species(species_copy)
    assert report.ok
    assert any("muted on background" in str(w) for w in report.warnings)


def test_duplicate_ids_across_species(species_copy):
    twin = species_copy.parent / "quenoa-2"
    twin.mkdir()
    for name in ("species.toml", "palette.toml", "provenance.toml"):
        (twin / name).write_text((species_copy / name).read_text())
    reports = {r.species_id: r for r in validate_all(species_copy.parent)}
    assert reports["quenoa"].ok
    assert not reports["quenoa-2"].ok


def test_quenoa_facts_and_references_load():
    s = validate_species(SPECIES_ROOT / "quenoa").species
    assert s.elevation_m == (3400, 5013)
    assert s.authority == "Phil."
    assert s.facts and all(f.verified and f.source == "boza-kessler-2022" for f in s.facts)
    assert s.facts[0].plate == "3 400 – 5 013 m"
    assert s.references[0].url.startswith("https://doi.org/")


def test_fact_needs_a_known_source(species_copy):
    write(species_copy / "species.toml", 'source = "boza-kessler-2022"', 'source = "hearsay"')
    report = validate_species(species_copy)
    assert any("does not match any [[reference]] id" in m for m in messages(report))


def test_unverified_fact_fails_release_only(species_copy):
    write(species_copy / "species.toml", 'source = "boza-kessler-2022"\nverified = true', 'source = "boza-kessler-2022"\nverified = false')
    assert validate_species(species_copy).ok
    report = validate_species(species_copy, release=True)
    assert any("not verified against its source" in m for m in messages(report))


def test_elevation_bounds(species_copy):
    write(species_copy / "species.toml", "elevation_m = [3400, 5013]", "elevation_m = [5013, 3400]")
    report = validate_species(species_copy)
    assert any("elevation_m must be" in m for m in messages(report))


def test_socotra_is_release_ready():
    report = validate_species(SPECIES_ROOT / "socotra", release=True)
    assert report.ok, [str(e) for e in report.errors]
    s = report.species
    assert s.elevation_m == (300, 1480)
    assert s.authority == "Balf.f."
    assert all(f.verified for f in s.facts)


def test_ginkgo_is_release_ready():
    report = validate_species(SPECIES_ROOT / "ginkgo", release=True)
    assert report.ok, [str(e) for e in report.errors]
    s = report.species
    assert s.authority == "L."
    assert s.elevation_m is None
    assert {r.id for r in s.references} == {"gymnosperm-db", "wang-2020"}


def test_deglupta_is_release_ready():
    report = validate_species(SPECIES_ROOT / "deglupta", release=True)
    assert report.ok, [str(e) for e in report.errors]
    s = report.species
    assert s.authority == "Blume"
    assert s.elevation_m == (0, 1800)
    assert s.dark.bark[0] == "#A9D6BA"


def test_illawarra_is_a_light_only_theme():
    report = validate_species(SPECIES_ROOT / "illawarra", release=True)
    assert report.ok and not report.warnings, report.format()
    s = report.species
    assert s.authority == "(A.Cunn. ex G.Don) F.Muell."
    assert set(s.palettes) == {"light"} and s.primary_mode == "light"
    assert s.primary.ink == "#5A4A42" and s.primary.art_ink == "#5A4A42"


def test_a_palette_needs_dark_or_light(species_copy):
    toml = species_copy / "palette.toml"
    toml.write_text("schema_version = 1\n")
    report = validate_species(species_copy)
    assert any("a [dark] or [light] palette is required" in str(e) for e in report.errors)


def test_art_ink_must_be_a_colour(species_copy):
    toml = species_copy / "palette.toml"
    toml.write_text(toml.read_text() + '\n[dark.art]\nink = "sepia"\n')
    report = validate_species(species_copy)
    assert any("ink = 'sepia' is not a #RRGGBB color" in str(e) for e in report.errors)
