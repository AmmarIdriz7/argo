"""Build the pixel map of the demo: viewer/demo/mapdata.js (docs/plans/demo-map.md, section 8).

    python -m argo.eval.demo_map        (or: make demo-map)

Reads the coast (data/map/ne_50m_land.geojson) and the ports (configs/demo_ports.yaml). Writes:
- a grid of 408 x 493 cells in the Mercator projection: one column is 0.25 degrees of longitude, one row is 0.25
  "Mercator degrees", from latitude 62 (row 0, top) down to latitude -40;
- which cells are land (packed as run lengths), after opening narrow straits and rivers;
- for each port its cell and its dock cell: the nearest cell of the big sea (the sea area of the open Atlantic).

A move goes to one of the 8 neighbour cells, but never diagonally between two land cells. With this rule all docks
must be in one sea area, or the build fails and names the port. Same input gives the same bytes.
"""

from __future__ import annotations

import json
import math
from collections import deque

import numpy as np
import yaml
from matplotlib.path import Path as MPath

from argo.config import REPO
from argo.sim.course import Course

LON0, LON1, LAT0, LAT1, STEP = -60.0, 42.0, -40.0, 62.0, 0.25
MAX_DOCK = 4.0  # a dock is at most this many cells (straight-line distance) from its port
WORLD = REPO / "data/worlds/ext-1"


def merc(lat: float) -> float:
    """Mercator y of a latitude, in degrees."""
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def inv_merc(y: float) -> float:
    """Latitude of a Mercator y (the inverse of merc)."""
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


Y_TOP = merc(LAT1)
W = round((LON1 - LON0) / STEP)  # 408 columns
H = round((Y_TOP - merc(LAT0)) / STEP)  # 493 rows; the last one ends at latitude -39.966


def cell(lat: float, lon: float) -> tuple[int, int]:
    """(row, column) of the cell that holds this point. Row 0 is the north edge."""
    return int((Y_TOP - merc(lat)) // STEP), int((lon - LON0) // STEP)


def land_mask(polygons: list, lons: np.ndarray, lats: np.ndarray) -> np.ndarray:
    """True where the centre of a cell is inside a land polygon and not inside one of its holes.
    `polygons` are GeoJSON polygons (outer ring, then holes); `lons` are column centres, `lats` row centres."""
    gx, gy = np.meshgrid(lons, lats)
    pts = np.column_stack([gx.ravel(), gy.ravel()])
    land = np.zeros(len(pts), bool)
    for poly in polygons:
        ring = np.array(poly[0])
        lo, hi = ring.min(axis=0), ring.max(axis=0)
        idx = np.where((pts >= lo).all(axis=1) & (pts <= hi).all(axis=1))[0]  # only points in the bounding box
        if len(idx) == 0:
            continue
        inside = MPath(ring).contains_points(pts[idx])
        for hole in poly[1:]:
            inside &= ~MPath(np.array(hole)).contains_points(pts[idx])
        land[idx] |= inside
    return land.reshape(len(lats), len(lons))


def open_line(land: np.ndarray, a: tuple[int, int], b: tuple[int, int]) -> None:
    """Turn the cells on the straight line from cell a to cell b into sea, 2 cells wide (the cell and its right)."""
    n = 3 * max(abs(b[0] - a[0]), abs(b[1] - a[1])) + 2
    for t in np.linspace(0, 1, n):
        r, c = round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)
        land[r, c : c + 2] = False


def can_move(land: np.ndarray, r: int, c: int, dr: int, dc: int) -> bool:
    """May a ship go from (r, c) one step by (dr, dc)? The target must be sea, and a diagonal step may not pass
    between two land cells."""
    rr, cc = r + dr, c + dc
    if not (0 <= rr < land.shape[0] and 0 <= cc < land.shape[1]) or land[rr, cc]:
        return False
    return not (dr and dc and land[r, cc] and land[rr, c])


