"""Draw the home page map: Point Defiance, its contour lines, and Kyle's run.

Writes data/loop.json, which layouts/partials/loop-map.html turns into SVG.
Only needs re-running if the route or the styling of the geometry changes.

    python -m venv tools/map/.venv
    tools/map/.venv/bin/pip install -r tools/map/requirements.txt
    tools/map/.venv/bin/python tools/map/build_map.py

Sources (downloads are cached in tools/map/.cache/):
  - Roads, trails and landmarks: OpenStreetMap (ODbL, credit shown on the map)
  - Elevation: USGS 3D Elevation Program lidar (public domain)
"""
import heapq
import json
import math
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import contourpy
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
CACHE = HERE / ".cache"
OUT = HERE.parent.parent / "data" / "loop.json"

# Area to download (lon/lat): the park plus a little water around it.
WEST, SOUTH, EAST, NORTH = -122.556, 47.297, -122.508, 47.322

# The run: in from SAMI, clockwise round Five Mile Drive, out to N Defiance St.
START_NODE = "6525759984"  # OSM node: SAMI
FINISH_WAY = "12218216"    # OSM way: North Defiance Street (the run ends at its park end)
LOOP_NAME = "Five Mile Drive"

LABELS = {  # OSM name -> label on the map (wayfinding only)
    "Owen Beach Snackhouse": "Owen Beach",
    "Welcome to Fort Nisqually Living History Museum": "Fort Nisqually",
    "Narrows Viewpoint": "Narrows Viewpoint",
    "Gig Harbor Viewpoint": "Gig Harbor Viewpoint",
    "Mountaineer Tree": "Mountaineer Tree",
    "Vashon Island Viewpoint": "Vashon Viewpoint",
}

CONTOUR_STEP, CONTOUR_MAJOR = 5, 25  # metres
SHORE = 2.0                          # metres; the lidar sees the water surface at ~0–1 m
UA = {"User-Agent": "krwenholz.com map builder (one-off)"}


def fetch(url, name):
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            path.write_bytes(r.read())
    return path


# ---------------------------------------------------------------- OSM
osm = ET.parse(fetch(
    f"https://api.openstreetmap.org/api/0.6/map?bbox={WEST},{SOUTH},{EAST},{NORTH}", "park.osm")).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in osm.iter("node")}
node_tags = {n.get("id"): {t.get("k"): t.get("v") for t in n.findall("tag")} for n in osm.iter("node")}
ways = {w.get("id"): ({t.get("k"): t.get("v") for t in w.findall("tag")},
                      [nd.get("ref") for nd in w.findall("nd")]) for w in osm.findall("way")}

COS = math.cos(math.radians((SOUTH + NORTH) / 2))


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * COS)


# Five Mile Drive is mapped as ~20 ways; chain them end to end into one loop.
segments = [refs for tags, refs in ways.values() if tags.get("name") == LOOP_NAME]
ends = {}
for i, refs in enumerate(segments):
    ends.setdefault(refs[0], []).append(i)
    ends.setdefault(refs[-1], []).append(i)
loop = [next(n for n, s in ends.items() if len(s) == 1)]
used = set()
while True:
    nxt = next((i for i in ends[loop[-1]] if i not in used), None)
    if nxt is None:
        break
    used.add(nxt)
    refs = segments[nxt]
    loop += (refs if refs[0] == loop[-1] else refs[::-1])[1:]
assert len(used) == len(segments), "Five Mile Drive no longer chains into one line"
# Shoelace area with lat as y: negative means clockwise on a north-up map.
area = sum(nodes[a][1] * nodes[b][0] - nodes[b][1] * nodes[a][0] for a, b in zip(loop, loop[1:] + loop[:1]))
if area > 0:
    loop.reverse()

# Walking graph, with trails a little cheaper than roads so routes prefer them.
COST = {"footway": .8, "path": .8, "track": .8, "steps": 1, "pedestrian": .9, "cycleway": 1,
        "service": 1.1, "tertiary": 1, "tertiary_link": 1.2, "unclassified": 1.2,
        "residential": 1.3, "living_street": 1.2}
graph = {}
for tags, refs in ways.values():
    if tags.get("highway") in COST:
        for a, b in zip(refs, refs[1:]):
            w = metres(nodes[a], nodes[b]) * COST[tags["highway"]]
            graph.setdefault(a, []).append((b, w))
            graph.setdefault(b, []).append((a, w))


