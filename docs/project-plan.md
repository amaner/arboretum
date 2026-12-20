# Arboretum
## Botanical desktop themes — project charter and implementation plan

**Status:** Proposed initial architecture  
**First target:** Omarchy 3.3.0 – 4.6.1 (developed on 4.6.1; see `docs/omarchy-compatibility.md`)  
**Future target:** COSMIC on Pop!_OS 24.04 LTS  
**Reference species:** Queñoa (*Polylepis tarapacana*)

## 1. Vision

Arboretum is an open-source collection of desktop themes inspired by remarkable tree species. Each theme combines a botanically motivated color palette, recognizable tree silhouette, and restrained botanical artwork. The project should feel like a digital botanical atlas rather than a collection of unrelated desktop skins.

The underlying engine should turn curated species data and artwork into reproducible wallpapers and platform-specific themes. Adding a species should primarily be an artistic and botanical exercise, not repetitive configuration work.

### Goals

- Create beautiful, usable, individually recognizable themes.
- Generate minimalist silhouettes and botanical plates algorithmically from reusable assets.
- Maintain a canonical palette independent of desktop environment.
- Support deterministic builds, open provenance, and easy community contributions.
- Distribute installable Omarchy themes without requiring the generator at runtime.
- Preserve a clean path to COSMIC and editor themes.

### Non-goals for v1

- A graphical theme editor, hosted service, or runtime daemon.
- Fully automatic botanical identification or scientifically validated tree simulation.
- A new Hyprland binary plugin. These are desktop theme packages, not compositor extensions.
- Supporting every Linux desktop or generating all possible wallpaper sizes by default.

## 2. Creative direction

Every species should be recognizable even without its wallpaper. Derive colors from bark, foliage, reproductive structures, soil, and habitat. Preserve visual restraint and avoid forcing all species into the same green-and-brown aesthetic.

Four artwork families share a common visual grammar:

| Family | Composition | Priority |
|---|---|---|
| Silhouette | Single-color tree, generous negative space, no text | v1 |
| Herbarium | Fine botanical engraving, optional detail studies, restrained labels | v1 |
| Taxonomy | Editorial layout with binomial, family and habitat | v1.1 |
| Morphology | Abstract branching, venation, bark or reproductive geometry | Later |

Use a consistent typography system: italic serif for scientific names and a restrained sans-serif or monospace for metadata. Bundle fonts only when their licenses permit redistribution; otherwise document build dependencies. Default wallpapers should be quiet enough to work behind windows. Avoid gradients or texture in the initial silhouette unless they add clear value.

## 3. Reference theme: Queñoa

*Polylepis tarapacana* is a high-Andean tree of the rose family, associated with extreme elevations, slow growth, irregular branching and reddish exfoliating bark. The theme draws on the Altiplano's volcanic landscape, muted foliage and warm bark. Verify taxonomic and elevation metadata against botanical sources before publication.

### Semantic palette

| Role | Name | Hex |
|---|---|---|
| background | Volcanic Obsidian | `#202925` |
| surface | Basalt | `#29342E` |
| selection | Volcanic Ash | `#38443C` |
| accent | Weathered Copper | `#C17B50` |
| accent_bright | Fresh Bark | `#DEA17B` |
| secondary | Queñoa Sage | `#89977F` |
| foreground | Salt Flats | `#F4F2EB` |
| muted | Pumice | `#B2B8AA` |
| blue_muted | Andean Sky | `#3C596D` |
| info | Alpine Sky | `#83A9C0` |
| error | Warm Red | `#E49383` |
| warning | Alpine Gold | `#E3CA8C` |
| success | Bright Sage | `#B1C39B` |

### ANSI palette

| Index | Color | Normal | Bright (index + 8) |
|---|---|---|---|
| 0 | Black | `#38443C` | `#69786D` |
| 1 | Red | `#C47165` | `#E49383` |
| 2 | Green | `#89977F` | `#B1C39B` |
| 3 | Yellow | `#C7AD70` | `#E3CA8C` |
| 4 | Blue | `#7295AB` | `#9ABCD1` |
| 5 | Magenta | `#A48CA6` | `#C6A9C8` |
| 6 | Cyan | `#7CA9A0` | `#A0CDC2` |
| 7 | White | `#D5D9CF` | `#F4F2EB` |

