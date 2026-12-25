"""One-time move of data from the old in-repository layout to the data folder.

Before v0.2 everything that changes lived inside the repository (cache/, out/,
config/local.toml, config/catalog_xp12.json). Now it lives in config.DATA_ROOT
(~/.foreststudio). This moves it there on the first start. Nothing in X-Plane is touched. Safe to
run every start: it does nothing once the old folders are gone.
"""

from __future__ import annotations

from pathlib import Path

from forest import config
from forest.fsutil import move_merge


def _legacy_pairs() -> list[tuple[Path, Path]]:
    old = config.REPO_ROOT
    return [
        (old / "config" / "local.toml", config.LOCAL_TOML),   # first: X-Plane's location
        (old / "config" / "catalog_xp12.json", config.USER_CONFIG / "catalog_xp12.json"),
        (old / "cache", config.CACHE_ROOT),
        (old / "out", config.OUT_ROOT),
    ]


def pending() -> bool:
    return any(src.exists() for src, _ in _legacy_pairs())


def run() -> list[str]:
    """Move old data into the data folder. Returns what was done (empty = nothing to do)."""
    if not pending():
        return []
    notes: list[str] = []
    pairs = _legacy_pairs()
    if pairs[0][0].exists():
        move_merge(*pairs[0], notes, report_moves=True)   # local.toml first
    for src, dst in pairs[1:]:
        if src.exists():
            move_merge(src, dst, notes, report_moves=True)
    return notes
