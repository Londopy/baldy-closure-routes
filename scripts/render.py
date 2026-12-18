"""Render shaded-relief maps with the route lines.

Usage: python render.py <dem.npz> <routes.json> <out_dir>
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon
from scipy.ndimage import gaussian_filter, uniform_filter1d

from geo import Dem

FT = 3.28084
COLORS = {
    1: "#1f77ff", 2: "#ff7f0e", 3: "#9467bd", 4: "#17becf", 5: "#e6c700",
    6: "#8c564b", 7: "#e377c2", 8: "#00a651", 9: "#0b3d91", 10: "#7fdb00", 11: "#666666",
}
HALO = [pe.withStroke(linewidth=2.6, foreground="white")]
ROAD_LABELS = [
    ("3N06 (Stockton Flat Rd)", (-117.5560, 34.2905), -18),
    ("3N06A", (-117.5800, 34.2880), 40),
    ("2N58 Middle Fork Rd", (-117.5230, 34.2475), 22),
    ("Lytle Creek Rd", (-117.5200, 34.2700), 35),
    ("Mt. Baldy Rd", (-117.6440, 34.2520), 50),
    ("Blue Ridge Rd (3N06)", (-117.6700, 34.3500), -35),
    ("Hwy 2", (-117.6900, 34.3690), -20),
    ("Glendora Ridge Rd", (-117.7000, 34.2260), 0),
    ("1N34 Big Tree Rd", (-117.5300, 34.2125), 0),
]
# where a route's number badge sits, as a fraction of its visible length (default halfway);
# route 9's halfway point is Icehouse Saddle, which already carries a label and route 11
BADGE_AT = {9: 0.7}
OFFSETS = {
    "Stockton Flat (end of 3N06)": ((8, 8), "left"),
    "N. Backbone TH": ((8, -4), "left"),
    "Acorn Trail TH (Wrightwood)": ((8, 6), "left"),
    "Mt. Baldy": ((2, 12), "center"),
    "West Baldy": ((-8, -24), "right"),
    "Mt. Harwood": ((8, 8), "left"),
    "Dawson Pk": ((8, 6), "left"),
    "Pine Mtn": ((8, 6), "left"),
    "Thunder Mtn": ((-8, 4), "right"),
    "Telegraph Pk": ((9, 2), "left"),
    "Timber Mtn": ((9, 2), "left"),
    "Bighorn Pk": ((-8, -22), "right"),
    "Ontario Pk": ((-6, 8), "right"),
    "Cucamonga Pk": ((8, -20), "left"),
    "Etiwanda Pk": ((8, 6), "left"),
    "Icehouse Saddle": ((10, 2), "left"),
    "Baldy Notch": ((8, 6), "left"),
    "Dawson-Baldy saddle": ((10, -16), "left"),
}


def smooth(xy, k=7):
    a = np.asarray(xy, dtype=float)
    if len(a) < k + 2:
        return a
    s = uniform_filter1d(a, size=k, axis=0, mode="nearest")
    s[0], s[-1] = a[0], a[-1]
    return s


def use_inter():
    # bundled so the maps come out the same on any machine, not in whatever font matplotlib finds
    fonts = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
    for style in ("Regular", "Bold", "Italic"):
        font_manager.fontManager.addfont(os.path.join(fonts, f"Inter-{style}.ttf"))
    plt.rcParams["font.family"] = "Inter"


def main():
    use_inter()
    d = Dem(sys.argv[1])
    with open(sys.argv[2]) as f:
        R = json.load(f)
    out_dir = sys.argv[3]
    z = d.z
    zf = gaussian_filter(z, 0.8) * FT
    mpp = d.m_per_px()

    def px(lonlat):
        return np.array([d.ll_to_px(lon, lat) for lon, lat in lonlat])

    cmap = LinearSegmentedColormap.from_list("land", [
        (0.00, "#8fa38a"), (0.30, "#b7c2a0"), (0.55, "#d8d2b4"),
        (0.75, "#e9e4d6"), (0.90, "#f6f5f2"), (1.00, "#ffffff")])
    ls = LightSource(azdeg=315, altdeg=42)
    rgb = ls.shade(zf, cmap=cmap, vert_exag=1.6, dx=mpp * FT, dy=mpp * FT,
                   blend_mode="soft", vmin=1500, vmax=10200)

    views = {
        "overview": dict(w=-117.785, e=-117.515, s=34.198, n=34.372, size=(15, 14.6),
                         title="Mt. Baldy area: routes outside the Dec 21, 2026 to Jan 20, 2027 closure"),
        "baldy_north": dict(w=-117.700, e=-117.585, s=34.262, n=34.358, size=(13, 14.9),
                            title="Baldy, Harwood, Dawson, Pine: north-side routes"),
        "east_side": dict(w=-117.650, e=-117.530, s=34.212, n=34.312, size=(13, 14.9),
                          title="Thunder, Telegraph, Timber, Cucamonga, Bighorn: east-side routes"),
    }

    for key, v in views.items():
        c0, r0 = d.ll_to_px(v["w"], v["n"])
        c1, r1 = d.ll_to_px(v["e"], v["s"])
        fig, ax = plt.subplots(figsize=v["size"], dpi=150)
        ax.imshow(rgb, interpolation="bilinear")
        big = key == "overview"
        ax.contour(zf, levels=np.arange(2000, 10500, 200 if not big else 500),
                   colors="#5b4a3a", linewidths=0.25, alpha=0.45)
        cs = ax.contour(zf, levels=np.arange(2000, 10500, 1000),
                        colors="#5b4a3a", linewidths=0.7, alpha=0.6)
        ax.clabel(cs, fmt="%d", fontsize=6, inline=True)

        # closure area
        poly = px(R["closure"])
        ax.add_patch(Polygon(poly, closed=True, facecolor="#d62728", alpha=0.13,
                             edgecolor="none", zorder=2))
        ax.add_patch(Polygon(poly, closed=True, facecolor="none", hatch="///",
                             edgecolor="#d62728", linewidth=0, alpha=0.35, zorder=2))

        def inview(p):
            return ((p[:, 0] > c0) & (p[:, 0] < c1) & (p[:, 1] > r0) & (p[:, 1] < r1))

        # --- roads ---
        for rd in R["roads"]["local"]:
            for l in rd["lines"]:
                p = px(l)
                ax.plot(p[:, 0], p[:, 1], color="#ffffff", lw=1.5, zorder=2.5, solid_capstyle="round",
                        path_effects=[pe.withStroke(linewidth=2.7, foreground="#555555")])
        for rd in R["roads"]["forest"]:
            for l in rd["lines"]:
                p = px(l)
                ax.plot(p[:, 0], p[:, 1], color="#f2d28a", lw=1.9, zorder=2.6, solid_capstyle="round",
                        path_effects=[pe.withStroke(linewidth=3.2, foreground="#4a3a1a")])
        for rd in R["roads"]["highway"]:
            for l in rd["lines"]:
                p = px(l)
                ax.plot(p[:, 0], p[:, 1], color="#ffd23f", lw=2.8, zorder=2.7, solid_capstyle="round",
                        path_effects=[pe.withStroke(linewidth=4.4, foreground="#333333")])

        # --- other official trails (context) ---
        for l in R["other_trails"]:
            p = px(l)
            ax.plot(p[:, 0], p[:, 1], color="#2f2f2f", lw=0.9, ls=(0, (3, 2)), zorder=3, alpha=0.85)

        # --- closed trails ---
        for r in R["routes"]:
            if r["kind"] != "closed":
                continue
            for l in r["lines"]:
                p = px(l)
                if "traced" in r["name"]:
                    p = smooth(p)
                ax.plot(p[:, 0], p[:, 1], color="#c40018", lw=2.0, ls=(0, (4, 1.6)), zorder=4,
                        path_effects=[pe.withStroke(linewidth=3.4, foreground="white", alpha=0.85)])

        # --- open routes ---
        for r in R["routes"]:
            if r["kind"] == "closed":
                continue
            col = COLORS[r["num"]]
            style = (0, (1, 1.4)) if r["num"] in (3, 11) else "-"
            for i, l in enumerate(r["lines"]):
                p = px(l)
                if "traced" in r["name"] or "schematic" in r["name"] or i > 0 or r["num"] in (6, 11):
                    p = smooth(p)
                ax.plot(p[:, 0], p[:, 1], color=col, lw=3.0, ls=style, zorder=5,
                        solid_capstyle="round", solid_joinstyle="round",
                        path_effects=[pe.withStroke(linewidth=5.0, foreground="black", alpha=0.55)])
            p = px(r["lines"][0])
            vis = np.where(inview(p))[0]
            if len(vis):
                # placed by distance along the visible line; traced legs carry far more points than roads
                seg = p[vis]
                run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(seg, axis=0).T))])
                m = seg[np.searchsorted(run, run[-1] * BADGE_AT.get(r["num"], 0.5))]
                ax.text(m[0], m[1], str(r["num"]), fontsize=10 if big else 12, weight="bold",
                        color="white", ha="center", va="center", zorder=8,
                        bbox=dict(boxstyle="circle,pad=0.25", fc=col, ec="black", lw=0.9))

        # --- road labels ---
        for text, (lon, lat), rot in ROAD_LABELS:
            c, rr = d.ll_to_px(lon, lat)
            if c0 < c < c1 and r0 < rr < r1:
                ax.text(c, rr, text, fontsize=7.5 if big else 9, color="#3a2a00", rotation=rot,
                        ha="center", va="center", zorder=8.5, style="italic", path_effects=HALO)

        for name, pt in R["points"].items():
            c, rr = d.ll_to_px(*pt["lonlat"])
            if not (c0 < c < c1 and r0 < rr < r1):
                continue
            off, ha = OFFSETS.get(name, ((7, 5), "left"))
            if pt["kind"] == "peak":
                ax.plot(c, rr, marker="^", ms=8, mfc="black", mec="white", mew=1.0, zorder=7)
                ax.annotate(f"{name}\n{pt['ft']:,} ft", (c, rr), xytext=off, ha=ha,
                            textcoords="offset points", fontsize=8.5 if big else 10,
                            weight="bold", zorder=9, path_effects=HALO, linespacing=0.95)
            elif pt["kind"] == "trailhead":
                ax.plot(c, rr, marker="s", ms=8, mfc="#ffffff", mec="black", mew=1.4, zorder=7)
                toff, tha = OFFSETS.get(name, ((8, -12), "left"))
                ax.annotate(name, (c, rr), xytext=toff, ha=tha, textcoords="offset points",
                            fontsize=8.5 if big else 10, style="italic", zorder=9, path_effects=HALO)
            else:
                if big and name == "Dawson-Baldy saddle":
                    continue
                ax.plot(c, rr, marker="o", ms=5, mfc="white", mec="black", mew=1.0, zorder=7)
                soff, sha = OFFSETS.get(name, ((7, -11), "left"))
                ax.annotate(name, (c, rr), xytext=soff, ha=sha, textcoords="offset points",
                            fontsize=7.5 if big else 9, zorder=9, path_effects=HALO)

        ax.set_xlim(c0, c1)
        ax.set_ylim(r1, r0)
        ax.set_xticks([])
        ax.set_yticks([])

        # scale bar (1 mile) and north arrow
        mile_px = 1609.344 / mpp
        sx = c0 + (c1 - c0) * 0.04
        sy = r1 - (r1 - r0) * 0.035
        ax.plot([sx, sx + mile_px], [sy, sy], color="black", lw=4, zorder=10,
                path_effects=[pe.withStroke(linewidth=6.5, foreground="white")])
        ax.text(sx + mile_px / 2, sy - (r1 - r0) * 0.012, "1 mile", ha="center", va="bottom",
                fontsize=10, weight="bold", zorder=10, path_effects=HALO)
        ax.annotate("N", xy=(c1 - (c1 - c0) * 0.04, r0 + (r1 - r0) * 0.05),
                    xytext=(c1 - (c1 - c0) * 0.04, r0 + (r1 - r0) * 0.12),
                    arrowprops=dict(arrowstyle="-|>", lw=2.2, color="black"),
                    ha="center", va="center", fontsize=13, weight="bold", zorder=10,
                    path_effects=HALO)

        handles = []
        for r in sorted((r for r in R["routes"] if r["kind"] != "closed"), key=lambda q: q["num"]):
            allp = np.vstack([px(l) for l in r["lines"]])
            if inview(allp).mean() <= 0.12:
                continue
            handles.append(Line2D([0], [0], color=COLORS[r["num"]], lw=3.2,
                                  ls=":" if r["num"] in (3, 11) else "-",
                                  label=f"{r['num']}. {r['name']}"))
        handles.append(Line2D([0], [0], color="#c40018", lw=2.0, ls="--",
                              label="Closed by the order: trails (official lines) and Falls Rd (approx.)"))
        handles.append(Patch(facecolor="#d62728", alpha=0.25, hatch="///", edgecolor="#d62728",
                             label="Closure area, approximate (ski area carve-out not shown)"))
        handles.append(Line2D([0], [0], color="#2f2f2f", lw=0.9, ls="--", label="Other Forest Service trails"))
        handles.append(Line2D([0], [0], color="#f2d28a", lw=2.4,
                              path_effects=[pe.withStroke(linewidth=3.8, foreground="#4a3a1a")],
                              label="Forest Service roads (dirt; may be gated or snowed in)"))
        handles.append(Line2D([0], [0], color="#ffffff", lw=1.8,
                              path_effects=[pe.withStroke(linewidth=3.0, foreground="#555555")],
                              label="Other roads (Census TIGER)"))
        handles.append(Line2D([0], [0], color="#ffd23f", lw=2.8,
                              path_effects=[pe.withStroke(linewidth=4.4, foreground="#333333")],
                              label="State highway"))
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.04),
                   ncol=2, fontsize=9.0 if big else 8.2, frameon=True,
                   facecolor="white", edgecolor="#444444", borderpad=0.7)
        sk_c, sk_r = d.ll_to_px(-117.6185, 34.2712)
        if c0 < sk_c < c1 and r0 < sk_r < r1:
            ax.text(sk_c, sk_r, "ski area\n(excluded)", fontsize=7.5 if big else 9, ha="center",
                    va="center", style="italic", color="#003b8e", zorder=9, path_effects=HALO)

        ax.set_title(v["title"], fontsize=15, weight="bold", pad=10)
        fig.text(0.5, 0.012,
                 "Trails and roads: official Forest Service and Census lines. Off-trail routes ('traced') are computer-drawn along "
                 "ridges and valleys, NOT GPS tracks. Not for navigation.\nClosure per Forest Order 05-01-26-16; check the official "
                 "Exhibit B map. Relief: AWS Terrain Tiles. Routes and heights: USGS 3DEP lidar.",
                 ha="center", va="bottom", fontsize=8.5, color="#222222")
        fig.subplots_adjust(left=0.01, right=0.99, top=0.962, bottom=0.225 if big else 0.2)
        out = f"{out_dir}/baldy_routes_{key}.png"
        fig.savefig(out, dpi=150)
        plt.close(fig)
        print("wrote", out)


if __name__ == "__main__":
    main()
