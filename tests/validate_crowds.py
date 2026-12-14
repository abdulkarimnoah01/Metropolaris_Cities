"""Hython integration checks for Crowds."""
import os, tempfile, hou, json
from pathlib import Path
from pxr import Usd, UsdGeom
root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.50")
hou.hda.installFile(str(Path(os.getenv("METROPOLARIS_OTLS_DIR", root / "otls")) / f"metropolaris_city_{version}.hda"))
n=hou.node("/stage").createNode(f"metropolaris::city::{version}")
n.setParms(dict(plan_source="grid",street_pattern="grid",grid_sizex=300,grid_sizey=300,
                grid_blockx=75,grid_blocky=75,traffic_end=145,traffic_mode="standard",crowd_count=250))
base="/World/City/Crowds"
def stage():
    s=n.stage()
    assert s and not n.errors(), (n.errors(),n.node("crowds").errors())
    return s
def inst():
    p=stage().GetPrimAtPath(base+"/Pedestrians")
    assert p
    return UsdGeom.PointInstancer(p)
assert not stage().GetPrimAtPath(base)
gen=n.node("generate").cookCount()
traffic=n.node("traffic").cookCount()
n.parm("crowd_mode").set("static")
assert inst().GetPositionsAttr().GetTimeSamples()==[1]
n.setParms(dict(crowd_mode="intelligent",crowd_graph=1))
pi=inst()
pos=pi.GetPositionsAttr()
p1,p2=pos.Get(1),pos.Get(145)
assert len(p1)==250 and p1!=p2
st=pi.GetPrim().GetAttribute("metropolaris:activity")
counts=[sum(list(st.Get(f)).count(i) for f in st.GetTimeSamples()) for i in range(4)]
print("Activity counts", counts)
assert counts[1] and counts[2] and counts[3]
assert stage().GetPrimAtPath(base+"/Crossings").GetAttribute("points").Get()
with tempfile.TemporaryDirectory() as folder:
    n.parm("crowd_cache").set(folder)
    assert inst().GetPositionsAttr().Get(145)==p2
    assert len(list(Path(folder).glob("*.usdc")))==1
    n.parm("crowd_mode").set("off")
    assert not stage().GetPrimAtPath(base)
    n.parm("crowd_mode").set("intelligent")
    assert inst().GetPositionsAttr().Get(145)==p2
    n.parm("crowd_cache").set("")
    n.parm("crowd_mode").set("ambient")
    assert inst().GetPositionsAttr().Get(1)==p1
assert gen==n.node("generate").cookCount() and traffic==n.node("traffic").cookCount()
n.setParms(dict(lay_vehicles=0,traffic_mode="off",crowd_mode="intelligent"))
assert inst().GetPositionsAttr().Get(145)!=p1
print("OK Crowds independent of generation and traffic, deterministic cached shot, vehicle-free sidewalks")
m=n.hdaModule()
roads=[["east",10,[[0,0,0],[40,0,0],[80,0,0]],""],["north",10,[[40,0,-40],[40,0,0],[40,0,40]],""]]
edges, walks=m.crowd_network(roads,3)
cross=[e for group in edges.values() for e in group if e.crossing]
assert len(cross)==8 and len(walks)==16
for e in cross:
    green=0 if e.signal==0 else 12
    red=12-green
    assert not m.crowd_can_enter(e,1.4,green,12,0,.1,{},True)
    assert m.crowd_can_enter(e,1.4,red,12,0,.1,{},True)
    x,y,z=e.points[0]
    import math
    cell=(math.floor(x),math.floor(z),math.floor(y))
    assert not m.crowd_can_enter(e,1.4,red,12,0,.1,{cell:-1},True)
    assert m.crowd_can_enter(e,1.4,red,12,0,.1,{(cell[0],cell[1],6):-1},True)
n.setParms(dict(crowd_graph=1,crowd_zones="[[150,-150,65,0]]"))
assert all((x-150)**2+(z+150)**2>64**2 for x,_,z in inst().GetPositionsAttr().Get(1))
assert stage().GetPrimAtPath(base+"/Demand")
n.parm("crowd_count").set(0)
assert len(inst().GetPositionsAttr().Get(1))==0
print("OK Crowd demand, zero target, red/green, blocked and grade separated crossings")
