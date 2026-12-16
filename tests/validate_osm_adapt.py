"""Hython integration checks for GIS repair, two-click connection and distant sidewalks."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import hou
from pxr import UsdGeom

version = os.getenv("METROPOLARIS_CITY_VERSION", "1.58")
otls = Path(os.environ.get("METROPOLARIS_OTLS_DIR", Path(__file__).resolve().parents[1] / "otls"))
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
n = hou.node("/stage").createNode(f"metropolaris::city::{version}")
m = n.hdaModule()
g, w = n.node("generate"), n.node("sidewalks")
root = n.evalParm("city_root")


def road(name, pts, **tags):
    return dict(type="Feature", id=name, properties=dict(highway="residential", **tags),
                geometry=dict(type="LineString", coordinates=pts))


def area(name, x, y, kind):
    ring = [[x, y], [x+10, y], [x+10, y+10], [x, y+10], [x, y]]
    return dict(type="Feature", id=name, properties=dict(kind=kind),
                geometry=dict(type="Polygon", coordinates=[ring]))


def cook():
    s = n.stage()
    assert s and not n.errors() and not w.warnings(), (n.errors(), w.warnings())
    return s


def features():
    return {f["id"]: f for f in m.PLAN[root]["feats"]}


def report(s):
    return s.GetPrimAtPath(root).GetCustomDataByKey("metropolaris:adaptation")


a = road("a", [[0, 0], [100, 0]], oneway="yes")
b = road("b", [[130, 0], [260, 0]])
rows = [a, b, road("dup", [[100, 0], [0, 0]]), road("cross", [[60, -90], [60, 90]]),
        road("deck", [[90, -50], [90, 50]], level=1, bridge="yes"),
        road("path", [[140, -30], [200, -30]]), area("building", 200, 35, "footprint")]
rows[5]["properties"]["highway"] = "footway"
with TemporaryDirectory() as tmp:
    path = Path(tmp, "plan.geojson")

    def write(fs):
        path.write_text(json.dumps(dict(type="FeatureCollection", features=fs,
                                        metropolaris=dict(crs="local_m"))), encoding="utf8")
        g.cook(force=True)

    path.write_text(json.dumps(dict(type="FeatureCollection", features=rows,
                                    metropolaris=dict(crs="local_m"))), encoding="utf8")
    n.setParms(dict(plan_source="none", gis_file=path.as_posix(), osm_gap=35, paving_mode="basic"))
    original = path.read_bytes()
    assert not report(cook()) and len(features()) == len(rows)
    n.parm("osm_adapt").set("clean")
    assert report(cook())["links"] == 1
    f = features()
    assert f["gis_a"]["props"]["oneway"] == "yes" and "gis_dup" not in f
    assert (60., None, 0.) in f["gis_a"]["pts"] and len(f["gis_deck"]["pts"]) == 2
    assert "gis_path" in f and "gis_building" in f
    n.parm("osm_adapt").set("full")
    assert report(cook())["components"] == 1
    assert "gis_path" not in features() and "gis_building" not in features()
    assert path.read_bytes() == original
    n.parm("osm_keep").set(1)
    cook()
    assert "gis_building" in features()
    for kind in ("water", "nobuild", "footprint"):
        write([a, b, area("reserve", 110, -5, kind)])
        assert report(cook())["links"] == 0, kind
    write([road("left", [[0,0], [50,0], [50,50], [0,50], [0,0]]),
           road("right", [[80,0], [130,0], [130,50], [80,50], [80,0]])])
    assert report(cook())["components"] == 1
    n.parm("osm_gap").set(0)
    write([a, b])
    assert report(cook())["components"] == 2
    n.parm("osm_connect").pressButton()
    assert n.parm("ia_road_type").evalAsString() == "connect"
    ix = m.lot_index(root)
    ctx = {"__name__": "connect_qa", "kwargs": {"type": n.type()}}
    exec(n.type().definition().sections()["ViewerStateModule"].contents(), ctx)
    state = ctx["CityState"].__new__(ctx["CityState"])
    state.node, state.connect_key = n, None
    state.ghost = state.snapmark = state.loose = SimpleNamespace(show=lambda v: None, setGeometry=lambda g: None)
    state.scene_viewer = SimpleNamespace(beginStateUndo=lambda _: None, endStateUndo=lambda: None,
                                         setPromptMessage=lambda _: None)
    state._road_draw = lambda _: None
    state._hud = lambda: None
    state._road_clear()
    dev = SimpleNamespace(isShiftKey=lambda: False, isCtrlKey=lambda: False)
    for x in (100., 130.):
        state._road_mouse(hou.uiEventReason.Picked, dev, (x, 0., 0.), ix)
    assert len(m.authored_load(n.evalParm("authored"))["roads"]) == 1
    cook()
    assert len(m.connection_data(m.lot_index(root))[1]) == 2
    n.parm("authored").set("")
    write([road("long", [[0,0], [1400,0]]), road("branch", [[1250,0], [1180,110]]),
           road("arm", [[1250,0], [1310,105]])])
    n.parm("paving_mode").set("auto")
    s = cook()
    for name in ("Stonework", "Proxy", "Apron"):
        assert s.GetPrimAtPath(root+"/SidewalkKit/"+name), name
    assert not s.GetPrimAtPath(root+"/SidewalkKit/Surround")
    far = UsdGeom.Mesh.Get(s, root+"/SidewalkKit/Stonework")
    assert far.ComputePurpose() == "render"
    assert UsdGeom.Mesh.Get(s, root+"/SidewalkKit/Proxy").ComputePurpose() == "proxy"
    assert far.GetExtentAttr().Get()[1][0] > 1300
    before = g.cookCount()
    n.parm("paving_mode").set("basic")
    assert not cook().GetPrimAtPath(root+"/SidewalkKit/Proxy") and g.cookCount() == before
    if n.parm("osm_block"):
        # A single closed way with no external maps or manual zones.
        ring = road("ring", [[0,0], [510,0], [510,410], [0,410], [0,0]])
        n.setParms(dict(osm_adapt="advanced", osm_block=120, osm_keep=0, osm_gap=150,
                        zone_mode="off", core_size=.4, industrial_amount=.15, park_amount=0, osm_wide=0))
        write([ring])
        plan = features()
        stats = report(cook())
        assert stats["secondaryStreets"] > 0 and stats["components"] == 1 and stats["looseEnds"] == 0, stats
        zones = set(m.lot_index(root)["zone"])
        assert {"skyscraper", "commercial", "industrial", "residential"} <= zones, zones
        cached = g.cachedUserData("adapted_osm")[0]
        small = list(m.lot_index(root)["ids"])
        n.parm("osm_wide").set(1)
        cook()
        assert list(m.lot_index(root)["ids"]) != small and features() == plan
        n.parm("osm_wide").set(0)
        cook()
        assert list(m.lot_index(root)["ids"]) == small
        n.parm("osm_centerx").set(.24)
        cook()
        assert cached == g.cachedUserData("adapted_osm")[0] and features() == plan
        n.parm("osm_block").set(0)
        assert report(cook())["secondaryStreets"] == 0
        n.parm("osm_block").set(120)
        assert report(cook()) == stats and features() == plan
        reserve = area("lake", 0, 0, "water")
        reserve["geometry"]["coordinates"] = [[[1,1], [509,1], [509,409], [1,409], [1,1]]]
        write([ring, reserve])
        assert report(cook())["secondaryStreets"] == 0
        ring["properties"]["junction"] = "roundabout"
        write([ring])
        assert report(cook())["secondaryStreets"] == 0
        assert any(f["src"] == "adapt:roundabout" for f in features().values())
        # Without a crop, frontage lots on the outside of the ring remain valid.
        assert not any(0 < x < 510 and -410 < z < 0 for x, z in m.lot_index(root)["c"])
        print("OK Advanced block subdivision, zoning, cache, water and roundabout")
print("OK", hou.applicationVersionString(), "GIS modes, obstacles, loops, manual join and continuous paving")
