"""Which continent a tile belongs to, and so which X-Plane pack it goes into.

simHeaven X-World ships one block of layers per continent and its manual lists the blocks one after
the other in scenery_packs.ini. ForestStudio's forests belong in the middle of each block (below its
layers 1-3, above 4-8), so there is one ForestStudio pack per continent, split like X-World's.

The answer depends only on the tile's position, never on the user's regions: a tile can't change
packs when a country is added or removed, and it is always in exactly one pack (two would plant its
trees twice). The Europe and America borders follow the tiles of X-World Europe and America; the
others follow Geofabrik's continents, simplified to whole tiles.
"""

from __future__ import annotations

from forest.tiles import Tile

# key (used in the pack's folder name) -> name shown in the app
LABELS = {
    "africa": "Africa",
    "america": "America",
    "antarctica": "Antarctica",
    "asia": "Asia",
    "europe": "Europe",
    "oceania": "Australia-Oceania",
}

# Southern Europe, per row of tiles: the west edges of the first and last tile of each stretch.
# Rows further north are Europe from the Atlantic to 45° E.
_EUROPE_SOUTH = {
    41: [(-32, 7), (8, 46)],                     # up to Georgia
    40: [(-32, 44)],
    39: [(-32, 44)],
    38: [(-32, 44)],
    37: [(-32, -1), (11, 44)],                   # not Algeria and Tunisia
    36: [(-32, -2), (11, 15), (21, 40)],         # Strait of Gibraltar; Sicily's islands; Turkey's coast
    35: [(-6, -6), (-4, -3), (12, 15), (23, 28), (32, 34)],   # Ceuta, Melilla, Lampedusa, Crete, Cyprus
    34: [(23, 26), (32, 34)],
    33: [(-20, -16)],                            # Madeira
    32: [(-20, -16)],
    30: [(-17, -16)],                            # Selvagens
}

# Along the Red Sea, per row of tiles: the west edge of the first Asian tile.
_ASIA_FROM = {
    31: 34, 30: 34, 29: 34, 28: 34, 27: 35, 26: 36, 25: 36, 24: 37, 23: 38, 22: 38, 21: 38,
    20: 39, 19: 39, 18: 40, 17: 41, 16: 41, 15: 41, 14: 42, 13: 43, 12: 44,
}


def _america(lat: int, lon: int) -> bool:
    if 50 <= lat <= 53 and lon >= 170:           # the Aleutian Islands west of 180°
        return True
    if lat >= 67:                                # Greenland, but not Iceland, Jan Mayen or Svalbard
        return lon < -10 and not (lat < 72 and lon >= -20)
    if lat >= 59:
        return lon < -26
    if lat < -50:                                # South Georgia, South Sandwich Islands
        return lon < -20
    if 36 <= lat <= 39 and lon >= -32:           # the Azores
        return False
    return lon < -29


def _europe(lat: int, lon: int) -> bool:
    if lat >= 42:
        return lon <= (46 if lat == 42 else 44)
    return any(a <= lon <= b for a, b in _EUROPE_SOUTH.get(lat, ()))


def _oceania(lat: int, lon: int) -> bool:
    if lon < -115:                               # Polynesia; Hawaii and Palmyra are X-World America
        return lat < 5
    if lat <= -12:
        return lon >= 95
    if lat == -11:                               # Christmas Island; Timor and Sumba are Indonesia
        return lon == 105 or lon >= 130
    if 2 <= lat <= 11 and lon >= 131:            # Palau, Yap
        return True
    return lat < 21 and lon >= 141               # New Guinea's eastern half, Micronesia


def _africa(lat: int, lon: int) -> bool:
    if lat >= 32:
        return lon < (34 if lat == 32 else 30)
    if lat >= 12:
        return lon < _ASIA_FROM[lat]
    if lat >= 0:
        return lon < 60
    return lon < (90 if lat < -30 else 65)       # Mauritius, Rodrigues, the French southern islands


def continent(tile: Tile) -> str:
    """The key in LABELS of the tile's continent (every tile has exactly one)."""
    lat, lon = tile.lat, tile.lon
    if lat <= -61:
        return "antarctica"
    if _oceania(lat, lon):
        return "oceania"
    if _america(lat, lon):
        return "america"
    if _europe(lat, lon):
        return "europe"
    if _africa(lat, lon) and lat < 38:
        return "africa"
    return "asia"