Omarchy 4.x always sets ANSI 0 to `background` and ANSI 7 to `foreground`, so the values above for indices 0 and 7 take effect only on Omarchy 3.x. Choose the semantic `background`/`foreground` with that in mind.

These are starting values, not validated accessibility results. Keep copper for the logo and accents even if a brighter derivative is needed for small text. Validate selected text, terminal output, borders and error states independently. Do not require ANSI black to satisfy normal body-text contrast; test its actual uses.

### Artwork brief

- Silhouette: low, irregular, spreading canopy; twisted or multiple stems; asymmetrical branching; recognizable small foliage clusters. Avoid generic oak or acacia silhouettes.
- Default: copper silhouette on obsidian, centered, no lettering.
- Herbarium: monochromatic copper or pale ink engraving on obsidian; optional branch and bark detail studies; scientific name only after verification.
- Light artwork: dark bark ink on parchment. Illawarra (Flame and Porcelain) is the first light theme: a species may have only a `[light]` palette, and its artwork ink is set by `[light.art] ink`.

## 4. Architecture

```text
species metadata + palette + licensed source assets
                  |
            schema validation
                  |
         normalized species model
           /                  \
 artwork renderer         target adapters
 SVG -> raster            Omarchy / COSMIC
           \                  /
            package + manifest
                  |
          tests and release artifacts
```

The core has no knowledge of Omarchy paths. The renderer has no knowledge of terminal configuration. Target adapters consume normalized semantic tokens and generated wallpapers. All transformations should be deterministic for fixed inputs and tool versions.

### Repository layout

```text
arboretum/
  README.md
  LICENSE
  CONTRIBUTING.md
  pyproject.toml
  species/
    quenoa/
      species.toml
      palette.toml
      assets/
        silhouette.svg
        specimen.svg
      provenance.toml
  src/arboretum/
    cli.py
    models.py
    palette.py
    validate.py
    artwork/
      compose.py
      rasterize.py
      templates/
    targets/
      omarchy/
      cosmic/          # future adapter
  tests/
    fixtures/
    snapshots/
  docs/
    architecture.md
    artwork-policy.md
    omarchy-compatibility.md
  dist/               # generated; normally ignored by Git
```

Use a monorepo for development and optionally publish generated per-species repositories for Omarchy's installation workflow. Do not maintain hand-edited copies of generated configuration. Keep large source images out of Git when practical, using checksummed acquisition manifests or release assets; retain sufficient inputs to reproduce builds.

### Suggested implementation stack

Python 3.11+; standard-library TOML reading (`tomllib`), Pydantic or dataclasses with explicit validation, Jinja2 for configuration and SVG templates, Pillow for raster processing, resvg for SVG rasterization, pytest for tests. Pin tool versions. Potrace/VTracer and OpenCV are optional acquisition tools, not required runtime dependencies. Start with a simple CLI using argparse; adopt a larger CLI framework only if warranted.

## 5. Declarative data model

Example `species/quenoa/species.toml`:

```toml
schema_version = 1
id = "quenoa"
name = "Queñoa"
scientific_name = "Polylepis tarapacana"
family = "Rosaceae"
region = "Andean Altiplano"

[morphology]
growth_form = "irregular spreading"
trunk = "gnarled"
branching = "asymmetric"
foliage = "small compound evergreen"
bark = "exfoliating"

[assets]
silhouette = "assets/silhouette.svg"
specimen = "assets/specimen.svg"

[composition]
subject_scale = 0.65
anchor = "center"
texture_intensity = 0.0
```

Example `palette.toml`:

