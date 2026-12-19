from arboretum.cli import main

from .conftest import SPECIES_ROOT


def test_list(capsys):
    assert main(["--species-dir", str(SPECIES_ROOT), "list"]) == 0
    assert "Polylepis tarapacana" in capsys.readouterr().out


def test_validate_exit_codes(capsys):
    root = ["--species-dir", str(SPECIES_ROOT)]
    assert main(root + ["validate", "quenoa"]) == 0
    assert main(root + ["validate", "quenoa", "--release"]) == 1
    assert main(root + ["validate", "no-such-tree"]) == 2


def test_unimplemented_commands_fail(capsys):
    assert main(["render", "quenoa"]) == 2
    assert "not implemented" in capsys.readouterr().err
