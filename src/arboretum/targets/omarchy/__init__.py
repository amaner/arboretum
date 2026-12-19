"""Omarchy adapter, for Omarchy 3.3.0 through 4.6.1.

Not implemented yet: the plan builds a manual reference theme first and encodes
the observed contract afterwards. The contract is recorded in
docs/omarchy-compatibility.md. In short, a package contains only:

- colors.toml holding both the 4.x semantic keys and the 3.x ANSI keys;
- backgrounds/ with 2 to 4 images of at least 1920x1080;
- light.mode for light themes.

No per-app configs, *.lua, terminal configs or vscode.json.
"""
