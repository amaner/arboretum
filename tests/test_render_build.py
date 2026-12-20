"""Composer, colour mixing, and the Omarchy package."""

import re
import shutil
import tomllib

import pytest

from arboretum.artwork.compose import compose
from arboretum.cli import main
from arboretum.palette import mix
from arboretum.targets import omarchy
from arboretum.validate import validate_species

from .conftest import REPO, SPECIES_ROOT

needs_rsvg = pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="rsvg-convert not installed")


@pytest.fixture(scope="module")
def quenoa():
    return validate_species(SPECIES_ROOT / "quenoa").species


def nested_box(svg):
    m = re.search(r'<svg x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg)
    return tuple(float(v) for v in m.groups())


def test_mix_matches_omarchy_resolver():
    # Values produced by Omarchy 4.6.1's omarchy-theme-color for Queñoa.
    assert mix("#202925", "#000000", 25) == "#181F1C"
    assert mix("#202925", "#000000", 50) == "#101513"
    assert mix("#C17B50", "#000000", 50) == "#613E28"
    assert mix("#123456", "#FFFFFF", 0) == "#123456"


@pytest.mark.parametrize("size", [(1920, 1080), (3440, 1440), (1080, 1920), (5120, 2880)])
@pytest.mark.parametrize("style", ["silhouette", "herbarium"])
def test_compose_fits_canvas(quenoa, style, size):
    w, h = size
    svg = compose(quenoa, style, w, h)
    assert svg.startswith(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"')
    x, y, bw, bh = nested_box(svg)
    assert x >= -0.01 and y >= -0.01 and x + bw <= w + 0.01 and y + bh <= h + 0.01
    assert 'color="#C17B50"' in svg
    assert "currentColor" in svg  # resolved by the nested color attribute


def test_compose_resolves_paper_and_keeps_aspect(quenoa):
    svg = compose(quenoa, "herbarium", 3440, 1440)
    assert ".paper{fill:#202925}" in svg
    x, y, bw, bh = nested_box(svg)
    assert bw / bh == pytest.approx(1600 / 900, rel=1e-3)
    assert x > 0  # letterboxed on ultrawide


def test_compose_is_deterministic(quenoa):
    assert compose(quenoa, "silhouette", 2560, 1440) == compose(quenoa, "silhouette", 2560, 1440)


def test_colors_toml_matches_reference(quenoa):
    built = tomllib.loads(omarchy.colors_toml(quenoa))
    with open(REPO / "tests/fixtures/omarchy/reference/quenoa/colors.toml", "rb") as f:
        reference = tomllib.load(f)
    assert {k: str(v).upper() for k, v in built.items()} == {k: str(v).upper() for k, v in reference.items()}


def test_readme_has_palette_names_and_sources(quenoa):
    text = omarchy.readme(quenoa)
    assert "| background | Volcanic Obsidian | `#202925` |" in text
    assert "## Sources" in text and "## Install" in text


@needs_rsvg
def test_build_package(tmp_path, quenoa):
    pkg = omarchy.build(quenoa, tmp_path)
    assert pkg.name == "omarchy-quenoa-theme"
    names = sorted(p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file())
    assert names == [
        "README.md",
        "backgrounds/1-silhouette.png",
        "backgrounds/2-herbarium.png",
        "colors.toml",
        "manifest.toml",
    ]
    assert not list(pkg.rglob("*.lua")) and not (pkg / "vscode.json").exists()
    manifest = tomllib.loads((pkg / "manifest.toml").read_text())
    assert {f["path"] for f in manifest["file"]} == set(names) - {"manifest.toml"}
    # PNG header with the expected size.
    head = (pkg / "backgrounds/1-silhouette.png").read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(head[16:20], "big") == 3840 and int.from_bytes(head[20:24], "big") == 2160


def test_build_refuses_foreign_directory(tmp_path, quenoa):
    (tmp_path / "omarchy-quenoa-theme").mkdir()
    (tmp_path / "omarchy-quenoa-theme" / "precious.txt").write_text("keep me")
    with pytest.raises(FileExistsError):
        omarchy.build(quenoa, tmp_path)
    assert (tmp_path / "omarchy-quenoa-theme" / "precious.txt").exists()


@needs_rsvg
def test_cli_render(tmp_path):
    out = tmp_path / "w.png"
    root = ["--species-dir", str(SPECIES_ROOT)]
    assert main(root + ["render", "quenoa", "--style", "herbarium", "--size", "320x180", "-o", str(out)]) == 0
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    with pytest.raises(SystemExit):
        main(root + ["render", "quenoa", "--size", "huge"])


def test_cli_build_unimplemented_target(capsys):
    assert main(["--species-dir", str(SPECIES_ROOT), "build", "quenoa", "--target", "cosmic"]) == 2


def test_bark_colours_come_from_the_palette():
    from arboretum.artwork.compose import compose
    from arboretum.validate import validate_species

    from .conftest import SPECIES_ROOT

    s = validate_species(SPECIES_ROOT / "deglupta").species
    assert len(s.dark.bark) == 6
    svg = compose(s, "silhouette", 1920, 1080)
    for i, colour in enumerate(s.dark.bark):
        assert f".bark{i}{{fill:{colour}}}" in svg
    assert 'class="bark0"' in svg


def test_bark_list_is_validated(species_copy):
    from arboretum.validate import validate_species

    toml = species_copy / "palette.toml"
    toml.write_text(toml.read_text() + '\n[dark.art]\nbark = ["#123456"]\n')
    report = validate_species(species_copy)
    assert any("bark must be a list of 2-8 colors" in str(e) for e in report.errors)


def test_light_theme_build(tmp_path):
    s = validate_species(SPECIES_ROOT / "illawarra").species
    rows = {k: v for k, v, _ in omarchy.colors(s)}
    bg = s.primary.roles["background"]
    assert rows["mode"] == "light"
    # Light themes darken their panels only slightly, like Omarchy's stock light themes.
    assert rows["dark_background"] == mix(bg, "#000000", 5)
    assert rows["darker_background"] == mix(bg, "#000000", 10)
    pkg = omarchy.build(s, tmp_path)
    assert (pkg / "light.mode").is_file()
    assert 'mode = "light"' in (pkg / "manifest.toml").read_text()


def test_art_ink_and_accent_classes():
    s = validate_species(SPECIES_ROOT / "illawarra").species
    p = s.primary
    svg = compose(s, "herbarium", 1920, 1080)
    assert f'color="{p.ink}"' in svg
    assert f".accent{{fill:{p.roles['accent']}}}" in svg
    assert f".accent-line{{stroke:{p.roles['accent']}}}" in svg
    assert f".paper{{fill:{p.roles['background']}}}" in svg
