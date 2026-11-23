"""The map builder of the demo (src/argo/eval/demo_map.py). Small cases are worked out by hand."""

import json
import math

import numpy as np
import pytest
import yaml

from argo.config import REPO
from argo.eval import demo_map as dm
from argo.sim.course import Course

MAPDATA = REPO / "viewer/demo/mapdata.js"


def square(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


# A 7 x 7 world. Column centres are x = 0.5 .. 6.5, row centres y = 6.5 (row 0, north) .. 0.5 (row 6).
LONS = np.arange(7) + 0.5
LATS = 6.5 - np.arange(7)
BAR = [square(0, 3, 7, 4)]  # a land bar over the whole of row 3: it cuts the sea into north and south
ISLAND = [square(1, 5, 2, 6)]  # one land cell: row 1, column 1


def tiny_land():
    return dm.land_mask([BAR, ISLAND], LONS, LATS)


def test_mask_by_hand():
    land = tiny_land()
    want = np.zeros((7, 7), bool)
    want[3, :] = True
    want[1, 1] = True
    assert (land == want).all()


def test_mask_minds_holes():
    bar_with_hole = [square(0, 3, 7, 4), square(3, 3, 4, 4)]  # the cell in column 3 is a hole (water)
    land = dm.land_mask([bar_with_hole], LONS, LATS)
    assert land[3].tolist() == [True, True, True, False, True, True, True]


def test_strait_opens_the_south():
    land = tiny_land()
    north = dm.sea_area(land, (0, 0))
    assert north.sum() == 20  # rows 0 to 2 are 21 cells, minus the island
    assert not north[6, 6]
    dm.open_line(land, (3, 2), (3, 2))  # a strait, 2 cells wide: columns 2 and 3 of row 3
    assert land[3].tolist() == [True, True, False, False, True, True, True]
    both = dm.sea_area(land, (0, 0))
    assert both.sum() == 49 - 5 - 1  # all cells minus 5 land cells of the bar, minus the island
    assert both[6, 6]


def test_open_line_follows_the_line():
    land = np.ones((3, 5), bool)
    dm.open_line(land, (1, 0), (1, 2))
    assert land.tolist() == [[True] * 5, [False, False, False, False, True], [True] * 5]


def test_corner_rule():
    land = np.array([[False, True], [True, False]])  # diagonal between two land cells: closed
    assert dm.sea_area(land, (0, 0)).sum() == 1
    land = np.array([[False, True], [False, False]])  # only one side is land: the diagonal is open
    assert dm.can_move(land, 1, 0, -1, 1) is False  # target is land
    assert dm.can_move(land, 0, 0, 1, 1) is True


def test_dock_is_the_nearest_cell_of_the_area():
    land = tiny_land()
    dm.open_line(land, (3, 2), (3, 2))
    area = dm.sea_area(land, (0, 0))
    # a port on the bar at row 3, column 5: (2, 5) and (4, 5) are both 1 away; the first in row order wins
    assert dm.dock_cell(area, 3, 5) == ((2, 5), 1.0)
    assert dm.dock_cell(area, 0, 0) == ((0, 0), 0.0)


def test_pack_and_unpack_by_hand():
    land = np.array([[False, True, True], [False, False, True]])
    assert dm.pack(land) == [1, 2, 2, 1]
    assert dm.pack(np.array([[True, False]])) == [0, 1, 1]  # starts with land: the first sea run is 0
    assert (dm.unpack([1, 2, 2, 1], 3, 2) == land).all()
    big = tiny_land()
    assert (dm.unpack(dm.pack(big), 7, 7) == big).all()


def test_grid_and_cells():
    assert (dm.W, dm.H) == (408, 493)
    assert dm.cell(62.0, -60.0) == (0, 0)
    assert dm.cell(-39.96, 41.99) == (492, 407)  # 493 whole rows end at latitude -39.966, just above -40
    assert dm.merc(0.0) == pytest.approx(0.0, abs=1e-9)
    assert dm.inv_merc(dm.merc(45.0)) == pytest.approx(45.0)


def test_build_fails_when_ports_differ():
    cfg = {"ports": {"AAAAA": {}}, "carve": {}, "open_sea": [30.0, -30.0]}
    with pytest.raises(ValueError, match="BBBBB"):
        dm.build({"features": []}, cfg, {"AAAAA", "BBBBB"})


def test_build_fails_when_a_port_is_far_from_the_sea():
    # a square of land 20 x 20 degrees in the middle of the Atlantic, a port in its centre
    geo = {"features": [{"geometry": {"type": "Polygon", "coordinates": [square(-40, 0, -20, 20)]}}]}
    cfg = {"ports": {"MIDDL": {"lat": 10.0, "lon": -30.0, "label": [0, 0]}}, "carve": {}, "open_sea": [30.0, -30.0]}
    with pytest.raises(ValueError, match="MIDDL"):
        dm.build(geo, cfg, {"MIDDL"})


# ---------------------------------------------------------------- the real file (viewer/demo/mapdata.js)


def read_mapdata():
    text = MAPDATA.read_text()
    return json.loads(text.split("window.ARGO_MAP = ", 1)[1].rstrip().rstrip(";"))


def test_real_map_ports_and_docks():
    data = read_mapdata()
    world_ports = set(Course.from_world(dm.WORLD, verify=False).port_name)
    cfg = yaml.safe_load((REPO / "configs/demo_ports.yaml").read_text())
    assert set(data["ports"]) == world_ports == set(cfg["ports"])
    assert len(data["ports"]) == 39
    land = dm.unpack(data["land_runs"], data["w"], data["h"])
    assert land.shape == (493, 408)
    docks = []
    for pid, p in data["ports"].items():
        (x, y), (dx, dy) = p["cell"], p["dock"]
        assert math.hypot(x - dx, y - dy) <= 4, pid
        assert not land[dy, dx], pid
        docks.append((dy, dx))
    area = dm.sea_area(land, docks[0])
    assert all(area[d] for d in docks)
    assert area[dm.cell(30.0, -30.0)]  # and it is the big sea of the open Atlantic


def test_real_map_is_up_to_date_and_small():
    geo = json.loads((REPO / "data/map/ne_50m_land.geojson").read_text())
    cfg = yaml.safe_load((REPO / "configs/demo_ports.yaml").read_text())
    ports = set(cfg["ports"])
    assert dm.to_js(dm.build(geo, cfg, ports)) == MAPDATA.read_text()
    assert MAPDATA.stat().st_size < 200_000
