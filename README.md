# baldy-closure-routes

[![CI](https://github.com/Londopy/baldy-closure-routes/actions/workflows/ci.yml/badge.svg)](https://github.com/Londopy/baldy-closure-routes/actions/workflows/ci.yml)
[![changelog](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Londopy/baldy-closure-routes/gh-pages/changelog-badge.json)](CHANGELOG.md)
[![License](https://img.shields.io/github/license/Londopy/baldy-closure-routes)](#license)

**Which Mt. Baldy peaks you can still legally climb this winter, and by which routes.**

Maps and notes on which peaks and routes around Mt. Baldy (Mt. San Antonio) sit
outside the Angeles National Forest "Mount Baldy Area Closure", Forest Order
05-01-26-15, in effect December 1, 2026 to April 30, 2027.

**Maps and the comment letter as a page: https://londo.me/baldy-closure-routes/**

<p align="center">
  <img src="maps/baldy_routes_overview.png" alt="Map of the Mt. Baldy area showing the approximate closure area in red hatching and 11 numbered routes outside it" width="720">
</p>

**Not for navigation. Not legal advice.** This is one person's reading of the
order and its map. Check the official order and Exhibit B map on the Angeles
National Forest Mt. Baldy alert page before you go anywhere:
https://www.fs.usda.gov/r05/angeles/alerts/mt-baldy-conditions

## What is here

| Path | What it is |
| --- | --- |
| `post.txt` | The peak-by-peak write-up (plain text) |
| `sample_email.txt` | Sample comment email to the Forest Service, detailed and short versions |
| `maps/baldy_routes_overview.png` | Whole area, all routes |
| `maps/baldy_routes_baldy_north.png` | Baldy, Harwood, Dawson, Pine: north side |
| `maps/baldy_routes_east_side.png` | Thunder, Telegraph, Timber, Cucamonga, Bighorn |
| `maps/routes.json` | Every line on the maps as lon/lat polylines |
| `data/gis/` | Official trail and road lines used (GeoJSON) |
| `scripts/` | Python that downloads the data and draws the maps |
| `site/` | The map page; `scripts/build_site.py site maps _site` builds it, including the GPX and KML route files |

## How accurate the lines are

- **Peaks** are the high points of the elevation model. Heights match published
  values within a few feet.
- **Trails and roads** are official lines: Forest Service trails and roads, and
  Census TIGER roads.
- **Closed trails** are the official Forest Service lines. The Falls Road /
  Notch service road above San Antonio Falls is in neither road dataset, so that
  one line is traced by computer and only approximate.
- **Off-trail routes** (marked "traced" or "schematic" in the legend) are drawn
  by a least-cost path over the elevation model, following ridges, valleys or
  the gentlest line between two points. They show the general line only. They
  are not GPS tracks.
- **The red closure area is an approximation.** It is built from the closed
  trails and the ridge that the forest boundary follows. It does not show the
  ski area carve-out or the strip along Mt. Baldy Road. The official Exhibit B
  map is the authority.
- Summits on the boundary line (Baldy, Telegraph, Timber, Bighorn, Ontario) are
  gray areas.

Road and snow conditions, gates, permits and avalanche hazard are not shown.

## Rebuild the maps

Needs Python 3.10+.

```
pip install -r requirements.txt

python scripts/fetch_gis.py data/gis          # official trails and roads
python scripts/fetch_tiles.py data 13         # elevation tiles -> data/dem_z13.npz
python scripts/routes.py data/dem_z13.npz data/gis maps/routes.json
python scripts/render.py data/dem_z13.npz maps/routes.json maps
```

`scripts/find_peaks.py data/dem_z13.npz` lists the elevation model's high points
with coordinates, which is how the peak positions were found.

To change the map area, edit `BBOX` in `scripts/fetch_tiles.py` and
`scripts/fetch_gis.py`. Route definitions (which peaks, which trail numbers,
which legs are traced) are in `scripts/routes.py`. Map views, colors and labels
are in `scripts/render.py`.

## Data sources

- Elevation: Terrain Tiles on AWS Open Data (terrarium format), which in the US
  are built from USGS 3DEP. https://registry.opendata.aws/terrain-tiles/
- Trails and roads on National Forest land: USDA Forest Service Enterprise Data
  Warehouse (`EDW_TrailNFSPublish_01`, `EDW_RoadBasic_01`).
- Other roads: US Census Bureau TIGERweb.
- Closure boundary and closed trail list: Angeles National Forest, Forest Order
  05-01-26-15, Exhibits A and B.

## Known gaps

- Census TIGER codes a few hiking trails as roads. The scripts drop any TIGER
  line that mostly overlaps a Forest Service trail, but a stray one may remain.
- The Forest Service road layer ends 3N06 at Stockton Flat. The road from there
  up to Baldy Notch comes from TIGER.
- Trail numbers for Icehouse Canyon and Chapman differ between the order and
  the Forest Service data, so the maps label those two by name only.

## Contributing

Corrections are welcome, especially current road, gate and permit beta, or a
different reading of the order. Open an issue, or see
[CONTRIBUTING.md](CONTRIBUTING.md) for pull requests.

## License

- Scripts (`scripts/`): MIT, see [LICENSE](LICENSE).
- Maps, `maps/routes.json`, `post.txt` and `sample_email.txt`: CC-BY-4.0, see
  [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0). Share and adapt them freely; credit
  Londopy and link back here.
- The trail and road lines in `data/gis/` are US government data (Forest
  Service and Census Bureau) and are in the public domain.
- The Public Sans font in `site/fonts/` is under the SIL Open Font License, see
  [site/fonts/OFL.txt](site/fonts/OFL.txt).
