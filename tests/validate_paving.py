"""Cook standalone City nodes without external planners or helper nodes."""
from pathlib import Path
import os, hou, time
from pxr import Usd, UsdGeom, UsdShade
root = Path(__file__).resolve().parents[1]
otls = Path(os.getenv("METROPOLARIS_OTLS_DIR", root/"otls"))
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.59")
hou.hda.installFile(str(otls/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False, force_use_assets=True)
city = hou.node("/stage").createNode(f"metropolaris::city::{version}")
city.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=230, grid_sizey=230,
                   grid_blockx=70, grid_blocky=70, lay_roaddetail=1, merge_on=1))
walk = city.node("sidewalks")
gen = city.node("generate")
def stage():
    s = city.stage()
    assert s and not city.errors() and not walk.errors() and not walk.warnings(), (city.errors(), walk.errors(), walk.warnings())
    return s
start=time.monotonic()
s=stage()
base="/World/City/SidewalkKit/"
for name,purpose in [("Stonework","render"),("Proxy","proxy"),("Modules","render")]:
    p=s.GetPrimAtPath(base+name)
    assert p and UsdGeom.Imageable(p).ComputePurpose()==purpose,(name,city.warnings(),walk.warnings())
pi=UsdGeom.PointInstancer.Get(s,base+"Modules")
protos=[p.name for p in pi.GetPrototypesRel().GetTargets()]
print("Paving",hou.applicationVersionString(),time.monotonic()-start, protos)
assert {"Tactile_0","Grate_0","Cover_0"} <= set(protos)
before=gen.cookCount(),walk.cookCount()
city.parm("traffic_mode").set("lite")
hou.setFrame(7)
s=stage()
assert (gen.cookCount(),walk.cookCount())==before
stone=walk.cachedUserData("stonework")[2]
city.parm("lay_roaddetail").set(0)
s=stage()
assert walk.cachedUserData("stonework")[2] is stone
assert s.GetPrimAtPath(base+"Stonework").GetAttribute("points").Get()
before=gen.cookCount(),walk.cookCount()
city.parm("paving_mode").set("basic")
s=stage()
assert not s.GetPrimAtPath(base+"Stonework") and gen.cookCount()==before[0]
city.setParms({"paving_mode":"focus","paving_width":105,"paving_depth":105})
s=stage()
assert s.GetPrimAtPath(base+"Stonework") and gen.cookCount()==before[0]
key=walk.cachedUserData("sidewalk_plan")[0]
city.parm("sidewalk").set(2.4)
s=stage()
assert walk.cachedUserData("sidewalk_plan")[0]!=key
city.parm("lay_roads").set(0)
s=stage()
assert not s.GetPrimAtPath(base+"Stonework")
print("OK integrated paving, focus, basic, edit, traffic isolation and disable")

city.setParms(dict(lay_roads=1, paving_mode="basic", look="day", zone_mode="auto",
                   park_amount=1., zone_tint=0, grass_tex=1, grass_a="", grass_b=""))
def check_parks(material, textured):
    s = stage()
    parks = [p for p in s.Traverse() if str(p.GetPath()).endswith(("/Terrain/Zones/park", "/Terrain/Zones/x_park"))]
    assert parks
    for p in parks:
        mat = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
        assert mat.GetPath().name == material, mat.GetPath()
    files = {p.GetAttribute("inputs:file").Get().path for p in Usd.PrimRange(s.GetPrimAtPath("/World/City/Looks/grass"))
             if p.GetAttribute("inputs:file")}
    if textured:
        assert len(files) >= 4 and all(Path(f).is_file() for f in files), files
    else:
        assert not files, files

check_parks("grass", True)
city.parm("grass_tex").set(0)
check_parks("grass", False)
city.setParms(dict(grass_tex=1, zone_tint=1, look="plan"))
check_parks("zoneground_park", True)
city.parm("look").set("day")
check_parks("grass", True)
print("OK generated park lawns, textures, flat fallback and Zone Plan")
