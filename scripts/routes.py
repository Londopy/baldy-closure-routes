"""Build route lines for the Baldy closure map.

Official Forest Service trail/road lines and Census TIGER roads are used where
they exist. Off-trail legs are traced on the DEM by least-cost path finding
(ridge, valley or gentlest line), so those are approximations.

Usage: python routes.py <dem.npz> <gis_dir> <out.json>
"""
import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import binary_dilation, uniform_filter
from skimage.draw import line as draw_line
from skimage.graph import route_through_array

from geo import Dem

FT = 3.28084


def geo_lines(geom):
    if not geom:
        return []
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    return list(geom["coordinates"])


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 92.0, (a[1] - b[1]) * 111.0)  # km, lon/lat


def chain(parts, start=None):
    """Order and orient polyline parts into one line. start = lon/lat to begin near."""
    parts = [list(p) for p in parts if len(p) > 1]
    if start is None:
        cur = parts.pop(0)
    else:
        i = min(range(len(parts)), key=lambda k: min(dist(parts[k][0], start), dist(parts[k][-1], start)))
        cur = parts.pop(i)
        if dist(cur[-1], start) < dist(cur[0], start):
            cur = cur[::-1]
    while parts:
        i = min(range(len(parts)), key=lambda k: min(dist(parts[k][0], cur[-1]), dist(parts[k][-1], cur[-1])))
        nxt = parts.pop(i)
        if dist(nxt[-1], cur[-1]) < dist(nxt[0], cur[-1]):
            nxt = nxt[::-1]
        cur = cur + nxt
    return cur


def nearest_idx(line, pt):
    return min(range(len(line)), key=lambda k: dist(line[k], pt))


