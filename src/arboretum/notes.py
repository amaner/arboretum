"""Natural-history note for a species, built from its facts and references.

Used for each theme package's README. Only verified facts are included.
"""

from __future__ import annotations

from .models import Species


def natural_history(species: Species) -> str:
    lines = [f"# {species.name}", ""]
    name = f"*{species.scientific_name}*"
    if species.authority:
        name += f" {species.authority}"
    meta = [name, species.family, species.region]
    if species.elevation_m:
        lo, hi = species.elevation_m
        meta.append(f"{lo:,}–{hi:,} m")
    lines += [" · ".join(meta), ""]

    facts = [f for f in species.facts if f.verified]
    numbers = {r.id: n for n, r in enumerate(species.references, 1)}
    for fact in facts:
        lines.append(f"- {fact.text} [{numbers[fact.source]}]")
    if facts:
        lines.append("")

    used = {f.source for f in facts}
    refs = [r for r in species.references if r.id in used]
    if refs:
        lines += ["## Sources", ""]
        for r in refs:
            link = f" {r.url}" if r.url else ""
            lines.append(f"{numbers[r.id]}. {r.citation}{link}")
        lines.append("")
    return "\n".join(lines)
