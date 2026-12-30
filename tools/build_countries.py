"""Build the Globe Clock country outlines from Natural Earth (India point of view).

Input:  ne_10m_admin_0_countries_ind.geojson from Natural Earth v5.1.2 (public domain), e.g.
        https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_admin_0_countries_ind.geojson
Output: a JS file that sets window.<VAR> = { countries, borders, coast }.

How it shrinks 13 MB of outlines to a few MB without opening gaps between countries:
1. Round coordinates (shared border points stay identical in both neighbours).
2. Cut every ring into chains wherever the set of countries using an edge changes, so each
   shared border is one chain used by both neighbours.
3. Simplify each chain once (Douglas-Peucker) and give both neighbours the same result.
4. Edges used by two countries become 'borders', edges used once become 'coast'.

Usage:
  python build_countries.py <in.geojson> <out.js> <JS variable> <tolerance in degrees>
  python build_countries.py ne_10m_admin_0_countries_ind.geojson ../globe-clock/vendor/countries-fine.js WORLD_FINE 0.025
  python build_countries.py ne_10m_admin_0_countries_ind.geojson ../globe-clock/vendor/countries-fast.js WORLD_FAST 0.12
"""
import json
import math
import sys
from collections import defaultdict

src, out, var, tol = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
d = json.load(open(src, encoding="utf-8"))
Q = 4  # decimals kept while processing (~10 m)


def prep(ring):
    pts = []
    for p in ring:
        q = (round(p[0], Q), round(p[1], Q))
        if not pts or pts[-1] != q:
            pts.append(q)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    return pts if len(set(pts)) >= 3 else None


# ---- collect rings
rings = []   # list of point lists (open, no repeated end)
shape = []   # per feature: name, [[ring index, ...] per polygon]
for f in d["features"]:
    g = f["geometry"]
    if not g:
        continue
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    fp = []
    for poly in polys:
        idx = []
        for k, r in enumerate(poly):
            pr = prep(r)
            if pr is None:
                if k == 0:
                    break
                continue
            rings.append(pr)
            idx.append(len(rings) - 1)
        if idx:
            fp.append(idx)
    if fp:
        shape.append((f["properties"]["NAME"], fp))


def seg(a, b):
    return (a, b) if a <= b else (b, a)


owners = defaultdict(set)
for ri, r in enumerate(rings):
    for i in range(len(r)):
        owners[seg(r[i], r[(i + 1) % len(r)])].add(ri)
point_rings = defaultdict(set)
for ri, r in enumerate(rings):
    for p in r:
        point_rings[p].add(ri)


# ---- Douglas-Peucker
def dp(pts):
    if len(pts) <= 2:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        best, bi = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]
            dist = abs(dy * (x - x1) - dx * (y - y1)) / length if length else math.hypot(x - x1, y - y1)
            if dist > best:
                best, bi = dist, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


cache = {}


def simplify_chain(chain):
    key = tuple(chain)
    if key in cache:
        return cache[key]
    rkey = key[::-1]
    if rkey in cache:
        return cache[rkey][::-1]
    res = dp(chain)
    cache[key] = res
    return res


# ---- cut each ring into chains where the owner set changes (or at points shared by 3+ rings)
new_rings, kinds = {}, {}
for ri, r in enumerate(rings):
    n = len(r)
    own = [frozenset(owners[seg(r[i], r[(i + 1) % n])]) for i in range(n)]
    cuts = [i for i in range(n) if own[i] != own[i - 1] or len(point_rings[r[i]]) >= 3]
    if not cuts:
        # Whole ring is one chain (an island, or a country fully inside one neighbour):
        # start at the lowest point so both sides cut it the same way, and split it in two halves.
        s = min(range(n), key=lambda i: r[i])
        rr = r[s:] + r[:s]
        far = max(range(n), key=lambda i: (rr[i][0] - rr[0][0]) ** 2 + (rr[i][1] - rr[0][1]) ** 2)
        far = far if 0 < far < n else n // 2
        a = simplify_chain(rr[: far + 1])
        b = simplify_chain(rr[far:] + [rr[0]])
        pts = a[:-1] + b[:-1]
        chains = [(a, own[s % n]), (b, own[(s + far) % n])]
    else:
        chains = []
        for k, c in enumerate(cuts):
            e = cuts[(k + 1) % len(cuts)]
            idxs = list(range(c, e + 1)) if e > c else list(range(c, n)) + list(range(0, e + 1))
            chains.append((simplify_chain([r[i] for i in idxs]), own[c]))
        pts = []
        for ch, _ in chains:
            pts.extend(ch[:-1])
    new_rings[ri] = pts
    kinds[ri] = chains

# ---- features (drop rings that collapsed)
features = []
for name, fp in shape:
    polys = []
    for idx in fp:
        ext = new_rings[idx[0]]
        if len(set(ext)) < 3:
            continue
        poly = [ext + [ext[0]]]
        for h in idx[1:]:
            hr = new_rings[h]
            if len(set(hr)) >= 3:
                poly.append(hr + [hr[0]])
        polys.append(poly)
    if polys:
        features.append({"type": "Feature", "properties": {"name": name},
                         "geometry": {"type": "MultiPolygon",
                                      "coordinates": [[[list(p) for p in r] for r in poly] for poly in polys]}})

# ---- borders (each shared chain once) and coastlines
borders, coast, done = [], [], set()
for ri, chains in kinds.items():
    for ch, own in chains:
        if len(ch) < 2:
            continue
        if len(own) >= 2:
            key = tuple(ch) if tuple(ch) <= tuple(ch[::-1]) else tuple(ch[::-1])
            if key in done:
                continue
            done.add(key)
            borders.append(ch)
        else:
            coast.append(ch)

R = 3 if tol >= 0.01 else 4


def rnd(p):
    return [round(p[0], R), round(p[1], R)]


data = {
    "countries": {"type": "FeatureCollection", "features": [
        {**f, "geometry": {"type": "MultiPolygon",
                           "coordinates": [[[rnd(p) for p in r] for r in poly] for poly in f["geometry"]["coordinates"]]}}
        for f in features]},
    "borders": {"type": "MultiLineString", "coordinates": [[rnd(p) for p in line] for line in borders]},
    "coast": {"type": "MultiLineString", "coordinates": [[rnd(p) for p in line] for line in coast]},
}
text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("// Natural Earth 1:10m admin-0 countries, India point of view (public domain), simplified for Globe Clock.\n")
    fh.write(f"window.{var} = {text};\n")
pts = sum(len(r) for r in new_rings.values())
print(f"{out}: {len(features)} countries, {pts} points, {len(text) // 1024} KB")