def shortest_from(src):
    dist, prev, queue = {src: 0}, {}, [(0, src)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist[u]:
            continue
        for v, w in graph.get(u, ()):
            if d + w < dist.get(v, math.inf):
                dist[v], prev[v] = d + w, u
                heapq.heappush(queue, (d + w, v))
    return dist, prev


def path_to(prev, src, dst):
    out = [dst]
    while out[-1] != src:
        out.append(prev[out[-1]])
    return out[::-1]


start = min(graph, key=lambda n: metres(nodes[n], nodes[START_NODE]))
finish_refs = ways[FINISH_WAY][1]
finish = max((finish_refs[0], finish_refs[-1]), key=lambda n: nodes[n][0])  # northern (park) end
from_start, prev_s = shortest_from(start)
from_finish, prev_f = shortest_from(finish)

join = min(range(len(loop)), key=lambda i: from_start.get(loop[i], math.inf))
lap = loop[join:] + loop[1:join + 1]  # one clockwise lap starting where we join
leave = min(range(int(len(lap) * .7), len(lap)), key=lambda i: from_finish.get(lap[i], math.inf))
route = path_to(prev_s, start, lap[0])[:-1] + lap[:leave + 1] + path_to(prev_f, finish, lap[leave])[::-1][1:]
miles = sum(metres(nodes[a], nodes[b]) for a, b in zip(route, route[1:])) / 1609.344

# ---------------------------------------------------------------- projection
pad = .003
lats = [nodes[n][0] for n in route + loop]
lons = [nodes[n][1] for n in route + loop]
top, bottom = max(lats) + pad, min(lats) - pad
left, right = min(lons) - pad / COS, max(lons) + pad / COS
W = 1000
SCALE = W / ((right - left) * COS)
H = round((top - bottom) * SCALE)


def xy(lat, lon):
    return (lon - left) * COS * SCALE, (top - lat) * SCALE


def simplify(pts, eps):
    """Douglas–Peucker."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    seg = math.hypot(x2 - x1, y2 - y1) or 1
    far, idx = 0, 0
    for i, (x, y) in enumerate(pts[1:-1], 1):
        d = abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / seg
        if d > far:
            far, idx = d, i
    if far <= eps:
        return [pts[0], pts[-1]]
    return simplify(pts[:idx + 1], eps)[:-1] + simplify(pts[idx:], eps)


def svg_path(pts, eps=.8, closed=False):
    """Simplified, relative SVG path data (smaller than absolute coordinates)."""
    if closed and len(pts) > 4:  # a ring starts and ends on one point: simplify each half
        mid = len(pts) // 2
        pts = simplify(pts[:mid + 1], eps)[:-1] + simplify(pts[mid:], eps)
    else:
        pts = simplify(pts, eps)
    pts = [(round(x, 1), round(y, 1)) for x, y in pts]
    out = [f"M{pts[0][0]:g} {pts[0][1]:g}"]
    out += [f"l{round(x - px, 1):g} {round(y - py, 1):g}" for (px, py), (x, y) in zip(pts, pts[1:])]
    return "".join(out) + ("z" if closed else "")


# ---------------------------------------------------------------- elevation
meta = json.loads(fetch(
    "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
    f"?bbox={WEST},{SOUTH},{EAST},{NORTH}&bboxSR=4326&imageSR=4326&size=1400,1000"
    "&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=json", "dem.json").read_text())
dem = np.array(Image.open(fetch(meta["href"], "dem.tif")), dtype=float)
dem[~np.isfinite(dem) | (dem < -50) | (dem > 500)] = 0  # no-data cells
k = 5  # box blur so lidar noise doesn't make fuzzy contours
c = np.pad(np.cumsum(np.cumsum(np.pad(dem, k // 2, mode="edge"), 0), 1), ((1, 0), (1, 0)))
dem = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
# The service widens the extent to keep pixels square; use the extent it reports.
ext = meta["extent"]
rows, cols = dem.shape
gx = (np.linspace(ext["xmin"], ext["xmax"], cols) - left) * COS * SCALE
gy = (top - np.linspace(ext["ymax"], ext["ymin"], rows)) * SCALE
contours = contourpy.contour_generator(*np.meshgrid(gx, gy), dem, line_type="Separate", fill_type="OuterOffset")


def lines(level, min_len=25, eps=.9):
    out = []
    for line in contours.lines(level):
        pts = [(float(x), float(y)) for x, y in line]
        if len(pts) > 2 and sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) >= min_len:
            out.append(svg_path(pts, eps, math.dist(pts[0], pts[-1]) < 1))
    return out


land = []
for poly, offsets in zip(*contours.filled(SHORE, 1e4)):
    rings = [poly[a:b] for a, b in zip(offsets, offsets[1:])]
    if len(rings[0]) >= 20:
        land.append("".join(svg_path([(float(x), float(y)) for x, y in r], .7, True) for r in rings))
minor, major = [], []
for level in range(CONTOUR_STEP * 2, int(dem.max()) + 1, CONTOUR_STEP):
    (major if level % CONTOUR_MAJOR == 0 else minor).extend(lines(level))

# ---------------------------------------------------------------- output
labels = []
for nid, tags in node_tags.items():
    name = LABELS.get(tags.get("name"))
    if name and name not in [l["text"] for l in labels]:
        x, y = xy(*nodes[nid])
        labels.append({"text": name, "x": round(x), "y": round(y)})
sx, sy = xy(*nodes[start])
fx, fy = xy(*nodes[finish])
OUT.write_text(json.dumps({
    "width": W, "height": H, "miles": round(miles, 1),
    "land": land, "shore": lines(SHORE, min_len=60, eps=.7), "minor": minor, "major": major,
    "route": svg_path([xy(*nodes[n]) for n in route], .5),
    "start": {"text": "SAMI", "x": round(sx), "y": round(sy)},
    "finish": {"text": "N Defiance St", "x": round(fx), "y": round(fy)},
    "labels": sorted(labels, key=lambda l: l["text"]),
}, separators=(",", ":")) + "\n")
print(f"{OUT.relative_to(HERE.parent.parent)}: {miles:.2f} mi, {len(minor) + len(major)} contours, "
      f"{OUT.stat().st_size // 1024} KB")
