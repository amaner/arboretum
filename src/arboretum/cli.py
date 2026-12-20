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

    p = sub.add_parser("render", help="render a wallpaper (PNG, or SVG with --svg)")
    p.add_argument("species")
    p.add_argument("--style", choices=("silhouette", "herbarium"), default="silhouette")
    p.add_argument("--size", default="3840x2160", type=parse_size, help="WIDTHxHEIGHT (default 3840x2160)")
    p.add_argument("--svg", action="store_true", help="write the composed SVG instead of a PNG")
    p.add_argument("-o", "--output", type=Path, help="output file (default: dist/<id>/<id>-<style>-<size>.png)")
    p.set_defaults(handler=cmd_render)

    p = sub.add_parser("build", help="build an installable theme package in dist/")
    p.add_argument("species", nargs="*", help="species ids (default with --all: every species)")
    p.add_argument("--all", action="store_true")
    p.add_argument("--target", choices=("omarchy", "cosmic"), required=True)
    p.add_argument("-o", "--output", type=Path, default=Path("dist"), help="output root (default: dist)")
    p.set_defaults(handler=cmd_build)

    p = sub.add_parser("readme", help="regenerate the README themes gallery and its images")
    p.add_argument("--check", action="store_true", help="only report whether the gallery is up to date")
    p.add_argument("--no-render", action="store_true", help="skip re-rendering the wallpaper previews")
    p.set_defaults(handler=cmd_readme)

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


def parse_size(value: str) -> tuple[int, int]:
    try:
        w, h = (int(v) for v in value.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"size must look like 3840x2160, not {value!r}") from None
    if not (16 <= w <= 16384 and 16 <= h <= 16384):
        raise argparse.ArgumentTypeError("each dimension must be between 16 and 16384")
    return w, h


def load_species(args: argparse.Namespace, sid: str, *, release: bool = False):
    d = args.species_dir / sid
    if not d.is_dir():
        print(f"error: no species directory {d}/", file=sys.stderr)
        return None
    report = validate_species(d, release=release)
    if report.species is None:
        print_report(report)
    return report.species


def cmd_render(args: argparse.Namespace) -> int:
    from .artwork.compose import compose
    from .artwork.rasterize import RasterizerMissing, rasterize

    species = load_species(args, args.species)
    if species is None:
        return EXIT_INVALID
    w, h = args.size
    svg = compose(species, args.style, w, h)
    ext = "svg" if args.svg else "png"
    out = args.output or Path("dist") / species.id / f"{species.id}-{args.style}-{w}x{h}.{ext}"
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.svg:
        out.write_text(svg, encoding="utf-8")
    else:
        try:
            rasterize(svg, out, w, h)
        except RasterizerMissing as exc:
            print(f"error: {exc}", file=sys.stderr)
            return EXIT_USAGE
    print(out)
    return EXIT_OK


def cmd_build(args: argparse.Namespace) -> int:
    if args.target != "omarchy":
        print(f"arboretum build: target {args.target!r} is not implemented yet", file=sys.stderr)
        return EXIT_USAGE
    from .artwork.rasterize import RasterizerMissing
    from .targets import omarchy

    ids = args.species or ([d.name for d in discover(args.species_dir)] if args.all else [])
    if not ids:
        print("arboretum build: name a species or pass --all", file=sys.stderr)
        return EXIT_USAGE
    status = EXIT_OK
    for sid in ids:
        species = load_species(args, sid, release=True)
        if species is None:
            status = EXIT_INVALID
            continue
        try:
            print(omarchy.build(species, args.output))
        except (RasterizerMissing, FileExistsError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return EXIT_USAGE
    return status


def cmd_readme(args: argparse.Namespace) -> int:
    from . import gallery
    from .artwork.rasterize import RasterizerMissing

    reports = validate_all(args.species_dir, release=True)
    failed = [r.species_id for r in reports if not r.ok]
    if failed:
        print(f"arboretum readme: not release-valid: {', '.join(failed)}; run `arboretum validate --release`", file=sys.stderr)
        return EXIT_INVALID
    species = sorted((r.species for r in reports), key=lambda s: s.name)
    root = args.species_dir.resolve().parent
    if args.check:
        problems = gallery.stale(root, species)
        for p in problems:
            print(f"stale: {p}")
        if problems:
            print("run `uv run arboretum readme` to update", file=sys.stderr)
            return EXIT_INVALID
        print("README gallery is up to date")
        return EXIT_OK
    try:
        for path in gallery.write(root, species, render=not args.no_render):
            print(path)
    except RasterizerMissing as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    return EXIT_OK


def not_implemented(args: argparse.Namespace) -> int:
    print(f"arboretum {args.command}: not implemented yet", file=sys.stderr)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
