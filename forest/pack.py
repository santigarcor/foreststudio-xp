"""Install / uninstall ForestStudio's packs in X-Plane, each as ONE linked folder (like OrthoStudio).

    X-Plane 12/Custom Scenery/forest_studio_xp_america  ──junction──▶  ~/.foreststudio/out/forest_studio_xp_america

One pack per continent (forest/continents.py), so each can sit inside its continent's block of
simHeaven X-World layers. On Windows the link is a directory junction (no admin rights or Developer
Mode needed); on macOS and Linux a symbolic link. Every tile built into a linked pack is in X-Plane
at once; uninstalling removes only the links, never ForestStudio's files. Only links with a pack's
own name are ever created or removed, and scenery_packs.ini is only read.
"""

from __future__ import annotations

import os
import re
import shutil
import stat
from pathlib import Path

from forest import config
from forest.continents import LABELS
from forest.paths import built_dsfs, pack_name, pack_root


def make_link(target: Path, link: Path) -> None:
    """Folder link: a directory junction on Windows (no admin needed), a symlink elsewhere."""
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def remove_link(link: Path) -> None:
    """Remove only the link itself, never what it points to."""
    if os.name == "nt" and not link.is_symlink():
        os.rmdir(link)        # a junction
    else:
        os.unlink(link)       # a symlink


