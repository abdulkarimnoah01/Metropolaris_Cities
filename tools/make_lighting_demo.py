"""Build the 1.60 street and traffic lighting demo without replacing existing HIP files.
Run in fresh hython with the checkout on HOUDINI_PATH: HOUDINI_PATH="<checkout>;&" hython tools/make_lighting_demo.py"""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import hou
from pxr import Usd

from portable_signals import write_public_demo

VERSION = "1.60"
root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]) if len(sys.argv) > 1 else root/"h22/Look_Publish/metropolaris_lighting_v002.hip"
if hou.isUIAvailable() or output.exists():
    raise RuntimeError("Use fresh hython and an unused HIP path.")
kind = hou.lopNodeTypeCategory().nodeTypes().get("metropolaris::city::" + VERSION)
if not kind or not Path(kind.definition().libraryFilePath()).samefile(root/f"otls/metropolaris_city_{VERSION}.hda"):
    raise RuntimeError("Launch hython with the project root on HOUDINI_PATH.")
hou.setFps(24)
net = hou.node("/stage")
n = net.createNode("metropolaris::city::" + VERSION, "Lighting")
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80, grid_blocky=80,
                look="night", traffic_mode="standard", traffic_start=1, traffic_end=360, traffic_phase=6., traffic_stride=2,
                lamp_draft=1, traffic_light_limit=36, lay_vehicles=1, dens_vehicles=1.2, lay_trees=0, lay_people=0, ia_mode="lookdev"))
n.setComment("Lookdev > Lighting: street lamps and traffic signals. Interactive Mode, Lookdev HUD (L in Edit Mode). "
             "Fast Preview is on. Turn it off before a final Karma render.")
n.setGenericFlag(hou.nodeFlag.DisplayComment, True)
n.setDisplayFlag(True)
n.setCurrent(True, clear_all_selected=True)
hou.playbar.setFrameRange(1, 360)
hou.playbar.setPlaybackRange(1, 360)
hou.setFrame(1)
s = n.stage()
for child in [*n.children(), n]:
    if child.errors() or child.warnings():
        print(child.path(), child.errors(), child.warnings())
    assert not child.errors()
lamps = s.GetPrimAtPath("/World/City/Lighting/ViewLamps")
spill = s.GetPrimAtPath("/World/City/Traffic/Spill")
assert lamps and len(lamps.GetChildren()) == 8
assert spill and len(spill.GetChildren()) == 4
print("Fast Preview on with 8 lamps and 4 signals")
with TemporaryDirectory() as tmp:
    source = Path(tmp)/"lighting.hip"
    hou.hipFile.save(source.as_posix())
    write_public_demo(source, output, VERSION, "Lighting")
print(output)
