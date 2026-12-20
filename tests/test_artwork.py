"""Species artwork scripts are deterministic and reproduce the committed SVGs."""

import subprocess
import sys

import pytest

from .conftest import SPECIES_ROOT

ART = [
    ("quenoa", "silhouette.py", "silhouette.svg"),
    ("quenoa", "herbarium.py", "specimen.svg"),
    ("socotra", "silhouette.py", "silhouette.svg"),
    ("socotra", "herbarium.py", "specimen.svg"),
    ("ginkgo", "silhouette.py", "silhouette.svg"),
    ("ginkgo", "herbarium.py", "specimen.svg"),
    ("deglupta", "silhouette.py", "silhouette.svg"),
    ("deglupta", "herbarium.py", "specimen.svg"),
    ("illawarra", "silhouette.py", "silhouette.svg"),
    ("illawarra", "herbarium.py", "specimen.svg"),
]


@pytest.mark.parametrize("species,script,asset", ART)
def test_script_reproduces_asset(tmp_path, species, script, asset):
    out = tmp_path / asset
    subprocess.run(
        [sys.executable, "-I", str(SPECIES_ROOT / species / "art" / script), str(out)],
        check=True,
    )
    committed = SPECIES_ROOT / species / "assets" / asset
    assert out.read_bytes() == committed.read_bytes(), (
        f"{asset} is out of date: rerun art/{script} and update provenance.toml"
    )
