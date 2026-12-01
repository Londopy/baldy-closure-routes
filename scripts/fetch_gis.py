"""Download official trail and road lines for the map area.

Sources:
  - USDA Forest Service EDW: National Forest System trails and roads
  - US Census Bureau TIGERweb: secondary and local roads

Usage: python fetch_gis.py <out_dir>
"""
import json
import os
import sys
import urllib.parse
import urllib.request

BBOX = "-117.785,34.195,-117.515,34.375"
FS = "https://apps.fs.usda.gov/arcx/rest/services/EDW/{}/MapServer/0/query"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Transportation/MapServer/{}/query"


def query(url, out_fields):
    feats, off = [], 0
    while True:
        q = dict(where="1=1", geometry=BBOX, geometryType="esriGeometryEnvelope", inSR="4326",
                 spatialRel="esriSpatialRelIntersects", outSR="4326", f="geojson",
                 outFields=out_fields, resultOffset=str(off), resultRecordCount="1000")
        with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(q), timeout=120) as r:
            d = json.loads(r.read())
        fs = d.get("features", [])
        feats += fs
        if len(fs) < 1000:
            return dict(type="FeatureCollection", features=feats)
        off += 1000


def main():
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    jobs = [
        ("fs_trails.json", FS.format("EDW_TrailNFSPublish_01"), "trail_no,trail_name"),
        ("fs_roads.json", FS.format("EDW_RoadBasic_01"), "id,name,oper_maint_level,surface_type"),
        ("tiger_secondary.json", TIGER.format(6), "NAME,MTFCC"),
        ("tiger_local.json", TIGER.format(8), "NAME,MTFCC"),
    ]
    for name, url, fields in jobs:
        d = query(url, fields)
        with open(os.path.join(out_dir, name), "w") as f:
            json.dump(d, f)
        print(name, len(d["features"]), "features")


if __name__ == "__main__":
    main()
