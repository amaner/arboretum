# Contributing to Arboretum

Thanks for helping grow the collection. A new species should be mostly an artistic
and botanical exercise: data files and artwork, not new code.

## Adding a species

1. Create `species/<id>/` with a lowercase ASCII id (letters, digits, hyphens).
2. Add `species.toml` and `palette.toml`, using `species/quenoa/` as the reference.
3. Add artwork under `assets/` and describe every file in `provenance.toml`.
4. Run `uv run arboretum validate <id> --release` and fix every reported problem.
5. Set a one-line `status` in `species.toml`, then run `uv run arboretum readme`.
   It adds the species to the README's Themes gallery and renders its previews
   into `docs/gallery/`. Commit those with the species.

## Keeping the README current

The README's Themes gallery is generated from species data, so it changes with
the themes. Whenever a theme's palette, artwork, facts or progress changes, update
its `status` if needed and run `uv run arboretum readme`. A test
(`arboretum readme --check`) fails while the gallery is out of date.

## Artwork rights

- Prefer public-domain and CC0 sources. CC BY and CC BY-SA are acceptable with
  attribution and the obligations those licenses carry. NC and ND assets are not.
- Check the license of the specific asset, not the hosting site's general license.
  A publicly viewable photo is not permission to redistribute it.
- Record source, creator, license, retrieval date, checksum and modifications.
- AI-assisted artwork is allowed if the provider's terms permit it. Record the
  provider and model, and label it as an artistic interpretation, not a specimen
  record.
- SVGs must not contain scripts or external references.

See [docs/artwork-policy.md](docs/artwork-policy.md) for details.

## Botanical accuracy

Scientific names, families, ranges and other claims belong in `species.toml`, with
a reference. Reviewers check botanical accuracy and visual usability as well as code.

## Code

- Python 3.11+, standard library first. Run `uv run pytest` before opening a pull
  request.
- Keep the core free of desktop-specific paths; those live in `src/arboretum/targets/`.
- Generated output goes in `dist/` and is never committed.
