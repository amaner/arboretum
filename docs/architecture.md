# Architecture

```text
species metadata + palette + licensed source assets
                  |
            schema validation          (src/arboretum/validate.py)
                  |
         normalized species model      (src/arboretum/models.py)
           /                  \
 artwork renderer         target adapters
 (artwork/)               (targets/omarchy, targets/cosmic)
           \                  /
            package + manifest -> dist/
```

## Boundaries

- The core (`models`, `palette`, `validate`) knows no desktop paths.
- The renderer knows no terminal or desktop configuration.
- Adapters consume only the normalized `Species` and rendered wallpapers.
- Every transformation is deterministic for fixed inputs and pinned tool versions.

## Species data

Each `species/<id>/` holds:

| File | Purpose |
|---|---|
| `species.toml` | Names, taxonomy, elevation, morphology notes, asset paths, composition parameters, sourced facts and references |
| `palette.toml` | Semantic roles and ANSI colors; `[dark]` required, `[light]` optional |
| `provenance.toml` | One `[[asset]]` entry per artwork file: creator, source, license, checksum |
| `assets/` | Canonical SVG silhouettes and specimen artwork |

## Validation levels

`arboretum validate` reports every problem at once.

- **Always errors:** malformed TOML, wrong `schema_version`, missing fields or
  palette roles, invalid hex colors, ANSI arrays that are not exactly eight
  colors, out-of-range composition values, paths outside the species directory,
  unsafe SVG content, checksum mismatches, assets without a provenance entry.
- **Errors only with `--release`:** missing asset files and `TBD` provenance values.
- **Warnings:** contrast below 4.5:1 for `foreground` and `muted`, and below 3:1
  for accent and status colors, each measured against `background`.

## Status

Implemented: data model, validation, the `list`, `validate` and `notes` commands.
Stubs: renderer, `render`, `build`, `preview`, and both target adapters.