def _is_junction(p: Path) -> bool:
    """True for a directory junction or a symlink (never follows the link)."""
    try:
        if p.is_symlink():
            return True
        if os.name != "nt":
            return False
        # os.path.isjunction is Python 3.12+; read the reparse tag directly so 3.11 works too.
        st = os.lstat(p)
        return getattr(st, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT
    except OSError:
        return False


def link_target(link: Path) -> Path | None:
    try:
        return Path(os.path.realpath(link)).resolve()
    except OSError:
        return None


def _points_at(link: Path, target: Path) -> bool:
    got = link_target(link)
    try:
        return got is not None and got == target.resolve()
    except OSError:
        return False


def _custom_scenery(xplane_root: Path | None = None) -> Path:
    root = xplane_root if xplane_root is not None else config.load().xplane_root
    return root / "Custom Scenery"


def _link_path(cont: str, xplane_root: Path | None = None) -> Path:
    return _custom_scenery(xplane_root) / pack_name(cont)


def ini_lines(xplane_root: Path | None = None) -> list[str]:
    root = xplane_root if xplane_root is not None else config.load().xplane_root
    try:
        return (root / "Custom Scenery" / "scenery_packs.ini").read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def ini_line(name: str, xplane_root: Path | None = None, lines: list[str] | None = None) -> int | None:
    """Line number of a pack in scenery_packs.ini (negative = disabled; None = not listed)."""
    want = f"Custom Scenery/{name}/"
    for i, ln in enumerate(lines if lines is not None else ini_lines(xplane_root), 1):
        if ln.startswith("SCENERY_PACK") and ln.strip().split(" ", 1)[-1] == want:
            return i if not ln.startswith("SCENERY_PACK_DISABLED") else -i
    return None


_XWORLD = re.compile(r"SCENERY_PACK .*?simHeaven_X-World_(.+?)-([1-8])-\w+/?\s*$", re.IGNORECASE)


def order_problem(cont: str, line: int, lines: list[str]) -> str | None:
    """What is wrong with the pack's place among its continent's X-World layers, or None.
    X-World's trees (layers 4, 6 and 7) are only hidden in packs below ours; its layer 1 (VFR
    landmarks) only keeps our trees off its objects from above. Disabled layers don't count."""
    layers: dict[int, int] = {}
    for i, ln in enumerate(lines, 1):
        m = _XWORLD.match(ln)
        if m and ("oceania" if "australia" in m[1].lower() else m[1].lower()) == cont:
            layers[int(m[2])] = i
    if any(layers.get(n, line) < line for n in (4, 6, 7)):
        return "trees"
    if layers.get(1, line) > line:
        return "vfr"
    return None


def continent_status(cont: str, xp: Path | None = None, lines: list[str] | None = None) -> dict:
    """One continent's pack: its built tiles, its link in X-Plane and its place in the scenery order."""
    xp = xp if xp is not None else config.load().xplane_root
    lines = ini_lines(xp) if lines is None else lines
    link, target = _link_path(cont, xp), pack_root(cont)
    linked = _is_junction(link)
    points_ok = linked and _points_at(link, target)
    line = ini_line(link.name, lines=lines)
    listed = line is not None and line > 0
    return {
        "continent": cont, "label": LABELS[cont], "pack": link.name,
        "link": str(link), "target": str(target),
        "installed": points_ok, "linked_elsewhere": linked and not points_ok,
        "real_folder": link.exists() and not linked,
        "in_ini": listed, "ini_disabled": line is not None and line < 0,
        "order": order_problem(cont, line, lines) if points_ok and listed else None,
        "tiles": [p.stem for p in built_dsfs(cont)],
    }


def pack_status() -> dict:
    """The packs that have built tiles or are in X-Plane. `installed` = every pack with tiles is linked."""
    xp = config.load().xplane_root   # read local.toml once (it may also run X-Plane detection)
    lines = ini_lines(xp)
    packs = [s for s in (continent_status(c, xp, lines) for c in LABELS)
             if s["tiles"] or s["installed"] or s["linked_elsewhere"] or s["real_folder"]]
    with_tiles = [s for s in packs if s["tiles"]]
    return {"packs": packs, "installed": bool(with_tiles) and all(s["installed"] for s in with_tiles),
            "linked": [s["continent"] for s in packs if s["installed"]]}


def _absorb_real_folder(link: Path, target: Path) -> list[str]:
    """Turn an existing real pack folder (older per-tile installs) into nothing, safely:
    tiles missing from the project are moved into it; duplicates (copies/hard links of the
    project's files) are deleted. Refuses if it holds anything other than .dsf tiles (and our
    own CREDITS.txt)."""
    from forest.credits import CREDITS_FILE

    others = [p for p in link.rglob("*") if p.is_file() and p.suffix.lower() != ".dsf"
              and not (p.parent == link and p.name == CREDITS_FILE)]
    if others:
        raise RuntimeError(f"{link} contains non-tile files (e.g. {others[0].name}); not touching it")
    moved = []
    for f in link.rglob("*.dsf"):
        rel = f.relative_to(link)
        dst = target / rel
        if dst.exists():
            f.unlink()  # same tile already in the project (hard link or copy)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(dst))
            moved.append(f.stem)
    (link / CREDITS_FILE).unlink(missing_ok=True)   # the project's pack has its own
    for d in sorted((p for p in link.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        d.rmdir()
    link.rmdir()
    return moved


def link_pack(cont: str) -> dict:
    """Link one continent's pack into X-Plane."""
    link, target = _link_path(cont), pack_root(cont)
    (target / "Earth nav data").mkdir(parents=True, exist_ok=True)
    from forest.credits import write_pack_credits
    write_pack_credits(target)
    st = continent_status(cont)
    if st["installed"]:
        return {"ok": True, "message": f"{link.name} is already linked into X-Plane"}
    moved = []
    if st["linked_elsewhere"]:
        remove_link(link)
    elif st["real_folder"]:
        moved = _absorb_real_folder(link, target)
    make_link(target, link)
    msg = f"linked {link} → {target}"
    if moved:
        msg += f" (moved {len(moved)} tile(s) that only existed in X-Plane into ForestStudio's data folder)"
    return {"ok": True, "message": msg}


def unlink_pack(cont: str) -> dict:
    """Remove one pack's link; ForestStudio's pack folder is untouched."""
    st = continent_status(cont)
    if st["installed"]:
        remove_link(Path(st["link"]))
        return {"ok": True, "message": f"removed link {st['link']} (built tiles kept)"}
    if st["real_folder"]:
        return {"ok": False, "message": f"{st['link']} is a real folder, not a link; leaving it alone"}
    return {"ok": True, "message": f"{st['pack']} is not installed"}


def install() -> dict:
    """Link every pack that has built tiles."""
    todo = [s["continent"] for s in pack_status()["packs"] if s["tiles"]]
    if not todo:
        return {"ok": False, "message": "nothing to install yet: build a tile first", **pack_status()}
    for c in todo:
        link_pack(c)
    return {"ok": True, "message": "Linked into X-Plane: " + ", ".join(pack_name(c) for c in todo), **pack_status()}


def uninstall() -> dict:
    """Remove the links of every pack."""
    done = [unlink_pack(s["continent"]) for s in pack_status()["packs"]]
    return {"ok": all(r["ok"] for r in done),
            "message": "; ".join(r["message"] for r in done if not r["ok"])
                       or "Removed from X-Plane (built tiles kept)", **pack_status()}
