"""Assemble the GitHub Pages site: the page, full-size maps and previews.

Usage: python build_site.py <site_dir> <maps_dir> <out_dir>
"""
import os
import re
import shutil
import sys

from PIL import Image

PREVIEW_WIDTH = 1600


def human_size(n):
    return f"{n / 1e6:.1f} MB"


def main():
    site, maps, out = sys.argv[1:4]
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(site, out)
    os.makedirs(os.path.join(out, "maps"))
    os.makedirs(os.path.join(out, "previews"))

    pngs = sorted(f for f in os.listdir(maps) if f.endswith(".png"))
    info = {}
    for name in pngs:
        src = os.path.join(maps, name)
        shutil.copy2(src, os.path.join(out, "maps", name))
        im = Image.open(src).convert("RGB")
        info[name] = (os.path.getsize(src), im.size)
        h = round(im.height * PREVIEW_WIDTH / im.width)
        im.resize((PREVIEW_WIDTH, h), Image.LANCZOS).save(
            os.path.join(out, "previews", name.replace(".png", ".jpg")), quality=86, optimize=True)
        print(f"{name}: {im.width}x{im.height}, preview {PREVIEW_WIDTH}x{h}")

    page = os.path.join(out, "index.html")
    with open(page, encoding="utf-8") as f:
        html = f.read()

    def fill(m):
        kind, name = m.group(1), m.group(2)
        if name not in info:
            raise SystemExit(f"index.html refers to {name}, which is not in {maps}")
        size, (w, h) = info[name]
        return human_size(size) if kind == "SIZE" else f"{w:,} x {h:,} px"

    html = re.sub(r"%%(SIZE|DIMS) ([\w.]+)%%", fill, html)
    with open(page, "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    main()
