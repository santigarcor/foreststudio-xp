"""One map for every region: each tile is built with its owner region's forest types."""

from __future__ import annotations

import json

from forest.tiles import Tile


def _square(w, s, e, n):
    return {"type": "MultiPolygon", "coordinates": [[[[w, s], [e, s], [e, n], [w, n], [w, s]]]]}


def _regions(sandbox, outlines: bool):
    d = sandbox.root / "config" / "regions"
    d.mkdir(parents=True)
    for name, box in (("north", "[0, 0, 2, 2]"), ("south", "[0, -1, 2, 1]")):
        (d / f"{name}.toml").write_text(f'bounds = {box}\nosm_url = "https://x/{name}-latest.osm.pbf"\n',
                                        encoding="utf-8")
    if outlines:
        from forest.fetch import geofabrik
        feats = [{"properties": {"id": "north", "name": "North", "urls": {"pbf": "https://x/north-latest.osm.pbf"}},
                  "geometry": _square(0, 0.7, 2, 2)},      # 30 % of tile +00+000
                 {"properties": {"id": "south", "name": "South", "urls": {"pbf": "https://x/south-latest.osm.pbf"}},
                  "geometry": _square(0, -1, 2, 0.7)}]     # 70 % of tile +00+000
        p = geofabrik.index_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"features": feats}), encoding="utf-8")


def test_each_tile_has_one_owner(sandbox):
    from forest import regions

    _regions(sandbox, outlines=True)
    own = regions.owners()
    assert own["+01+000"] == "north" and own["-01+000"] == "south"   # only one region offers them
    assert own["+00+000"] == "south"                                  # the one covering most of it
    assert "colombia" in own.values()                                 # the shipped region is still there
    assert regions.owner(Tile(50, 50)) is None


def test_owner_without_outlines_is_stable(sandbox):
    from forest import regions

    _regions(sandbox, outlines=False)
    assert regions.owner(Tile(0, 0)) == "north"      # a tie: by name


def test_build_tile_uses_the_owner(sandbox, monkeypatch):
    from forest import build, regions

    _regions(sandbox, outlines=True)
    seen = {}

    def fake_load(cls, profile, region):
        seen["r"] = region
        raise RuntimeError("stop")

    monkeypatch.setattr(build.Settings, "load", classmethod(fake_load))
    monkeypatch.setattr(regions, "covered_tiles", lambda: frozenset({"+00+000"}))   # its OSM file is here
    try:
        build.build_tile(Tile(0, 0), profile="medium")
    except RuntimeError:
        pass
    assert seen["r"] == "south" == regions.owner(Tile(0, 0))