```toml
schema_version = 1
[dark]
background = "#202925"
surface = "#29342E"
selection = "#38443C"
foreground = "#F4F2EB"
muted = "#B2B8AA"
accent = "#C17B50"
accent_bright = "#DEA17B"
secondary = "#89977F"
info = "#83A9C0"
error = "#E49383"
warning = "#E3CA8C"
success = "#B1C39B"

[dark.ansi]
normal = ["#38443C", "#C47165", "#89977F", "#C7AD70", "#7295AB", "#A48CA6", "#7CA9A0", "#D5D9CF"]
bright = ["#69786D", "#E49383", "#B1C39B", "#E3CA8C", "#9ABCD1", "#C6A9C8", "#A0CDC2", "#F4F2EB"]
```

### Facts and natural history

Each species carries a few short, sourced facts that convey what makes it remarkable, without cluttering the desktop:

```toml
[[fact]]
text = "Grows higher than almost any other tree: from 3,400 m to just over 5,000 m ..."
plate = "3 400 – 5 013 m"     # optional short form engraved on the herbarium plate
source = "boza-kessler-2022"  # must match a [[reference]] id
verified = true               # release requires every fact to be verified

[[reference]]
id = "boza-kessler-2022"
citation = "Boza Espinoza, T. E. & Kessler, M. (2022). A monograph of the genus Polylepis (Rosaceae). PhytoKeys 203: 1-274."
url = "https://doi.org/10.3897/phytokeys.203.83529"
```

Facts appear in exactly three places, all read from this one record:

1. **The herbarium plate:** a caption with the binomial, authority, family and any `plate` text, plus a small engraved vignette when a species has a telling habitat fact (Queñoa: a volcano with its treeline at 5,013 m). The silhouette stays wordless.
2. **Palette names:** each role's name reflects the species' landscape.
3. **The theme README:** `arboretum notes <id>` prints a natural-history note with numbered sources, which the target build includes in each package.

There are no runtime widgets, notifications or hooks: themes stay passive.

Require unique ASCII slugs, valid hex colors, exactly eight colors per ANSI array, bounded composition parameters, and existing assets confined to the species directory. Allow optional light palettes and optional artwork details. Fail with actionable diagnostics when required inputs are missing. Keep scientific claims and references in metadata rather than hardcoding them into templates.

## 6. Artwork acquisition and provenance

Prioritize public-domain and CC0 assets. Search Wikimedia Commons, Biodiversity Heritage Library, Openverse and botanical literature. Verify the license on the actual asset, not the host site's general license. A photograph being publicly viewable is not permission to redistribute it.

Accept CC BY with attribution and CC BY-SA with appropriate separate licensing and derivative obligations. Avoid NC and ND assets and review custom stock licenses individually. Original drawings and AI-assisted botanical assets are acceptable if their source inputs and provider terms permit the intended use. Do not claim exclusive copyright in purely generated material. Label generated illustrations as artistic interpretations, not scientific specimen records.

### Asset processing

1. Record source, creator, license, retrieval date and checksum.
2. Inspect morphology and compare with reliable species references.
3. Crop, remove background and normalize tonal range.
4. Trace clean silhouettes using Potrace or manual vector editing; use VTracer for suitable multicolor sources.
5. Simplify paths without losing distinctive branching geometry.
6. Retain fine engravings as high-resolution raster images if tracing destroys detail.
7. Assign semantic color roles to vector groups or raster masks.
8. Review silhouette and illustration visually before accepting them.

Use SVG as canonical format for silhouettes and composition templates. Preserve `viewBox`, avoid external references and scripts, and resolve semantic color placeholders before rasterization. Sanitize contributed SVGs. For raster engravings, use luminance masks and recolor ink/background while preserving antialiasing.

Example provenance record:

```toml
[[asset]]
file = "assets/silhouette.svg"
creator = "TBD"
source_url = "TBD"
license = "TBD"
sha256 = "TBD"
method = "original vector illustration"
modifications = []
```

Placeholder values must fail release validation. For AI-assisted assets record provider/model, generation date, reference sources and editing steps where available. Do not imply that stochastic generation is reproducible; reproducibility starts with the accepted, versioned asset.

## 7. Wallpaper renderer

Render composition templates into SVG, then rasterize using pinned resvg. Use a logical coordinate system with safe margins, aspect-ratio-aware layout and `contain` scaling for subjects. Do not stretch botanical geometry. A silhouette should be a single flat color with a clean outline. Herbarium layouts may include a main specimen, optional detail insets and restrained labels. Omit unavailable details rather than inventing them.

