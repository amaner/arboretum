# Omarchy compatibility

**Status:** Researched against the Omarchy source; on a live system, tested only on 4.6.1
**Supported range (proposed):** Omarchy 3.3.0 through 4.6.1
**Last checked:** 2026-12-19, against tags in https://github.com/omacom/omarchy

This page explains what an Arboretum theme package has to look like to work on each
Omarchy release. Notes come from the release tags of the upstream source.
Only 4.6.1 has been checked on a real installation. Do not claim support for a
version until a package has been installed and switched on that version.

## Summary

- One package works from **3.3.0 to 4.6.1**: a `colors.toml` that holds both palette
  schemas, plus a `backgrounds/` directory. Ship nothing else.
- Releases before 3.3.0 have no `colors.toml` and are out of scope.
- Omarchy still uses Hyprland as its compositor. The 4.0 shell change replaced the
  surrounding tools, and it changes nothing an Arboretum package ships.

## Version history

| Releases | Dates | Theme contract |
|---|---|---|
| 1.x – 3.2.3 | 2025-07 – 2025-12-15 | No `colors.toml`. A theme ships a config file for each app: `alacritty.toml`, `waybar.css`, `hyprland.conf`, `mako.ini`, `walker.css`, `swayosd.css`, `hyprlock.conf`, `btop.theme`, `neovim.lua`, `vscode.json`, `icons.theme`, and others. |
| 3.3.0 – 3.3.3 | 2026-01-07 – 2026-01-08 | First `colors.toml`, with ANSI-style keys. Also uses `active_border_color` and `active_tab_background`. |
| 3.4.0 – 3.8.4 | 2026-02-26 – 2026-07-21 | The two 3.3-only keys were dropped. Templates were added for the keyboard backlight, Obsidian, Helix, gum and foot. |
| 4.0.0 – 4.0.6 | 2026-08-14 – 2026-10-19 | The "Quattro" release. A Quickshell-based Omarchy shell replaces Waybar, Walker, Mako, SwayOSD, hyprlock and hypridle. Hyprland config moves to Lua (`hyprland.lua.tpl`). `colors.toml` switches to semantic keys, and ANSI keys are still accepted. Neovim, VS Code and the shell's own settings (`shell.toml`) are now generated from the palette. |
| 4.5.0 – 4.6.1 | 2026-11-05 – 2026-12-10 | When a theme is installed from a git repository, Omarchy drops any file that would run code: `*.lua`, `alacritty.toml`, `foot.ini`, `ghostty.conf`, `kitty.conf` and `vscode.json`. It regenerates them from `colors.toml` instead. Commit `ef6d9e660` ("Stop an installed theme from running code"). |

The Quickshell shell and the Lua config conversion were developed on the dev branch
from May 2026. They first shipped in 4.0.0.

## The palette file

### 3.3 – 3.8 schema (ANSI-style)

```text
accent cursor foreground background selection_foreground selection_background
color0 … color15
active_border_color active_tab_background      # 3.3.x only
```

The renderer is `bin/omarchy-theme-set-templates`. It substitutes `{{ key }}`,
`{{ key_strip }}` (the hex value without `#`) and `{{ key_rgb }}` (`r,g,b`) for
**every** key in the file, and ignores keys that no template uses. A placeholder
with no matching key is left in the generated file as literal text.

### 4.x schema (semantic)

```text
mode accent selection muted
background dark_background darker_background lighter_background
foreground dark_foreground light_foreground bright_foreground
red yellow orange green cyan blue magenta brown
bright_red bright_yellow bright_green bright_cyan bright_blue bright_magenta
```

The resolver is `bin/omarchy-theme-color`. It maps the legacy `colorN` keys onto these
names, and the semantic names win when both forms are present. It fills in any
missing shades.

The resolver also overrides two ANSI colors on every theme:

- `color0` becomes `background`.
- `color7` becomes `foreground`.

So on 4.x, a theme's own ANSI black and white values are ignored.

### Combined palette (Arboretum's target)

The Omarchy adapter writes one `colors.toml` that contains:

1. Every 4.x semantic key.
2. `cursor`, `selection_foreground`, `selection_background` and `color0`–`color15`.
3. `active_border_color` and `active_tab_background` (for 3.3.x).

Values must be quoted `#RRGGBB` strings. On 4.x, any key or value containing other
characters is skipped with a warning.

### Mapping Arboretum roles to Omarchy keys

This mapping comes from the hand-built Queñoa reference theme
(`tests/fixtures/omarchy/reference/quenoa/colors.toml`). The adapter must reproduce
that file. Omarchy's `muted` is a dim grey (terminal bright black), not
secondary text, so Arboretum's `muted` maps to `dark_foreground` instead.

