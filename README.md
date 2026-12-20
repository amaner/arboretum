# Arboretum

Desktop themes inspired by remarkable trees. Each theme pairs a botanically
motivated palette with a recognizable silhouette and restrained botanical artwork.

> **Status:** early development. Queñoa builds as an installable Omarchy theme.

## Species

| Theme | Species | Status |
|---|---|---|
| Queñoa | *Polylepis tarapacana* | Palette in daily use; silhouette and herbarium artwork v1 |

## Targets

- **Omarchy 3.3.0 – 4.6.1:** in progress. See [docs/omarchy-compatibility.md](docs/omarchy-compatibility.md).
- **COSMIC (Pop!_OS 24.04 LTS):** planned.

## Development

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run arboretum list
uv run arboretum validate quenoa --release
uv run arboretum render quenoa --style herbarium --size 3440x1440
uv run arboretum build quenoa --target omarchy     # -> dist/omarchy-quenoa-theme/
uv run arboretum notes quenoa
uv run pytest
```

Rendering needs `rsvg-convert` (librsvg). `build` only packages a species that
passes release validation: every asset present, provenance complete, every fact
verified. `preview` and the COSMIC target are not implemented yet.

Species artwork is drawn by deterministic scripts in `species/<id>/art/`; the
generated SVGs in `assets/` are committed, and a test checks that the scripts
reproduce them exactly.

## Layout

```text
species/<id>/        species.toml, palette.toml, provenance.toml, assets/
src/arboretum/       models, validation, CLI, artwork renderer, target adapters
tests/               unit tests, fixtures, golden snapshots
docs/                project plan, architecture, artwork policy, compatibility notes
```

The full charter is in [docs/project-plan.md](docs/project-plan.md).

## Licensing

Code is MIT-licensed (see [LICENSE](LICENSE)). Original artwork is intended to be
CC0 where rights permit; third-party assets keep their own licenses, recorded in
each species' `provenance.toml`.
