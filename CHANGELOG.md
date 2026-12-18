# Changelog

All notable changes to baldy-closure-routes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Validated in CI by
[patchnotes](https://github.com/Londopy/patchnotes).

## [Unreleased]

### Added

- Map page at https://londo.me/baldy-closure-routes/ with the full-size maps to open, download and share, and the comment letter to copy or open in an email app.
- Peak-by-peak guide and a dated order status line on the map page.
- GPX and KML downloads of the routes, closed trails, closure area and peaks, behind a not-for-navigation warning.
- A 3D map section: the 11 routes in their colours and numbers, the trails and the closure area on terrain to drag, tilt and zoom, framed from SoCal snowpack sim and loaded only when asked for. It opens on the whole area, from Wrightwood to Cucamonga Peak.
- Refreshing the page comes back to the same place, with the 3D map still open on the sheet and layers it had.
- Visit and action counts with GoatCounter, without cookies. A `?ref=` tag on a posted link is counted as where the visit came from.

### Changed

- Updated for Forest Order 05-01-26-16, which the Forest Service posted on Dec 17, 2026: the closure now runs Dec 21, 2026 to Jan 20, 2027. The boundary and the closed trail list match what these maps were drawn from under 05-01-26-15. The maps, page, link preview banner, write-up and comment letter carry the new order number and dates.
- Off-trail routes and peak heights now come from USGS 3DEP lidar at ~4 m instead of ~16 m terrain tiles. Route 5 now follows the valley out of Stockton Flat before climbing Harwood's northeast ridge, and route 7 follows the Coldwater drainage.
- Map labels use a bundled copy of Inter, so the maps render the same on any machine.

## [0.1.0] - 2026-11-30

### Added

- Peak-by-peak write-up of Forest Order 05-01-26-15 (Mt. Baldy area closure, Dec 1, 2026 to Apr 30, 2027).
- Overview, north-side and east-side maps with 11 numbered routes outside the closure.
- Route lines as lon/lat polylines in `maps/routes.json`.
- Sample comment email to the Forest Service, detailed and short versions.
- Scripts that download the official trail, road and elevation data and redraw the maps.

[Unreleased]: https://github.com/Londopy/baldy-closure-routes/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Londopy/baldy-closure-routes/releases/tag/v0.1.0
