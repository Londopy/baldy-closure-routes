"""Assemble the GitHub Pages site: the page, full-size maps, previews and GPX/KML route files.

Usage: python build_site.py <site_dir> <maps_dir> <out_dir>
"""
import json
import os
import re
import shutil
import sys
from xml.sax.saxutils import escape

from PIL import Image

from render import COLORS

PREVIEW_WIDTH = 1600
FT = 3.28084
PAGE = "https://londo.me/baldy-closure-routes/"
WARNING = ("NOT FOR NAVIGATION. Off-trail lines are computer-traced on a ~4 m lidar elevation model, "
           "not GPS tracks, and can cross cliffs, cornices and avalanche paths. The closure "
           "boundary is approximate; the official Exhibit B map is the authority. " + PAGE)


def human_size(n):
    return f"{n / 1e6:.1f} MB"


def note(route):
    if route["kind"] == "closed":
        return "Closed by Forest Order 05-01-26-15."
    if "traced" in route["name"] or "schematic" in route["name"]:
        return "Computer-traced, not a GPS track."
    return "Official Forest Service lines."


def coords_gpx(line):
    return "".join(f'<trkpt lat="{lat:.6f}" lon="{lon:.6f}"/>' for lon, lat in line)


def coords_kml(line):
    return " ".join(f"{lon:.6f},{lat:.6f}" for lon, lat in line)


def write_gpx(data, path):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<gpx version="1.1" creator="baldy-closure-routes" xmlns="http://www.topografix.com/GPX/1/1">',
           f"<metadata><name>Mt. Baldy closure routes</name><desc>{escape(WARNING)}</desc>"
           f'<link href="{PAGE}"/></metadata>']
    for name, p in data["points"].items():
        lon, lat = p["lonlat"]
        out.append(f'<wpt lat="{lat:.6f}" lon="{lon:.6f}"><ele>{p["ft"] / FT:.0f}</ele>'
                   f"<name>{escape(name)}</name><type>{p['kind']}</type></wpt>")
    for r in data["routes"]:
        title = f"{r['num']}. {r['name']}" if r["kind"] == "open" else f"CLOSED: {r['name']}"
        segs = "".join(f"<trkseg>{coords_gpx(l)}</trkseg>" for l in r["lines"])
        out.append(f"<trk><name>{escape(title)}</name><desc>{escape(note(r))}</desc>{segs}</trk>")
    out.append(f"<trk><name>Closure area boundary (approximate)</name><desc>{escape(WARNING)}</desc>"
               f"<trkseg>{coords_gpx(data['closure'])}</trkseg></trk>")
    out.append("</gpx>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def kml_color(hex_rgb, alpha="ff"):
    r, g, b = hex_rgb[1:3], hex_rgb[3:5], hex_rgb[5:7]
    return f"{alpha}{b}{g}{r}"


def write_kml(data, path):
    styles = [f'<Style id="r{n}"><LineStyle><color>{kml_color(c)}</color><width>4</width></LineStyle></Style>'
              for n, c in COLORS.items()]
    styles.append(f'<Style id="closed"><LineStyle><color>{kml_color("#c40018")}</color><width>3</width></LineStyle></Style>')
    styles.append(f'<Style id="area"><LineStyle><color>{kml_color("#c40018")}</color><width>2</width></LineStyle>'
                  f'<PolyStyle><color>{kml_color("#d62728", "40")}</color></PolyStyle></Style>')

    def placemark(name, desc, style, geom):
        return (f"<Placemark><name>{escape(name)}</name><description>{escape(desc)}</description>"
                f"<styleUrl>#{style}</styleUrl>{geom}</Placemark>")

    def lines(r):
        return "<MultiGeometry>" + "".join(
            f"<LineString><tessellate>1</tessellate><coordinates>{coords_kml(l)}</coordinates></LineString>"
            for l in r["lines"]) + "</MultiGeometry>"

    open_routes = [placemark(f"{r['num']}. {r['name']}", note(r), f"r{r['num']}", lines(r))
                   for r in sorted(data["routes"], key=lambda r: r["num"]) if r["kind"] == "open"]
    closed = [placemark(r["name"], note(r), "closed", lines(r)) for r in data["routes"] if r["kind"] == "closed"]
    area = placemark("Closure area (approximate)", WARNING, "area",
                     "<Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>"
                     f"{coords_kml(data['closure'] + data['closure'][:1])}</coordinates></LinearRing>"
                     "</outerBoundaryIs></Polygon>")
    points = [placemark(f"{name} ({p['ft']:,} ft)" if p["kind"] == "peak" else name, p["kind"], "r11",
                        f"<Point><coordinates>{p['lonlat'][0]:.6f},{p['lonlat'][1]:.6f}</coordinates></Point>")
              for name, p in data["points"].items()]

    def folder(name, items):
        return f"<Folder><name>{name}</name>{''.join(items)}</Folder>"

    doc = ('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f"<name>Mt. Baldy closure routes</name><description>{escape(WARNING)}</description>"
           + "".join(styles)
           + folder("Routes outside the closure", open_routes)
           + folder("Closed trails and road", closed)
           + folder("Closure area (approximate)", [area])
           + folder("Peaks, trailheads and saddles", points)
           + "</Document></kml>\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


def main():
    site, maps, out = sys.argv[1:4]
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(site, out)
    for d in ("maps", "previews", "downloads"):
        os.makedirs(os.path.join(out, d))

    info = {}
    for name in sorted(f for f in os.listdir(maps) if f.endswith(".png")):
        src = os.path.join(maps, name)
        shutil.copy2(src, os.path.join(out, "maps", name))
        im = Image.open(src).convert("RGB")
        info[name] = (os.path.getsize(src), im.size)
        h = round(im.height * PREVIEW_WIDTH / im.width)
        im.resize((PREVIEW_WIDTH, h), Image.LANCZOS).save(
            os.path.join(out, "previews", name.replace(".png", ".jpg")), quality=86, optimize=True)
        print(f"{name}: {im.width}x{im.height}, preview {PREVIEW_WIDTH}x{h}")

    with open(os.path.join(maps, "routes.json"), encoding="utf-8") as f:
        data = json.load(f)
    for name, write in (("baldy_closure_routes.gpx", write_gpx), ("baldy_closure_routes.kml", write_kml)):
        path = os.path.join(out, "downloads", name)
        write(data, path)
        info[name] = (os.path.getsize(path), None)
        print(f"{name}: {human_size(info[name][0])}")

    page = os.path.join(out, "index.html")
    with open(page, encoding="utf-8") as f:
        html = f.read()

    def fill(m):
        kind, name = m.group(1), m.group(2)
        if name not in info:
            raise SystemExit(f"index.html refers to {name}, which the build did not produce")
        size, dims = info[name]
        return human_size(size) if kind == "SIZE" else f"{dims[0]:,} x {dims[1]:,} px"

    html = re.sub(r"%%(SIZE|DIMS) ([\w.]+)%%", fill, html)
    with open(page, "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    main()