def sea_area(land: np.ndarray, start: tuple[int, int]) -> np.ndarray:
    """All sea cells a ship can reach from `start` (a flood fill with the move rule above)."""
    area = np.zeros(land.shape, bool)
    area[start] = True
    todo = deque([start])
    while todo:
        r, c = todo.popleft()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if (dr or dc) and can_move(land, r, c, dr, dc) and not area[r + dr, c + dc]:
                    area[r + dr, c + dc] = True
                    todo.append((r + dr, c + dc))
    return area


def dock_cell(area: np.ndarray, r: int, c: int) -> tuple[tuple[int, int], float]:
    """The nearest cell of `area` to (r, c), and its distance in cells. Ties: the first in row order."""
    rows, cols = np.where(area)
    d2 = (rows - r) ** 2 + (cols - c) ** 2
    k = int(d2.argmin())
    return (int(rows[k]), int(cols[k])), math.sqrt(d2[k])


def pack(land: np.ndarray) -> list[int]:
    """Run lengths of the mask read row by row: sea run, land run, sea run, ... The first run may be 0."""
    runs, value, n = [], False, 0
    for x in land.ravel():
        if x == value:
            n += 1
        else:
            runs.append(n)
            value, n = x, 1
    runs.append(n)
    return runs


def unpack(runs: list[int], w: int, h: int) -> np.ndarray:
    """The inverse of pack: a bool mask of h rows and w columns (True is land)."""
    flat = np.concatenate([np.full(n, i % 2 == 1) for i, n in enumerate(runs)])
    return flat.reshape(h, w)


def build(geojson: dict, cfg: dict, port_ids: set[str]) -> dict:
    """The whole map as a plain dict. Fails with a clear message when ports or docks are wrong."""
    if set(cfg["ports"]) != port_ids:
        raise ValueError(f"ports in config differ from the world: missing {sorted(port_ids - set(cfg['ports']))}, "
                         f"unknown {sorted(set(cfg['ports']) - port_ids)}")  # fmt: skip
    lons = LON0 + (np.arange(W) + 0.5) * STEP
    lats = np.array([inv_merc(Y_TOP - (r + 0.5) * STEP) for r in range(H)])
    polygons = []
    for f in geojson["features"]:
        g = f["geometry"]
        polygons += [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    land = land_mask(polygons, lons, lats)
    for points in cfg["carve"].values():
        for a, b in zip(points, points[1:], strict=False):
            open_line(land, cell(*a), cell(*b))
    area = sea_area(land, cell(*cfg["open_sea"]))
    ports = {}
    for pid, p in sorted(cfg["ports"].items()):
        r, c = cell(p["lat"], p["lon"])
        (dr, dc), dist = dock_cell(area, r, c)
        if dist > MAX_DOCK:
            raise ValueError(f"port {pid}: the big sea is {dist:.1f} cells away (at most {MAX_DOCK:g} allowed)")
        ports[pid] = {"lat": p["lat"], "lon": p["lon"], "cell": [c, r], "dock": [dc, dr], "label": p["label"]}
    return {"w": W, "h": H, "step": STEP, "lon0": LON0, "lon1": LON1, "lat0": LAT0, "lat1": LAT1,
            "y_top": round(Y_TOP, 9), "land_runs": pack(land), "ports": ports}  # fmt: skip


def to_js(data: dict) -> str:
    """The text of mapdata.js: one line of JSON with sorted keys, so the same map gives the same bytes."""
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return f"// generated by src/argo/eval/demo_map.py (make demo-map), do not edit\nwindow.ARGO_MAP = {text};\n"


def main() -> None:
    geojson = json.loads((REPO / "data/map/ne_50m_land.geojson").read_text())
    cfg = yaml.safe_load((REPO / "configs/demo_ports.yaml").read_text())
    port_ids = set(Course.from_world(WORLD).port_name)
    out = REPO / "viewer/demo/mapdata.js"
    data = build(geojson, cfg, port_ids)
    out.write_text(to_js(data))
    print(f"wrote {out.relative_to(REPO)}: {W} x {H} cells, {len(data['ports'])} ports, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
