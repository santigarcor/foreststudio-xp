# Changelog

All notable changes to ForestStudio XP are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/). Each release's notes are in `docs/releases/<version>.md`.

## [Unreleased]

## [0.2.1] - 2026-12-29

### Fixed
- Downloads from Geofabrik (the region list and the OpenStreetMap files) failed with "certificate has
  expired" on PCs where Windows only holds an old Let's Encrypt certificate, which also left the map
  without tiles. Downloads now also trust the up-to-date certificate list that comes with the app.

## [0.2.0] - 2026-12-25

### Changed
- One X-Plane pack per continent (`forest_studio_xp_america`, `forest_studio_xp_europe`, …) instead of
  one for everything, so each fits between layers 3 and 4 of its simHeaven X-World continent. A tile's
  continent depends only on its position, and matches X-World's own split.
- The Tiles tab lists each pack and warns when it is disabled in `scenery_packs.ini`, below X-World's
  trees, or above X-World's VFR landmarks.
- Tiles only show, and can only be clicked, once the map is zoomed in enough to tell them apart; further
  out a "Zoom in" button takes you there. The forest overlay shows one zoom level closer, and its
  pictures load only for the part of the map in view.

### Removed
- Moving tiles and links from older pack layouts (`forest_<region>`, `forest_studio_xp`). Tiles built
  with 0.1.x stay in `out/forest_studio_xp` and aren't used: remove that link from Custom Scenery, then
  rename the folder to its continent's pack (if all its tiles are on one) or build the tiles again.

## [0.1.1] - 2026-12-10

### Fixed
- Tiles inside a region's map box but outside its OpenStreetMap file (Panama in Colombia's box, e.g.
  Tocumen MPTO) were built without any OSM data: trees on runways, roads and buildings. They are now
  refused with "add its country in Data → Regions", and tiles already built that way show as outdated.
- The map only enables tiles that a downloaded OpenStreetMap file covers. Each file's tile list is
  saved when it downloads (from Geofabrik's outline of the extract) and made on start for files
  downloaded before. Other tiles are greyed out and can't be selected (unless built or with data, so
  they can be deleted). A region whose file isn't downloaded yet shows a "Download …'s map data"
  button in the Tiles tab; Tile info says which country to add.
- The forest overlay legend no longer covers most of the map: it is at most 320 px wide, long
  rows and the closing note wrap, and it scrolls instead of growing past the map's height.

## [0.1.0] - 2026-11-27

First public release.

### Added
- Installers: Windows setup (per-user, no admin rights), macOS disk image (unsigned) and a Linux
  archive, each with its own Python; no Python install needed. The version shows in the header and
  in Settings → About, and is written into the pack's `CREDITS.txt`.
- Desktop app with a tile map: build, install the pack in X-Plane, build queue with per-tile steps
  and logs, Data view, Disk space view, Settings (X-Plane folder, data folder).
- Forest overlay per 1° tile from ESA WorldCover 2021, Hansen Global Forest Change, OpenStreetMap,
  RESOLVE Ecoregions and X-Plane's own elevation; DSFTool bundled for Windows, macOS and Linux.
- Colombia with hand-tuned, evergreen-only forest types, plantations, mangroves (satellite and
  OpenStreetMap), scrub and town trees.
- Regions from Geofabrik's list with global default forest types chosen by leaf type and climate
  (Copernicus forest type, Köppen-Geiger); border tiles read every covering country file.
- Low / medium / high performance profiles with a tree budget per tile; FPS marks on every setting.
- One X-Plane pack for every region, linked as one folder link; outdated tiles shown in orange.
- Parallel builds in worker processes, sized to the computer's cores and memory.
- Command line (`forest`) for debugging, running the same tasks as the app.

[Unreleased]: https://github.com/santigarcor/foreststudio-xp/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/santigarcor/foreststudio-xp/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/santigarcor/foreststudio-xp/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/santigarcor/foreststudio-xp/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/santigarcor/foreststudio-xp/releases/tag/v0.1.0