Initial presets:

| Preset | Dimensions | Purpose |
|---|---|---|
| FHD | 1920 × 1080 | Standard desktop |
| QHD | 2560 × 1440 | Default development |
| UHD | 3840 × 2160 | High-resolution desktop |
| 5K | 5120 × 2880 | Optional master |
| Ultrawide | 3440 × 1440 | Optional wide layout |

Support arbitrary dimensions later, including portrait. Ship a small curated set (initially two wallpapers at one useful resolution) rather than every Cartesian combination. Offer other variants as generated downloads. Use PNG for crisp flat artwork, optionally lossless WebP if supported by the target. Use high-quality JPEG/WebP for textured imagery only after visual comparison. Avoid unnecessary upscaling of raster source material.

The same silhouette asset can generate a wallpaper, repository logo, thumbnail and palette preview. Test at favicon scale; use a simplified mark if necessary.

## 8. Omarchy integration (3.3.0 – 4.6.1)

**Compatibility findings (2026-12-19):** The theme contract has been traced through every release tag; details are in `docs/omarchy-compatibility.md`. In short:

- 3.3.0 introduced `colors.toml` with ANSI-style keys (`color0`–`color15`, `accent`, `cursor`, `selection_*`). 4.0.0 switched to semantic keys (`mode`, `red`, `bright_red`, `dark_background`, …) and still accepts the ANSI keys.
- One `colors.toml` containing both key sets, plus `backgrounds/`, works from 3.3.0 to 4.6.1. Template rendering was checked for 3.3.0, 3.8.4 and 4.6.1; installing and switching the theme has not been tested on 3.x.
- Releases before 3.3.0 need a config file for each app and are out of scope.
- 4.0.0 (2026-08-14) replaced Waybar, Walker, Mako, SwayOSD, hyprlock and hypridle with a Quickshell-based Omarchy shell, and moved Hyprland config to Lua. Hyprland is still the compositor. A theme package is unaffected, because the shell is themed from `colors.toml`.
- From 4.5.0, themes installed from a git repository have `*.lua` files, terminal configs and `vscode.json` stripped out. Packages ship none of them.

**Remaining gate:** Install and switch the theme on each version in the test matrix in the compatibility document before claiming support for it.

Start with read-only discovery:

```bash
printf '%s\n' "$HOME"
ls -la ~/.config/omarchy ~/.local/share/omarchy 2>/dev/null
find ~/.config/omarchy ~/.local/share/omarchy -maxdepth 4 \
  -iname '*theme*' -print 2>/dev/null
compgen -c | grep '^omarchy-.*theme' | sort -u
```

If using a shell without `compgen`, run the last command in Bash. Inspect a bundled dark theme and the discovered theme installer/switcher scripts. Record the version or commit of the installed distribution where available. Compare with the corresponding upstream release at https://github.com/omacom/omarchy (formerly `basecamp/omarchy`, which redirects).

`docs/omarchy-compatibility.md` records the following (most items are now filled in):

- Theme root and discovery rules; allowed naming and repository conventions.
- Required and optional files, palette schema and color syntax.
- Whether application configurations are generated by Omarchy from a central palette or must be supplied separately.
- Wallpaper formats, directory naming and selection behavior.
- Supported terminal, compositor, bar, launcher, notifications, lock screen and editor integrations.
- Installation, switching, reload and rollback commands.
- Differences across verified 4.x releases.

Use the native central palette contract: the adapter emits only the combined `colors.toml`, `backgrounds/`, and `light.mode` for light themes. Do not generate application-specific files: on any version, a shipped file replaces the one Omarchy generates. Do not override unrelated user settings. Map semantic roles to actual target keys in a versioned adapter, and maintain fixtures from a known-good theme (respect upstream licensing).

### Manual reference implementation first

Copy a known-good bundled theme into a separate user theme directory using the verified workflow. Recolor only its theme-specific values and add the initial wallpaper. Test switching to Queñoa and back. Once this works, encode the observed contract in the generator. This avoids building an abstraction around a guessed configuration format.

