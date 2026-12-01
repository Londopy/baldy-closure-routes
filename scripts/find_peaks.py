"""List DEM high points with coordinates (used to locate the peaks).

Usage: python find_peaks.py <dem.npz>
"""
import sys
import numpy as np
from scipy.ndimage import maximum_filter
from geo import Dem

d = Dem(sys.argv[1])
z = d.z
win = 31
mx = maximum_filter(z, size=win)
rows, cols = np.where((z == mx) & (z > 1950))
out = []
for r, c in zip(rows, cols):
    lon, lat = d.px_to_ll(c + 0.5, r + 0.5)
    out.append((z[r, c] * 3.28084, lat, lon, r, c))
out.sort(reverse=True)
for ft, lat, lon, r, c in out[:70]:
    print(f"{ft:7.0f} ft  {lat:.4f}, {lon:.4f}  (row {r}, col {c})")
print("m/px", d.m_per_px())
