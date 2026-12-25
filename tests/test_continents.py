"""One X-Plane pack per continent: which one a tile goes into, linking them, and the scenery-order check."""

import pytest

from forest import pack
from forest.continents import LABELS, continent
from forest.paths import dsf_path, pack_root
from forest.tiles import Tile


@pytest.mark.parametrize("cont, tiles", {
    "america": "+06-076 +12-082 -55-069 +19-156 +64-150 +51-177 +52+173 +72-040 +70-022 -01-091 -55-037",
    "europe": "+40-004 +64-022 +37-026 +32-017 +41+028 +39+032 +35+033 +35+024 +36-006 +37+015 +55+037 +78+015 +70-009 +41+044",
    "africa": "+30+031 +28-016 +36+003 +36+010 +33-008 -34+018 +14-024 -21+055 +11+042 -16-006 +15+038",
    "asia": "+35+139 +31+035 +21+039 +24+046 +55+082 +01+103 -09+115 -04+137 +25+055 +33+035 +04+073 +12+045",
    "oceania": "-34+151 -37+174 -10+147 -18-150 +13+144 +07+134 -21+165 -14-171 -12+130 -11+142",
    "antarctica": "-78+166 -65-064",
}.items())
def test_continent_of_known_places(cont, tiles):
    for name in tiles.split():
        assert continent(Tile.parse(name)) == cont, name


def test_every_tile_has_a_continent():
    seen = {continent(Tile(lat, lon)) for lat in range(-90, 90) for lon in range(-180, 180)}
    assert seen == set(LABELS)


def _built(name: str, data: bytes = b"dsf"):
    f = dsf_path(Tile.parse(name))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)
    return f


def test_each_continent_is_its_own_pack(sandbox):
    cs = sandbox.xplane / "Custom Scenery"
    assert not pack.install()["ok"] and list(cs.iterdir()) == []          # nothing built yet
    a, e = _built("+06-076"), _built("+48+002")
    assert a.is_relative_to(sandbox.out / "forest_studio_xp_america")
    assert e.is_relative_to(sandbox.out / "forest_studio_xp_europe")
    pack.link_pack("america")
    st = pack.pack_status()
    assert st["linked"] == ["america"] and not st["installed"]           # Europe has tiles, no link
    r = pack.install()
    assert r["ok"] and r["installed"] and sorted(r["linked"]) == ["america", "europe"]
    assert sorted(p.name for p in cs.iterdir()) == ["forest_studio_xp_america", "forest_studio_xp_europe"]
    assert (cs / "forest_studio_xp_europe" / "Earth nav data" / "+40+000" / "+48+002.dsf").exists()
    assert (pack_root("europe") / "CREDITS.txt").exists()
    r = pack.uninstall()
    assert r["ok"] and list(cs.iterdir()) == [] and a.exists() and e.exists()


def test_uninstall_leaves_other_folders_alone(sandbox):
    cs = sandbox.xplane / "Custom Scenery"
    (cs / "forest_of_someone_else").mkdir()
    other = sandbox.tmp / "elsewhere"
    other.mkdir()
    pack.make_link(other, cs / "forest_studio_xp_asia")                  # our name, not our folder
    assert pack.uninstall()["ok"]
    assert (cs / "forest_of_someone_else").exists() and (cs / "forest_studio_xp_asia").exists()


def _ini(sandbox, *names):
    text = "I\n1000 Version\nSCENERY\n\n" + "".join(
        f"SCENERY_PACK{'_DISABLED' if n.startswith('!') else ''} Custom Scenery/{n.lstrip('!')}/\n" for n in names)
    (sandbox.xplane / "Custom Scenery" / "scenery_packs.ini").write_text(text, encoding="utf-8")


def _xw(cont, *layers):
    names = {1: "1-vfr", 2: "2-regions", 3: "3-details", 4: "4-extras", 6: "6-scenery", 7: "7-forests"}
    return [f"simHeaven_X-World_{cont}-{names[n]}" for n in layers]


def test_scenery_order_is_checked_per_continent(sandbox):
    _built("+48+002")
    pack.link_pack("europe")
    ours = "forest_studio_xp_europe"

    def order():
        return pack.continent_status("europe")["order"]

    _ini(sandbox, *_xw("America", 1, 2, 3, 4, 6, 7), *_xw("Europe", 1, 2, 3), ours, *_xw("Europe", 4, 6, 7))
    assert order() is None                                    # another continent's layers don't matter
    _ini(sandbox, *_xw("Europe", 1, 2, 3, 4), ours, *_xw("Europe", 6, 7))
    assert order() == "trees"
    _ini(sandbox, ours, *_xw("Europe", 1, 2, 3, 4, 6, 7))
    assert order() == "vfr"
    _ini(sandbox, *_xw("Europe", 1), "!" + _xw("Europe", 4)[0], ours)
    assert order() is None                                    # a disabled layer shows no trees
    _ini(sandbox, "!" + ours)
    st = pack.continent_status("europe")
    assert st["ini_disabled"] and not st["in_ini"] and st["order"] is None
    _ini(sandbox, *_xw("Australia-Oceania", 4), "forest_studio_xp_oceania")
    lines = pack.ini_lines(sandbox.xplane)
    assert pack.order_problem("oceania", 6, lines) == "trees"