def main():
    d = Dem(sys.argv[1])
    gis = sys.argv[2]
    z = d.z
    mpp = d.m_per_px()
    H, W = z.shape

    # every window and buffer below is a ground distance, so the traces behave the same at any DEM resolution
    def px(metres):
        return max(1, round(metres / mpp))

    def odd(n):
        return n if n % 2 else n + 1

    with open(os.path.join(gis, "fs_trails.json")) as f:
        fs_trails = json.load(f)["features"]
    with open(os.path.join(gis, "fs_roads.json")) as f:
        fs_roads = json.load(f)["features"]
    def is_road(f):
        # TIGER codes a few hiking trails as roads; drop those
        n = (f["properties"].get("NAME") or "")
        if n.endswith(" Trl") and not n.endswith("Truck Trl"):
            return False
        if "6W01" in n or f["properties"].get("MTFCC") == "S1710":
            return False
        return True

    tiger = {}
    for n in ("secondary", "local"):
        with open(os.path.join(gis, f"tiger_{n}.json")) as f:
            tiger[n] = [x for x in json.load(f)["features"] if is_road(x)]

    def trail(no, start=None):
        parts = [l for f in fs_trails if f["properties"]["trail_no"] == no for l in geo_lines(f["geometry"])]
        return chain(parts, start)

    def road(rid, start=None):
        parts = [l for f in fs_roads if f["properties"]["id"] == rid for l in geo_lines(f["geometry"])]
        return chain(parts, start)

    # ---------- DEM cost surfaces ----------
    tpi_s = z - uniform_filter(z, size=odd(px(205)))
    tpi_b = z - uniform_filter(z, size=odd(px(650)))
    gy, gx = np.gradient(z, mpp)
    slope = np.hypot(gx, gy)

    def rc(lonlat):
        c, r = d.ll_to_px(lonlat[0], lonlat[1])
        return int(min(max(round(r), 0), H - 1)), int(min(max(round(c), 0), W - 1))

    road_mask = np.zeros(z.shape, dtype=bool)

    def burn(mask, ln):
        for a, b in zip(ln[:-1], ln[1:]):
            r0, c0 = rc(a)
            r1, c1 = rc(b)
            rr, cc = draw_line(r0, c0, r1, c1)
            mask[rr, cc] = True

    # TIGER also carries some hiking trails as unnamed "roads": drop any TIGER line that mostly
    # coincides with a Forest Service trail line
    trail_mask = np.zeros(z.shape, dtype=bool)
    for f in fs_trails:
        for l in geo_lines(f["geometry"]):
            burn(trail_mask, l)
    trail_near = binary_dilation(trail_mask, iterations=px(47))

    def on_trail(f):
        pts = [rc(p) for l in geo_lines(f["geometry"]) for p in l]
        return bool(pts) and float(np.mean([trail_near[p] for p in pts])) > 0.6

    before = len(tiger["local"])
    tiger["local"] = [f for f in tiger["local"] if not on_trail(f)]
    print("TIGER local roads dropped as trail duplicates:", before - len(tiger["local"]))

    for f in fs_roads:
        for l in geo_lines(f["geometry"]):
            burn(road_mask, l)
    for grp in tiger.values():
        for f in grp:
            for l in geo_lines(f["geometry"]):
                burn(road_mask, l)

    cost = {
        "ridge": 1 + 25 * np.clip((6 - tpi_s) / 14, 0, 1) + 12 * np.clip((20 - tpi_b) / 60, 0, 1),
        "valley": 1 + 25 * np.clip((6 + tpi_s) / 14, 0, 1) + 12 * np.clip((20 + tpi_b) / 60, 0, 1),
        "direct": 1 + 5 * slope,
        "road": np.where(road_mask, 1.0, 60.0),
    }
    rows_i, cols_i = np.indices(z.shape)

    def disc(center, radius_px):
        return (rows_i - center[0]) ** 2 + (cols_i - center[1]) ** 2 <= radius_px ** 2

    def box(south, north, west, east):
        cw_, rn = d.ll_to_px(west, north)
        ce_, rs = d.ll_to_px(east, south)
        return (rows_i >= rn) & (rows_i <= rs) & (cols_i >= cw_) & (cols_i <= ce_)

    def path(a, b, mode, block=None):
        # search a window around the two ends rather than the whole DEM; 3 km of slack is far more
        # than any of these lines needs to detour
        m = px(3000)
        r0, r1 = max(min(a[0], b[0]) - m, 0), min(max(a[0], b[0]) + m + 1, H)
        c0, c1 = max(min(a[1], b[1]) - m, 0), min(max(a[1], b[1]) + m + 1, W)
        c = cost[mode][r0:r1, c0:c1]
        if block is not None:
            c = np.where(block[r0:r1, c0:c1], 1e6, c)
        idx, _ = route_through_array(c, (a[0] - r0, a[1] - c0), (b[0] - r0, b[1] - c0),
                                     fully_connected=True, geometric=True)
        return [(int(r) + r0, int(cc) + c0) for r, cc in idx]

    def ll(p):
        lon, lat = d.px_to_ll(p[1] + 0.5, p[0] + 0.5)
        return [lon, lat]

    def to_ll(pts):
        return [ll(p) for p in pts]

    def snap_max(lat, lon, radius_m=250):
        r, c = rc([lon, lat])
        w = max(1, int(radius_m / mpp))
        sub = z[r - w:r + w + 1, c - w:c + w + 1]
        rr, cc = np.unravel_index(np.argmax(sub), sub.shape)
        return r - w + rr, c - w + cc

    def snap_min(lat, lon, radius_m=250):
        r, c = rc([lon, lat])
        w = max(1, int(radius_m / mpp))
        sub = z[r - w:r + w + 1, c - w:c + w + 1]
        rr, cc = np.unravel_index(np.argmin(sub), sub.shape)
        return r - w + rr, c - w + cc

    def low_point(p):
        return min(p, key=lambda q: z[q])

    def ft(p):
        return float(z[p] * FT)

    # ---------- Peaks: DEM high points ----------
    P = {
        "Mt. Baldy": snap_max(34.2889, -117.6463),
        "West Baldy": snap_max(34.2871, -117.6537),
        "Mt. Harwood": snap_max(34.2871, -117.6343),
        "Dawson Pk": snap_max(34.3032, -117.6364),
        "Pine Mtn": snap_max(34.3137, -117.6443),
        "Wright Mtn": snap_max(34.3337, -117.6338),
        "Thunder Mtn": snap_max(34.2651, -117.6058),
        "Telegraph Pk": snap_max(34.2615, -117.5986),
        "Timber Mtn": snap_max(34.2451, -117.5938),
        "Bighorn Pk": snap_max(34.2337, -117.5976),
        "Ontario Pk": snap_max(34.2276, -117.6242),
        "Cucamonga Pk": snap_max(34.2227, -117.5852),
        "Etiwanda Pk": snap_max(34.2283, -117.5725),
        "Iron Mtn": snap_max(34.2884, -117.7134),
    }

    # ---------- Official lines ----------
    t_baldy = trail("237W12", start=[-117.6598, 34.2387])          # village -> summit
    t_backbone = trail("237W05", start=[-117.6088, 34.2753])       # Notch -> summit
    t_bowl_parts = [l for f in fs_trails if f["properties"]["trail_no"] == "237W02" for l in geo_lines(f["geometry"])]
    t_three_t = trail("237W06", start=[-117.6047, 34.2661])        # Thunder side -> Icehouse Saddle
    t_icehouse = trail("237W07A", start=[-117.6360, 34.2502])      # TH -> saddle
    t_chapman = trail("237W07", start=[-117.6220, 34.2489])
    t_ontario = trail("237W08", start=[-117.5944, 34.2392])        # saddle -> Ontario
    t_acorn = trail("337W01", start=[-117.6451, 34.3454])          # Wrightwood -> PCT
    t_nbb = trail("337W05.2", start=[-117.6364, 34.3293])          # TH -> Baldy summit
    t_pct = trail("332000.16", start=[-117.6364, 34.3293])         # N Backbone TH -> west
    t_mf = chain([trail("6W01.1"), trail("6W01.2")], start=[-117.5402, 34.2537])   # TH -> Icehouse Saddle
    t_cuc = trail("7W04.4", start=[-117.5943, 34.2390])            # saddle -> east
    t_heaton = trail("238W16", start=[-117.7613, 34.2418])         # Heaton Flat -> ridge
    r_3n06 = road("3N06", start=[-117.5042, 34.2643])              # Lytle Creek -> Stockton Flat
    r_3n06a = road("3N06A", start=[-117.5662, 34.2947])            # 3N06 junction -> Coldwater Cyn
    r_2n58 = road("2N58", start=[-117.5056, 34.2439])

    notch = rc(t_backbone[0])
    icehouse_saddle = rc(t_mf[-1])
    stockton = rc(r_3n06[-1])
    T = {
        "Stockton Flat (end of 3N06)": stockton,
        "Middle Fork TH": rc(t_mf[0]),
        "Acorn Trail TH (Wrightwood)": rc(t_acorn[0]),
        "N. Backbone TH": rc(t_nbb[0]),
        "Heaton Flat": rc(t_heaton[0]),
        "Manker Flat": rc([-117.6268, 34.2662]),
        "Icehouse Cyn TH": rc(t_icehouse[0]),
        "Mt. Baldy Village": rc(t_baldy[0]),
    }
    ridge_dawson_baldy = path(P["Dawson Pk"], P["Mt. Baldy"], "ridge")
    dawson_saddle = low_point(ridge_dawson_baldy)
    ridge_bighorn_cuc = path(P["Bighorn Pk"], P["Cucamonga Pk"], "ridge")
    cuc_saddle = low_point(ridge_bighorn_cuc)
    S = {
        "Baldy Notch": notch,
        "Icehouse Saddle": icehouse_saddle,
        "Dawson-Baldy saddle": dawson_saddle,
    }

    routes = []

    def add(num, name, lines, kind="open"):
        routes.append(dict(num=num, name=name, kind=kind, lines=[l for l in lines if len(l) > 1]))

    # 1 North Backbone: Acorn Trail + PCT link + North Devils Backbone trail
    j = nearest_idx(t_pct, t_acorn[-1])
    add(1, "North Backbone: Acorn Trail, PCT, Pine, Dawson, Baldy (official trail lines)",
        [t_acorn + t_pct[j::-1] + t_nbb])

    # 2 Baldy NE face from Stockton Flat (off trail, traced)
    canyon = low_point(path(P["Dawson Pk"], P["Mt. Harwood"], "direct"))
    add(2, "Baldy northeast face from Stockton Flat (off trail, traced)",
        [to_ll(path(stockton, canyon, "valley")[:-1] + path(canyon, P["Mt. Baldy"], "direct"))])

    # 3 Baldy north face via Fish Fork (schematic)
    ffb = snap_min(34.2985, -117.6520, 300)
    add(3, "Baldy north face via Fish Fork (technical, schematic)",
        [to_ll(path(dawson_saddle, ffb, "direct")[:-1] + path(ffb, P["Mt. Baldy"], "direct"))])

    # 4 San Antonio Ridge: Heaton Flats Trail then the ridge (traced)
    add(4, "San Antonio Ridge: Heaton Flats Trail, Iron Mtn, West Baldy, Baldy (ridge traced)",
        [t_heaton + to_ll(path(rc(t_heaton[-1]), P["Iron Mtn"], "ridge")[1:-1]
                          + path(P["Iron Mtn"], P["West Baldy"], "ridge")[:-1]
                          + path(P["West Baldy"], P["Mt. Baldy"], "ridge"))])

    # 5 Harwood NE ridge (off trail, traced; kept off the Backbone and south side)
    hw = P["Mt. Harwood"]
    bb = np.zeros(z.shape, dtype=bool)
    for q in (rc(p) for p in t_backbone):
        k = px(63)
        bb[max(q[0] - k, 0):q[0] + k + 1, max(q[1] - k, 0):q[1] + k + 1] = True
        bb[q[0]:, q[1]] = True
    # the north box also stops the lidar trace wandering onto the spur north of Stockton Flat
    hw_block = (bb & ~disc(hw, px(95))) | box(34.2960, 34.40, -117.75, -117.6040) \
        | box(34.2600, 34.2925, -117.6150, -117.5850)
    add(5, "Harwood northeast ridge from Stockton Flat (off trail, traced)",
        [to_ll(path(stockton, hw, "ridge", block=hw_block))])

    # 6 Road from Stockton Flat to Baldy Notch (snapped to mapped roads), then Thunder
    r6 = path(stockton, notch, "road")
    on_road = float(np.mean([road_mask[p] for p in r6]))
    print(f"route 6: {on_road:.0%} of the Stockton Flat - Notch line follows a mapped road")
    add(6, "Stockton Flat road to Baldy Notch, then Thunder Mtn (inside ski area)",
        [to_ll(r6[:-1] + path(notch, P["Thunder Mtn"], "ridge"))])

    # 7 Telegraph north side: Coldwater Canyon road 3N06A then off trail
    cw = snap_min(34.2700, -117.5985, 300)
    add(7, "Telegraph north side: Coldwater Canyon road (3N06A), then off trail (traced)",
        [r_3n06a + to_ll(path(rc(r_3n06a[-1]), cw, "valley")[1:-1] + path(cw, P["Telegraph Pk"], "direct"))])

    # 9 Middle Fork Trail to Icehouse Saddle, Cucamonga Peak Trail, summit spurs
    k_et = nearest_idx(t_cuc, ll(P["Etiwanda Pk"]))
    k_cu = nearest_idx(t_cuc, ll(P["Cucamonga Pk"]))
    add(9, "Middle Fork Trail, Icehouse Saddle, Cucamonga Peak Trail, Etiwanda Pk (official trail lines)",
        [t_mf + t_cuc[:k_et + 1],
         to_ll(path(rc(t_cuc[k_cu]), P["Cucamonga Pk"], "direct")),
         to_ll(path(rc(t_cuc[k_et]), P["Etiwanda Pk"], "direct"))])

    # 8 Telegraph east side from the Middle Fork Trail (off trail, traced, kept east of the crest)
    tp = P["Telegraph Pk"]
    crest_line = (path(P["Thunder Mtn"], tp, "ridge") + path(tp, P["Timber Mtn"], "ridge")
                  + path(P["Timber Mtn"], icehouse_saddle, "ridge"))
    crest = np.zeros(z.shape, dtype=bool)
    k, k3 = px(47), px(32)
    for q in crest_line:
        crest[q[0] - k:q[0] + k + 1, q[1] - k:q[1] + k + 1] = True
        crest[q[0], :q[1]] = True
    for q in (rc(p) for p in t_three_t):
        crest[q[0] - k3:q[0] + k3 + 1, q[1] - k3:q[1] + k3 + 1] = True
    k_mid = nearest_idx(t_mf, [-117.5840, 34.2530])
    add(8, "Telegraph east side from the Middle Fork Trail (off trail, traced)",
        [to_ll(path(rc(t_mf[k_mid]), tp, "ridge", block=crest & ~disc(tp, px(79))))])

    # 10 Bighorn from the Cucamonga-Bighorn saddle (traced)
    k_sad = nearest_idx(t_cuc, ll(cuc_saddle))
    add(10, "Bighorn Pk from the Cucamonga-Bighorn saddle (off trail, traced)",
        [to_ll(path(rc(t_cuc[k_sad]), P["Bighorn Pk"], "ridge"))])

    # 11 Timber from Icehouse Saddle (boundary ridge)
    add(11, "Timber Mtn from Icehouse Saddle (boundary ridge, gray area)",
        [to_ll(path(icehouse_saddle, P["Timber Mtn"], "ridge"))])

    # ---------- Closed trails / road ----------
    # The service road above San Antonio Falls is not in either road dataset: traced
    falls = path(T["Manker Flat"], notch, "direct")
    closed = [
        ("Mt. Baldy Trail / Bear Canyon (7W12)", [t_baldy]),
        ("Baldy Bowl / Ski Hut Trail (7W02)", t_bowl_parts),
        ("Devils Backbone (7W05)", [t_backbone]),
        ("Three T's (7W06)", [t_three_t]),
        ("Icehouse Canyon Trail", [t_icehouse]),
        ("Chapman Trail", [t_chapman]),
        ("Ontario Peak Trail (7W08)", [t_ontario]),
        ("Falls Rd / Notch service road (3N01), traced", [to_ll(falls)]),
    ]
    for name, lines in closed:
        add(0, name, lines, kind="closed")

    # ---------- Other official trails (context) ----------
    used = {"237W12", "237W02", "237W05", "237W06", "237W07A", "237W07", "237W08",
            "337W01", "337W05.2", "6W01.1", "6W01.2", "238W16"}
    other = []
    for f in fs_trails:
        if f["properties"]["trail_no"] not in used:
            other += geo_lines(f["geometry"])

    # ---------- Roads (context) ----------
    roads = dict(
        forest=[dict(id=f["properties"]["id"], name=(f["properties"]["name"] or "").strip(), lines=geo_lines(f["geometry"]))
                for f in fs_roads],
        highway=[dict(name=f["properties"].get("NAME") or "", lines=geo_lines(f["geometry"])) for f in tiger["secondary"]],
        local=[dict(name=f["properties"].get("NAME") or "", mtfcc=f["properties"].get("MTFCC"),
                    lines=geo_lines(f["geometry"])) for f in tiger["local"]],
    )

    # ---------- Approximate closure polygon ----------
    east_edge = (path(notch, P["Thunder Mtn"], "ridge")[:-1] + path(P["Thunder Mtn"], tp, "ridge")[:-1]
                 + path(tp, P["Timber Mtn"], "ridge")[:-1] + path(P["Timber Mtn"], icehouse_saddle, "ridge")[:-1]
                 + path(icehouse_saddle, P["Bighorn Pk"], "ridge")[:-1] + path(P["Bighorn Pk"], P["Ontario Pk"], "ridge"))
    poly = (t_baldy + t_backbone[::-1] + to_ll(east_edge)
            + [[-117.6335, 34.2265], [-117.6335, 34.2356], t_baldy[0]])

    pts = {}
    for kind, grp in (("peak", P), ("trailhead", T), ("saddle", S)):
        for k, v in grp.items():
            pts[k] = dict(lonlat=ll(v), ft=round(ft(v)), kind=kind)
            print(f"{k:30s} {ft(v):6.0f} ft  {ll(v)[1]:.4f},{ll(v)[0]:.4f}")

    def rnd(lines):
        return [[[round(x, 6), round(y, 6)] for x, y in l] for l in lines]

    out = dict(
        routes=[dict(num=r["num"], name=r["name"], kind=r["kind"], lines=rnd(r["lines"])) for r in routes],
        closure=rnd([poly])[0],
        other_trails=rnd(other),
        roads=dict(
            forest=[dict(id=r["id"], name=r["name"], lines=rnd(r["lines"])) for r in roads["forest"]],
            highway=[dict(name=r["name"], lines=rnd(r["lines"])) for r in roads["highway"]],
            local=[dict(name=r["name"], mtfcc=r["mtfcc"], lines=rnd(r["lines"])) for r in roads["local"]],
        ),
        points=pts,
    )
    with open(sys.argv[3], "w") as f:
        json.dump(out, f)
    for r in out["routes"]:
        km = sum(dist(a, b) for l in r["lines"] for a, b in zip(l[:-1], l[1:]))
        print(f"{r['num']:>2} {r['kind']:6s} {km:5.1f} km  {r['name']}")


if __name__ == "__main__":
    main()
