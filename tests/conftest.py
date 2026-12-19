from __future__ import annotations

import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SPECIES_ROOT = REPO / "species"


@pytest.fixture
def species_copy(tmp_path: Path) -> Path:
    """A writable copy of the Queñoa species, for mutation tests."""
    dest = tmp_path / "species" / "quenoa"
    shutil.copytree(SPECIES_ROOT / "quenoa", dest)
    return dest
