"""Download AWS Terrain Tiles (terrarium PNG) for a bbox and stitch into a DEM.

Usage: python fetch_tiles.py <data_dir> <zoom>
Writes <data_dir>/dem_z<zoom>.npz with arrays: dem (metres), and scalars
x0, y0 (top-left tile indices), zoom.
"""
import io
import math
import os
import sys
import time
import urllib.request

import numpy as np
from PIL import Image

BBOX = dict(west=-117.785, east=-117.515, south=34.195, north=34.375)
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(lat)
    y = (1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n
    return x, y


def main():
    data_dir = sys.argv[1]
    z = int(sys.argv[2])
    tiles_dir = os.path.join(data_dir, f"tiles_z{z}")
    os.makedirs(tiles_dir, exist_ok=True)

    opener = urllib.request.build_opener()

    xf0, yf0 = lonlat_to_tile(BBOX["west"], BBOX["north"], z)
    xf1, yf1 = lonlat_to_tile(BBOX["east"], BBOX["south"], z)
    x0, x1 = int(xf0), int(xf1)
    y0, y1 = int(yf0), int(yf1)
    nx, ny = x1 - x0 + 1, y1 - y0 + 1
    print(f"z{z}: tiles x {x0}-{x1}, y {y0}-{y1} -> {nx*ny} tiles")

    dem = np.zeros((ny * 256, nx * 256), dtype=np.float32)
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            path = os.path.join(tiles_dir, f"{tx}_{ty}.png")
            if not os.path.exists(path):
                url = URL.format(z=z, x=tx, y=ty)
                for attempt in range(3):
                    try:
                        with opener.open(url, timeout=40) as r:
                            raw = r.read()
                        with open(path, "wb") as f:
                            f.write(raw)
                        break
                    except Exception as e:  # noqa: BLE001
                        print("retry", tx, ty, e)
                        time.sleep(2)
                else:
                    raise SystemExit(f"failed tile {tx},{ty}")
            with open(path, "rb") as f:
                img = Image.open(io.BytesIO(f.read())).convert("RGB")
            a = np.asarray(img, dtype=np.float32)
            h = a[:, :, 0] * 256.0 + a[:, :, 1] + a[:, :, 2] / 256.0 - 32768.0
            r0 = (ty - y0) * 256
            c0 = (tx - x0) * 256
            dem[r0:r0 + 256, c0:c0 + 256] = h

    out = os.path.join(data_dir, f"dem_z{z}.npz")
    np.savez_compressed(out, dem=dem, x0=x0, y0=y0, zoom=z)
    print("saved", out, dem.shape, float(dem.min()), float(dem.max()))


if __name__ == "__main__":
    main()
