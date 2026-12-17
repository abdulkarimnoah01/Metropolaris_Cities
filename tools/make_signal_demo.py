"""Build a small signal demo without replacing existing HIP files."""
from pathlib import Path
import sys

import hou

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]) if len(sys.argv)>1 else root/"h22/Traffic_Crowds/metropolaris_signals_v002.hip"
if hou.isUIAvailable() or output.exists():
    raise RuntimeError("Use fresh hython and an unused HIP path.")
# Start hython with the checkout in HOUDINI_PATH. A manual install records
# an absolute library path in the HIP that can override another workstation's copy.
kind = hou.lopNodeTypeCategory().nodeTypes().get("metropolaris::city::1.58")
if not kind or not Path(kind.definition().libraryFilePath()).samefile(root/"otls/metropolaris_city_1.58.hda"):
    raise RuntimeError("Launch hython with the project root on HOUDINI_PATH.")
hou.setFps(24)
net = hou.node("/stage")
n = net.createNode("metropolaris::city::1.58","Signals")
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240,
                grid_blockx=80, grid_blocky=80, traffic_mode="standard", traffic_start=1, traffic_end=360,
                traffic_phase=6., traffic_stride=2, traffic_light_limit=36, lay_vehicles=1, dens_vehicles=1.8,
                lay_trees=0, crowd_mode="intelligent", crowd_count=80))
n.setComment("Traffic > Signals & Street Names. See Sign or Head at frames 1, 73, 121 and 289.")
n.setGenericFlag(hou.nodeFlag.DisplayComment,True)
out = net.createNode("pythonscript","Review_Cameras")
out.setInput(0,n)
out.parm("python").set("""from pxr import UsdGeom
node = hou.pwd()
m = node.inputs()[0].hdaModule()
stage = node.editableStage()
for key,eye,at,focal in [
    ('Head',(67.8,6.,-77.8),(70.6,6.3,-78.375),66),
    ('Sign',(61.,4.1,-77.),(71.,6.3,-76.7),38),
    ('Queue',(44.,2.,-77.),(74.,3.7,-78.8),38),
    ('Overview',(61.,57.,-64.),(80.,1.,-80.),36)]:
    path = '/World/Cameras/'+key
    m._camera(stage,path,eye,at)
    UsdGeom.Camera.Get(stage,path).GetFocalLengthAttr().Set(focal)
""")
out.setDisplayFlag(True)
net.layoutChildren()
n.setCurrent(True,clear_all_selected=True)
hou.playbar.setFrameRange(1,360)
hou.playbar.setPlaybackRange(1,360)
hou.setFrame(1)
s = out.stage()
for child in [*n.children(),n,out]:
    if child.errors() or child.warnings():
        print(child.path(),child.errors(),child.warnings())
    assert not child.errors()
lamps = s.GetPrimAtPath("/World/City/Traffic/Lamps")
idx = list(lamps.GetAttribute("metropolaris:instanceIds").Get()).index("grid_ew_001_0_sig1")
print(lamps.GetAttribute("metropolaris:instanceStreetNames").Get()[idx])
assert [lamps.GetAttribute("protoIndices").Get(f)[idx] for f in (1,73,121,289)] == [2,1,0,2]
print(s.GetPrimAtPath("/World/City").GetCustomDataByKey("metropolaris:traffic"))
assert s.GetPrimAtPath("/World/City/Crowds/Pedestrians")
from tempfile import TemporaryDirectory
from portable_signals import write_public_demo

with TemporaryDirectory() as tmp:
    source = Path(tmp)/"signals.hip"
    hou.hipFile.save(source.as_posix())
    write_public_demo(source,output)
print(output)