### Packaging and installation

Generate one self-contained installable theme directory per species and supported target version. Use the native Omarchy installation mechanism where possible. If upstream expects one repository per theme, publish generated mirrors from CI. Avoid destructive shell installers and remote scripts requiring root. Any custom installer must be opt-in, preserve existing files, validate destinations, and provide a rollback path. Test on a disposable environment or separate user account before publishing.

## 9. CLI contract (proposed)

```bash
arboretum list
arboretum validate quenoa
arboretum render quenoa --style silhouette --size 3840x2160
arboretum render quenoa --style herbarium --size 3440x1440
arboretum build quenoa --target omarchy            # one package for 3.3.0 – 4.6.1
arboretum build --all --target omarchy
arboretum preview quenoa
```

Commands above are interfaces to implement, not existing tools. `validate` checks schemas, assets, provenance and contrast. `render` writes artwork without touching desktop configuration. `build` produces an installable package in `dist/`; `preview` produces a static palette and wallpaper contact sheet. Return nonzero exit codes on failure. Keep installation separate from build.

## 10. Quality and testing

- Unit tests: palette parsing, role mapping, ANSI order, path safety, metadata and provenance validation.
- Renderer tests: dimensions, aspect ratio, subject containment, exact flat colors, deterministic output under pinned versions.
- Golden tests: generated configuration and representative SVGs; raster comparisons with tolerance when appropriate.
- Contrast: WCAG relative luminance ratio as a practical heuristic; aim for 4.5:1 normal text and 3:1 large text or meaningful UI boundaries. Report exceptions by role, not only aggregate scores. Test terminal combinations visually, including red/green distinction and selections.
- Integration: compare package structure to verified Omarchy fixtures; smoke-test theme switching, terminal, bar, launcher, notifications, lock screen and wallpaper on actual installation where applicable.
- Release: verify licenses, checksums, no missing assets, no external SVG references, no absolute user paths and no credentials.

CI should build and validate on pull requests, publish previews as artifacts, and publish versioned packages on release tags. Desktop visual testing remains manual initially. Do not claim compatibility with untested versions.

## 11. COSMIC and other targets

COSMIC on Pop!_OS 24.04 LTS is the next desktop target. Export a real theme from the installed COSMIC settings and inspect its RON structure and import mechanism. Determine separately how wallpaper and COSMIC Terminal settings are applied. Do not assume that importing a color theme also installs wallpapers or terminal settings.

Reuse species, palette, artwork and validation unchanged. Add a COSMIC adapter and compatibility fixtures only after Queñoa is working on Omarchy. Later, add VS Code, Neovim or terminal-specific adapters independently. Avoid coupling these to the desktop target.

## 12. Future species

| Species | Theme | Distinctive direction |
|---|---|---|
| *Dracaena cinnabari* | Socotra | Umbrella canopy, crimson, sandstone, turquoise |
| *Pinus longaeva* | Bristlecone | Twisted wood, amber, silver, slate |
| *Adansonia grandidieri* | Baobab | Massive trunk, ochre, twilight violet |
| *Sequoiadendron giganteum* | Sequoia | Cinnamon, deep green, cream |
| *Ginkgo biloba* | Ginkgo | Fan leaves, gold, jade, charcoal |
| *Corymbia aparrerinja* | Ghost Gum | Chalk, eucalyptus, desert red |
| *Jacaranda mimosifolia* | Jacaranda | Lavender, indigo, muted green |
| *Eucalyptus deglupta* | Rainbow | Emerald, burgundy, orange, teal |
| *Wollemia nobilis* | Wollemi | Chocolate, fern, mist |
| *Araucaria araucana* | Monkey Puzzle | Geometric branching, pine, bronze |
| *Yucca brevifolia* | Joshua | Desert sand, olive, midnight blue |

Choose Socotra second: its canopy geometry and palette differ dramatically from Queñoa, making it an excellent test of species independence.

### Procedural morphology (later research)

