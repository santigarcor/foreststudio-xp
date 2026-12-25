"""Where build results live.

out/forest_studio_xp_<continent>/    ← the X-Plane packs, one per continent (forest/continents.py),
    Earth nav data/<10° folder>/<tile>.dsf       each linked into Custom Scenery; only what X-Plane needs
out/studio/<tile>.<ext>              ← the app's own files: overlay/preview PNG, stats, DSF text
"""

from __future__ import annotations

from pathlib import Path

from forest import config
from forest.continents import LABELS, continent
from forest.tiles import Tile

PACK_PREFIX = "forest_studio_xp_"


def pack_name(cont: str) -> str:
    """The continent's pack folder, also its name in X-Plane (forest_studio_xp_america)."""
    if cont not in LABELS:
        raise ValueError(f"unknown continent {cont!r}")
    return PACK_PREFIX + cont


def pack_root(cont: str) -> Path:
    return config.OUT_ROOT / pack_name(cont)


def built_dsfs(cont: str | None = None) -> list[Path]:
    """Every built tile's .dsf (of one continent's pack), without unfinished compiles."""
    return sorted(p for c in ([cont] if cont else LABELS)
                  for p in pack_root(c).glob("Earth nav data/*/*.dsf") if not p.name.endswith(".building.dsf"))


def dsf_path(tile: Tile) -> Path:
    return pack_root(continent(tile)) / "Earth nav data" / tile.folder / f"{tile.name}.dsf"


def studio_dir() -> Path:
    return config.OUT_ROOT / "studio"


def studio_path(tile: Tile, suffix: str) -> Path:
    """suffix like '.stats.json', '.overlay.png', '.preview.png', '.txt'"""
    return studio_dir() / f"{tile.name}{suffix}"


def studio_files(tile: Tile) -> list[Path]:
    d = studio_dir()
    return [p for p in d.glob(f"{tile.name}.*") if p.is_file()] if d.exists() else []
