from arboretum.cli import main

from .conftest import SPECIES_ROOT


def test_list(capsys):
    assert main(["--species-dir", str(SPECIES_ROOT), "list"]) == 0
    assert "Polylepis tarapacana" in capsys.readouterr().out


def test_validate_exit_codes(capsys):
    root = ["--species-dir", str(SPECIES_ROOT)]
    assert main(root + ["validate", "quenoa"]) == 0
    assert main(root + ["validate", "quenoa", "--release"]) == 0
    assert main(root + ["validate", "no-such-tree"]) == 2


def test_unimplemented_commands_fail(capsys):
    assert main(["preview", "quenoa"]) == 2
    assert "not implemented" in capsys.readouterr().err


def test_notes(capsys):
    assert main(["--species-dir", str(SPECIES_ROOT), "notes", "quenoa"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# Queñoa\n")
    assert "3,400–5,013 m" in out
    assert "## Sources" in out and "doi.org/10.3897/phytokeys.203.83529" in out