Explore seeded stochastic branching, L-systems, taper and curvature functions, canopy envelopes and foliage clustering. Treat parameters as artistic models, not validated botanical simulations. Generate reproducible variants and compare against curated reference silhouettes. Keep curated artwork as the default until procedural outputs are convincing. Avoid spending the initial project on a general-purpose tree simulator.

## 13. Roadmap and acceptance gates

| Milestone | Work | Done when |
|---|---|---|
| M0 — Discovery | Initialize repo, inspect Omarchy, record contract | Known-good theme and installation workflow documented |
| M1 — Queñoa | Palette, original silhouette, manual theme | Theme switches correctly and is pleasant to use |
| M2 — Artwork | Licensed specimen, two SVG layouts, rasterizer | Silhouette and herbarium wallpapers render at FHD/UHD/ultrawide |
| M3 — Generator | Schema, CLI, adapter, validation | Clean checkout builds equivalent Queñoa package |
| M4 — Second species | Socotra assets and palette | Builds without species-specific renderer code |
| M5 — Public release | README, previews, CI, licensing, installation | A new user can install and revert using documented steps |
| M6 — COSMIC | Inspect RON export, implement adapter | Same species builds and imports on Pop!_OS 24.04 |
| M7 — Expansion | Taxonomy, morphology, more species | New themes require mostly declarative data and artwork |

No schedule is imposed: this is a personal open-source project. Each milestone should be enjoyable and independently useful.

## 14. First development session

- [x] Create the `arboretum` repository (name availability not checked).
- [x] Add this plan under `docs/` and create a short README.
- [x] Trace the Omarchy theme contract across releases (`docs/omarchy-compatibility.md`).
- [x] Save a known-good 4.6.1 theme fixture (`tests/fixtures/omarchy/4.6.1/`).
- [ ] Set up a 3.x test VM.
- [x] Create Queñoa species and palette TOML files.
- [x] Obtain or draw a botanically credible silhouette with documented rights (`species/quenoa/art/silhouette.py`, CC0).
- [ ] Render copper-on-obsidian wallpaper at native monitor resolution.
- [x] Build the manual Queñoa theme from the verified contract (`~/.config/omarchy/themes/quenoa`, interim photo backgrounds; reference palette in `tests/fixtures/omarchy/reference/quenoa/`).
- [x] Collect candidate source images with licenses and checksums (`species/quenoa/sources.toml`).
- [x] Use it for a normal coding session and refine contrast and colors (2026-12-19, Omarchy 4.6.1: VS Code, terminal, Chromium, system monitor and others look good; no palette changes needed. Interim photo background to be replaced by Arboretum artwork).
- [x] Draw the first herbarium plate (`species/quenoa/art/herbarium.py`, CC0). The composer template is still to come.
- [x] Extract reusable code only after the manual reference theme works: `arboretum build quenoa --target omarchy` reproduces the hand-built theme (identical `colors.toml`, matching wallpapers).

## 15. Licensing and community

Proposed: MIT for original software; CC0 for original artwork where rights permit, with separately documented third-party licenses. Include an asset manifest and attribution file in distributed packages. Contributors must identify sources and confirm redistribution rights. Provide a species submission template, screenshots, palette previews, and a short natural-history note in each theme README. Review botanical accuracy and visual usability as well as code quality.

## 16. Open decisions and limitations

- Arboretum is a working name, not a checked repository or trademark name.
- The Omarchy contract has been traced in the source for 3.3.0 – 4.6.1, but no package has been installed and switched yet, so all versions are still unverified. Support for releases before 3.3.0 is declined. A standalone adapter for plain Hyprland and other distributions, reusing Omarchy's MIT-licensed templates, is a possible later target.
- The Queñoa palette is proposed and has not yet been contrast-tested.
- No botanical source assets have been acquired or licensed by this plan; no theme package or artwork has been generated yet.
- Python, SVG/resvg, MIT/CC0 and the monorepo layout are recommended defaults, not irreversible commitments.
- COSMIC import/export details need verification on the actual Pop!_OS installation.

**Guiding principle:** Build a beautiful first theme, then automate the process that made it beautiful.
