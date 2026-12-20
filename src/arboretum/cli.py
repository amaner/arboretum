"""Command-line interface (project plan, section 9).

Exit codes: 0 success, 1 validation failure, 2 usage error or unimplemented command.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .notes import natural_history
from .validate import Report, discover, validate_all, validate_species

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_USAGE = 2


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="arboretum", description="Botanical desktop themes.")
    parser.add_argument("--version", action="version", version=f"arboretum {__version__}")
    parser.add_argument(
        "--species-dir",
        type=Path,
        default=Path("species"),
        help="directory holding species definitions (default: ./species)",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    p = sub.add_parser("list", help="list species")
    p.set_defaults(handler=cmd_list)

    p = sub.add_parser("validate", help="check species data, assets, provenance and contrast")
    p.add_argument("species", nargs="*", help="species ids (default: all)")
    p.add_argument(
        "--release",
        action="store_true",
        help="treat missing assets and placeholder provenance as errors",
    )
    p.set_defaults(handler=cmd_validate)

    p = sub.add_parser("notes", help="print a species' natural-history note (Markdown)")
    p.add_argument("species")
    p.set_defaults(handler=cmd_notes)

    p = sub.add_parser("render", help="render artwork (not implemented yet)")
    p.add_argument("species")
    p.add_argument("--style", choices=("silhouette", "herbarium"), default="silhouette")
    p.add_argument("--size", default="2560x1440", help="WIDTHxHEIGHT")
    p.set_defaults(handler=not_implemented)

    p = sub.add_parser("build", help="build a target package (not implemented yet)")
    p.add_argument("species", nargs="?")
    p.add_argument("--all", action="store_true")
    p.add_argument("--target", choices=("omarchy", "cosmic"), required=True)
    p.set_defaults(handler=not_implemented)

    p = sub.add_parser("preview", help="palette and wallpaper contact sheet (not implemented yet)")
    p.add_argument("species")
    p.set_defaults(handler=not_implemented)

    return parser


def cmd_list(args: argparse.Namespace) -> int:
    dirs = discover(args.species_dir)
    if not dirs:
        print(f"no species found in {args.species_dir}/", file=sys.stderr)
        return EXIT_USAGE
    for report in (validate_species(d) for d in dirs):
        s = report.species
        if s is None:
            print(f"{report.species_id:<16} (invalid: run `arboretum validate {report.species_id}`)")
        else:
            print(f"{s.id:<16} {s.name:<16} {s.scientific_name}")
    return EXIT_OK


def cmd_validate(args: argparse.Namespace) -> int:
    root: Path = args.species_dir
    if args.species:
        reports = []
        for sid in args.species:
            d = root / sid
            if not d.is_dir():
                print(f"error: no species directory {d}/", file=sys.stderr)
                return EXIT_USAGE
            reports.append(validate_species(d, release=args.release))
    else:
        reports = validate_all(root, release=args.release)
        if not reports:
            print(f"no species found in {root}/", file=sys.stderr)
            return EXIT_USAGE

    for r in reports:
        print_report(r)
    return EXIT_OK if all(r.ok for r in reports) else EXIT_INVALID


def print_report(report: Report) -> None:
    status = "ok" if report.ok else "FAILED"
    counts = f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)"
    print(f"{report.species_id}: {status} ({counts})")
    for issue in report.errors + report.warnings:
        print(f"  {issue}")


def cmd_notes(args: argparse.Namespace) -> int:
    d = args.species_dir / args.species
    if not d.is_dir():
        print(f"error: no species directory {d}/", file=sys.stderr)
        return EXIT_USAGE
    report = validate_species(d)
    if report.species is None:
        print_report(report)
        return EXIT_INVALID
    print(natural_history(report.species), end="")
    return EXIT_OK


def not_implemented(args: argparse.Namespace) -> int:
    print(f"arboretum {args.command}: not implemented yet", file=sys.stderr)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
