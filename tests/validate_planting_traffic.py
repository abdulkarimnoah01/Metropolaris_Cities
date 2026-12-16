"""Hython checks for independent planting choices and traffic at non-default fps."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import hou
from pxr import Usd, UsdGeom

otls = Path(os.getenv("METROPOLARIS_OTLS_DIR", Path(__file__).resolve().parents[1] / "otls"))
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.58")
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
hou.setFps(25)
city = hou.node("/stage").createNode(f"metropolaris::city::{version}")
city.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=300, grid_sizey=300,
                   grid_blockx=75, grid_blocky=75, traffic_mode="standard",
                   traffic_start=1001, traffic_end=1030, traffic_stride=1))
m = city.hdaModule()
with TemporaryDirectory() as tmp:
    path = Path(tmp, "tree.usda").as_posix()
    tree = Usd.Stage.CreateNew(path)
    tree.SetDefaultPrim(UsdGeom.Cube.Define(tree, "/Tree").GetPrim())
    tree.GetRootLayer().Save()
    del tree
    m._planting_write(city, "Park", [m.veg_layer(name="Canopy"), m.veg_layer(name="Grove")])
    assert city.parm("vl_pull1_1") and city.parm("vl_pull1_2") and city.parm("ml_pull1")
    city.parm("vl_files1_2").set(json.dumps([path]))
    groups = m.plantings_of(city)
    first, second = groups[0]["layers"]
    assert not m.veg_files(first) and m.veg_files(second) == [path]
    specs = {}
    models = m.veg_models(groups, specs)
    assert specs[models[path]]["file"] == path
    city.parm("vl_files1_2").set("")
    assert not m.veg_files(m.plantings_of(city)[0]["layers"][1])

stage = city.stage()
assert stage and not city.errors(), city.errors()
vehicles = [p.GetAttribute("positions") for p in stage.Traverse()
            if p.GetName() == "Vehicles" and p.IsA(UsdGeom.PointInstancer)]
samples = [a for a in vehicles if a.GetNumTimeSamples()]
assert samples and all(a.GetTimeSamples() == list(range(1001, 1031)) for a in samples)
assert any(a.Get(1001) != a.Get(1030) for a in samples)
print("OK", hou.applicationVersionString(), "independent layers, model resolution, 25 fps traffic")
