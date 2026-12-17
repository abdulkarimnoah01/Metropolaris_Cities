"""H22 hython. 1.59 street and traffic lighting: Lookdev > Lighting parameters, the lighting stage, the Lookdev HUD."""
from pathlib import Path
import os

import hou
from pxr import Usd, UsdGeom, UsdLux

root_dir = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.59")
hou.hda.installFile(str(root_dir/"otls"/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
n = hou.node("/stage").createNode(f"metropolaris::city::{version}")
m = n.hdaModule()
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80, grid_blocky=80,
                lay_people=0, lay_trees=0, look="night"))
root = "/World/City"


def stage():
    s = n.stage()
    assert s and not n.errors(), (n.errors(), [(c.path(), c.errors()) for c in n.children() if c.errors()])
    return s


# ----- Task 1: the parameters
def folder_of(name):
    ptg, out, t = n.parmTemplateGroup(), [], name
    while True:
        try:
            f = ptg.containingFolder(t)
        except hou.OperationFailed:
            return out
        out.append(f.label())
        t = f


NEW = ["lamp_on", "lamp_when", "lamp_intensity", "lamp_exposure", "lamp_color", "lamp_temp_on", "lamp_temp", "lamp_spread",
       "lamp_softness", "lamp_bulb", "lamp_view", "lamp_view_limit", "sig_on", "sig_exposure", "sig_red", "sig_amber", "sig_green",
       "sig_spread", "sig_softness"]
for k in NEW + ["traffic_glow", "traffic_spill", "traffic_light_limit"]:
    assert n.parm(k) or n.parmTuple(k), k
    assert "Lighting" in folder_of(k) and "Lookdev" in folder_of(k), (k, folder_of(k))
assert n.evalParm("traffic_glow") == 6 and n.evalParm("traffic_spill") == 1 and n.evalParm("traffic_light_limit") == 24
assert n.parm("lamp_when").evalAsString() == "auto" and n.evalParm("lamp_temp") == 3200 and n.evalParm("lamp_spread") == 110
stage()
counts = lambda: [n.node(k).cookCount() for k in ("generate", "sidewalks", "optimize")]
before = counts()
for k, v in (("lamp_intensity", 2.), ("sig_red", 2.), ("traffic_glow", 3.)):
    n.parm(k).set(v)
    stage()
assert counts() == before, (counts(), before)
n.parm("sig_red").set(1.)
n.parm("traffic_glow").set(6.)
print("OK lighting parameters in Lookdev > Lighting, lighting edits never recook the city")
