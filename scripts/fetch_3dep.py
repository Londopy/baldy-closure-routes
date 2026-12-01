"""Download the USGS 3DEP bare-earth DEM (1 m lidar where it exists) on the web mercator tile grid.

The service resamples to the requested zoom, so zoom 15 gives ~4 m pixels here.
Writes <data_dir>/dem_3dep_z<zoom>.npz in the same layout as fetch_tiles.py.

Usage: python fetch_3dep.py <data_dir> <zoom>
"""
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image

from fetch_tiles import BBOX, lonlat_to_tile

SERVICE = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
HALF = 20037508.342789244  # web mercator half-width, metres
CHUNK = 2048
NODATA = -9999.0


def get(url, timeout):
    # the export endpoint throws the odd 502 under load
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except OSError as e:
            print("retry", attempt + 1, e)
            time.sleep(3 * (attempt + 1))
    raise SystemExit(f"gave up on {url}")


def export(xmin, ymin, xmax, ymax, w, h):
    q = dict(bbox=f"{xmin},{ymin},{xmax},{ymax}", bboxSR="3857", imageSR="3857", size=f"{w},{h}",
             format="tiff", pixelType="F32", noData=str(NODATA),
             interpolation="RSP_BilinearInterpolation", f="json")
    meta = json.loads(get(SERVICE + "?" + urllib.parse.urlencode(q), 120))
    if "href" not in meta:
        raise SystemExit(f"export failed: {meta}")
    img = Image.open(io.BytesIO(get(meta["href"], 300)))
    a = np.asarray(img, dtype=np.float32)
    if a.shape != (h, w):
        raise SystemExit(f"asked for {w}x{h}, got {a.shape[1]}x{a.shape[0]}")
    return a


def main():
    data_dir = sys.argv[1]
    z = int(sys.argv[2])
    xf0, yf0 = lonlat_to_tile(BBOX["west"], BBOX["north"], z)
    xf1, yf1 = lonlat_to_tile(BBOX["east"], BBOX["south"], z)
    x0, x1, y0, y1 = int(xf0), int(xf1), int(yf0), int(yf1)
    W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    res = 2 * HALF / (2 ** z * 256)
    print(f"z{z}: {W}x{H} px at {res:.2f} m/px (mercator)")

    dem = np.zeros((H, W), dtype=np.float32)
    for r in range(0, H, CHUNK):
        for c in range(0, W, CHUNK):
            h, w = min(CHUNK, H - r), min(CHUNK, W - c)
            xmin = -HALF + (x0 * 256 + c) * res
            ymax = HALF - (y0 * 256 + r) * res
            dem[r:r + h, c:c + w] = export(xmin, ymax - h * res, xmin + w * res, ymax, w, h)
            print(f"  rows {r}-{r + h}, cols {c}-{c + w}")

    missing = int((dem <= NODATA + 1).sum())
    if missing:
        raise SystemExit(f"{missing} pixels came back as nodata")
    os.makedirs(data_dir, exist_ok=True)
    out = os.path.join(data_dir, f"dem_3dep_z{z}.npz")
    np.savez_compressed(out, dem=dem, x0=x0, y0=y0, zoom=z)
    print("saved", out, dem.shape, float(dem.min()), float(dem.max()))


if __name__ == "__main__":
    main()