| Omarchy key | Source in `palette.toml` |
|---|---|
| `mode` | `dark` or `light` section name |
| `accent`, `orange` | `accent` |
| `selection`, `selection_background` | `selection` |
| `background` | `background` |
| `lighter_background` | `surface` |
| `dark_background`, `darker_background` | `background` mixed 25% and 50% toward black (dark themes, Omarchy's own fallback); 5% and 10% for light themes, as in Omarchy's stock light themes such as Flexoki Light |
| `foreground`, `bright_foreground`, `cursor`, `selection_foreground` | `foreground` |
| `dark_foreground` | `muted` |
| `light_foreground` | ANSI normal 7 |
| `muted` | ANSI bright 0 |
| `red` … `magenta` | ANSI normal 1–6 |
| `bright_red` … `bright_magenta` | ANSI bright 1–6 |
| `brown` | `accent` mixed 50% toward black |
| `color0`–`color7` | ANSI normal 0–7 |
| `color8`–`color15` | ANSI bright 0–7 |
| `active_border_color`, `active_tab_background` | `accent` |

The derived shades use the same mixing as Omarchy's resolver when a key is missing,
so writing them out changes nothing on 4.x but keeps every key explicit.
`accent_bright`, `secondary`, `info`, `error`, `warning` and `success` have no
Omarchy key. They stay available to other targets and future overrides.

**Verification so far** (Queñoa palette, 2026-12-19):

- v3.8.4: the template renderer ran on all 18 templates and filled every placeholder.
- v3.3.0: a Python copy of the renderer ran on all 13 templates and filled every
  placeholder. The original renderer needs `yq`, which was not installed.
- v4.6.1: the installed `omarchy-theme-color --file … --all` resolved every key as
  expected.

None of these runs installed or switched to the theme on a 3.x system.

## Package contents

| Path | Required | Notes |
|---|---|---|
| `colors.toml` | yes | Combined palette, as described above. |
| `backgrounds/` | yes | Two to four images named `1-<name>.png`, `2-<name>.png`, and so on, each at least 1920×1080. Every supported version accepts jpg, jpeg, png and webp. 4.x also accepts gif and bmp. |
| `light.mode` | light themes only | An empty file. 3.x reads light mode from this file, and 4.x reads it from `mode = "light"`. Ship both. |
| `icons.theme` | optional | 3.x only: the name of a Yaru icon variant, used by the GNOME settings script. 4.6.1 ignores it. |
| `preview.png` | optional | A screenshot used for listings. |

Do **not** ship `neovim.lua`, `vscode.json`, terminal configs, `hyprland.conf`,
`hyprland.lua` or any per-app CSS:

- A file shipped by a theme replaces the one Omarchy generates, so the app stops
  following the palette.
- 4.5+ strips the code-running files from installed themes anyway.
- Per-app files for 3.x name apps that 4.x no longer uses.

### Known gaps on 3.x

3.x has no generated Neovim or VS Code theme. Neovim templates arrived in 4.0. A
package without `neovim.lua` or `vscode.json` will probably leave those editors
unthemed on 3.x. Check this when testing on 3.x. Do not fix it by shipping
`neovim.lua`: the file would override the generated Neovim theme on 4.0.x, and
4.5+ strips it.

## Installing and switching

The installer and the theme commands behave the same across the supported range:

```bash
omarchy-theme-install https://github.com/<owner>/omarchy-<slug>-theme.git   # 3.x and 4.x
omarchy theme install https://github.com/<owner>/omarchy-<slug>-theme.git   # 4.x front end
omarchy-theme-set "<Name>"
omarchy-theme-remove "<Name>"
```

The installer clones the repository into `~/.config/omarchy/themes/<slug>`. It takes
the slug from the repository name, strips a leading `omarchy-` and a trailing
`-theme`, and lowercases the result (4.x lowercases; 3.x does not). From 4.x on, the
slug must match `^[a-z0-9_][a-z0-9._+-]*$`. Name the published repositories
`omarchy-<slug>-theme` with lowercase ASCII slugs. On every version, the installer
deletes any existing theme directory with the same slug before cloning.

To undo an install, switch to another theme with `omarchy-theme-set`, then run
`omarchy-theme-remove`.

## Where state lives

| Item | 3.x | 4.x |
|---|---|---|
| User themes | `~/.config/omarchy/themes/` | same |
| Current theme (generated) | `~/.config/omarchy/current/theme/` | `~/.local/state/omarchy/current/theme/` |
| Extra user backgrounds | `~/.config/omarchy/backgrounds/<theme>/` | same |
| Stock themes | `~/.local/share/omarchy/themes/` | `/usr/share/omarchy/themes/` (packaged) |

## Outside Omarchy

Omarchy's templates in `default/themed/` are MIT-licensed (copyright David Heinemeier
Hansson). A future Arboretum adapter could reuse them, with attribution, to generate
standalone configs for alacritty, kitty, ghostty, foot, btop, Helix and Neovim (through
`aether.nvim`). That would serve plain Hyprland and other distributions. The shell
surfaces (bar, launcher, notifications, lock screen) exist only in Omarchy 4.x and
cannot be targeted elsewhere.

## Test matrix before claiming support

| Version | Install | Switch to and back | Terminal | Bar / shell | Lock screen | Wallpaper |
|---|---|---|---|---|---|---|
| 3.3.3 | – | – | – | – | – | – |
| 3.8.4 | – | – | – | – | – | – |
| 4.0.6 | – | – | – | – | – | – |
| 4.6.1 | – (hand-built in `~/.config`, not via `omarchy theme install`) | ok (from Forest Night) | ok | ok | – | ok (interim photo) |

Use a disposable VM or a separate user account. Record the exact release tag tested.

## Reproducing this research

```bash
git clone --filter=blob:none --no-checkout https://github.com/omacom/omarchy.git
cd omarchy
git ls-tree --name-only <tag> default/themed/        # templates per release
git show <tag>:themes/nord/colors.toml               # palette schema per release
git show <tag>:bin/omarchy-theme-set-templates       # renderer
git show v4.6.1:bin/omarchy-theme-color              # 4.x resolver and legacy aliases
```
