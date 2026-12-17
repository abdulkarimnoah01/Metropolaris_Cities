"""Hython regression for Match with a district model too large for uniform fitting."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import hou
from pxr import Usd, UsdGeom

otls = Path(os.getenv("METROPOLARIS_OTLS_DIR", Path(__file__).resolve().parents[1] / "otls"))
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.59")
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
city = hou.node("/stage").createNode(f"metropolaris::city::{version}")
city.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=400, grid_sizey=400,
                   grid_blockx=80, grid_blocky=80, zone_mode="auto", park_amount=0,
                   industrial_amount=1, zone_noise=0, lib_fill=0))
gen = city.node("generate")


def cook(mode, snapshot):
    city.setParms(dict(deploy=mode, deploy_assets=json.dumps(snapshot)))
    stage = gen.stage()
    assert stage and not gen.errors(), gen.errors()
    ix = city.hdaModule().lot_index(city.evalParm("city_root"))
    return {k: (ix["zone"][ix["row"][k]], p[0], p[1]) for k, p in ix["pick"].items()}


with TemporaryDirectory() as tmp:
    file = Path(tmp, "factory.usda").as_posix()
    model = Usd.Stage.CreateNew(file)
    cube = UsdGeom.Cube.Define(model, "/Factory")
    cube.AddScaleOp().Set((100, 30, 100))
    model.SetDefaultPrim(cube.GetPrim())
    model.GetRootLayer().Save()
    del cube, model
    factory = dict(asset="Factory", name="Factory", file=file, district="industrial", type="factory",
                   w=200, h=60, d=200, tris=12, lods=["", "", ""])
    base = cook("off", [factory])
    industrial = {k for k, row in base.items() if row[0] == "industrial"}
    assert industrial and industrial != set(base)
    match = cook("match", [factory])
    assert base.keys() == match.keys()
    for k in base:
        if k in industrial:
            assert match[k] == ("industrial", "factory", "fill"), match[k]
        else:
            assert match[k] == base[k]
    assert cook("match", []) == base
    assert cook("match", [dict(factory, file=file + ".missing")]) == base
    assert cook("match", [factory]) == match
    assert cook("off", [factory]) == base
    city.destroy()
    print("OK", hou.applicationVersionString(), len(industrial), "industrial lots, isolation, missing assets and Blocking")
