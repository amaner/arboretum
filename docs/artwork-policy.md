# Artwork policy

## Sources

- Prefer public-domain and CC0 assets: Wikimedia Commons, Biodiversity Heritage
  Library, Openverse and botanical literature.
- Check the license of the actual asset, not the host site's general license. A
  publicly viewable photograph is not permission to redistribute it.
- CC BY: accepted, with attribution. CC BY-SA: accepted, licensed separately and
  with its derivative obligations. NC and ND: not accepted. Custom stock
  licenses: reviewed individually.
- Original drawings and AI-assisted assets are accepted if their inputs and the
  provider's terms permit the intended use. Do not claim exclusive copyright in
  purely generated material, and label it as an artistic interpretation, not a
  scientific specimen record.

## Recording

Every file in `assets/` needs an `[[asset]]` entry in `provenance.toml`:

```toml
[[asset]]
file = "assets/silhouette.svg"
creator = "..."
source_url = "..."
license = "..."
sha256 = "..."          # sha256sum of the committed file
method = "original vector illustration"
modifications = ["traced with Potrace", "simplified paths"]
```

For AI-assisted assets also record provider, model, generation date, reference
sources and editing steps. Reproducibility starts with the accepted, versioned
asset; stochastic generation is not reproducible.

`TBD` values are allowed during development and fail `arboretum validate --release`.

## Processing

1. Record source, creator, license, retrieval date and checksum.
2. Compare morphology against reliable species references.
3. Crop, remove background, normalize tonal range.
4. Trace silhouettes with Potrace or by hand; VTracer for suitable multicolor sources.
5. Simplify paths without losing distinctive branching.
6. Keep fine engravings as high-resolution rasters if tracing destroys detail.
7. Assign semantic color roles to vector groups or raster masks.
8. Review visually before accepting.

## SVG rules

- SVG is the canonical format for silhouettes and composition templates.
- Keep a `viewBox`.
- No scripts, event handlers or external references (`href`, `src` or `url()`
  pointing outside the document). Validation rejects them.
- Silhouettes are a single flat color with a clean outline.
- Colors are semantic, never baked in. Ink uses `currentColor`. Shapes that must
  hide what lies behind them (engraving fills, plate background) use the class
  `paper`, defined in one `<style>` rule that the composer rewrites with the
  target background color.
- Polychrome exception, for species whose identity is a pattern of colors
  (Deglupta's bark): shapes use the classes `bark0`, `bark1`, ..., each defined
  in the same `<style>` element with a default fill. The composer rewrites them
  from the palette's optional `[dark.art] bark = [...]` list, in order, so the
  colors still come from the palette. Everything else stays one-ink.
- Two-tone exception, for species whose identity is a flower color
  (Illawarra): the palette's optional `[<mode>.art] ink` replaces the accent
  as the ink (`currentColor`), and shapes in the accent use the class `accent`
  (fill) or `accent-line` (stroke), each defined in the same `<style>` element
  with a default. The composer rewrites both from the palette's accent.
- Silhouettes are a single flat color, apart from these exceptions.

## Drawn by script

An asset may be drawn by a deterministic script in `species/<id>/art/`, as
Queñoa's are. The committed SVG is still the canonical asset. The script is its
source, recorded in `provenance.toml` as `source_url`, and
`tests/test_artwork.py` checks that it reproduces the SVG byte for byte. Style
references live in `species/<id>/reference/`, which Git ignores. They guide
composition only and are never traced, so the result can be CC0.
