"""Shared helpers: DEM loading and pixel <-> lon/lat conversion (web mercator tiles)."""
import math
import numpy as np


class Dem:
    def __init__(self, path):
        d = np.load(path)
        self.z = d["dem"].astype(np.float32)
        self.x0 = int(d["x0"])
        self.y0 = int(d["y0"])
        self.zoom = int(d["zoom"])
        self.n = 2 ** self.zoom

    def ll_to_px(self, lon, lat):
        x = (lon + 180.0) / 360.0 * self.n
        y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * self.n
        return (x - self.x0) * 256.0, (y - self.y0) * 256.0  # col, row

    def px_to_ll(self, col, row):
        x = col / 256.0 + self.x0
        y = row / 256.0 + self.y0
        lon = x / self.n * 360.0 - 180.0
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / self.n))))
        return lon, lat

    def m_per_px(self, lat=34.28):
        return 156543.03392 * math.cos(math.radians(lat)) / self.n
