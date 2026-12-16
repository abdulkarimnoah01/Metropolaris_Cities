"""Hython integration checks for Crowds."""
import os, tempfile, hou, json
from pathlib import Path
from pxr import Usd, UsdGeom
root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.57")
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
electra = tuple(map(int, version.split("."))) >= (1, 52)
shapes = base+"/Pedestrians/Shapes/"
if electra:
    assert n.parm("crowd_agent").evalAsString() == "electra" and not n.evalParm("crowd_library")
    source = n.node("crowd_agents/electra")
    assert source.type().name() == "testgeometry_electra::2.0"
    assert not n.hdaModule()._ELECTRA_CYCLES
    n.setParms(dict(crowd_mode="static", crowd_count=0))
    assert not inst().GetPositionsAttr().Get(1) and not n.hdaModule()._ELECTRA_CYCLES
    n.parm("crowd_count").set(250)
gen=n.node("generate").cookCount()
traffic=n.node("traffic").cookCount()
n.parm("crowd_mode").set("static")
assert inst().GetPositionsAttr().GetTimeSamples()==[1]
if electra:
    body = UsdGeom.Mesh.Get(stage(), shapes+"P0/Body")
    assert body and body.ComputePurpose()=="render" and not body.GetPointsAttr().GetTimeSamples()
    pts = body.GetPointsAttr().Get()
    assert len(pts)==len(source.geometry().points()) and 1.1 < max(p[1] for p in pts) < 2
    assert min(p[1] for p in pts)==0 and len(inst().GetPrototypesRel().GetTargets())==1
    assert UsdGeom.Imageable.Get(stage(), shapes+"P0/Guide").ComputePurpose()=="proxy"
n.setParms(dict(crowd_mode="intelligent",crowd_graph=1))
pi=inst()
pos=pi.GetPositionsAttr()
p1,p2=pos.Get(1),pos.Get(145)
assert len(p1)==250 and p1!=p2
st=pi.GetPrim().GetAttribute("metropolaris:activity")
counts=[sum(list(st.Get(f)).count(i) for f in st.GetTimeSamples()) for i in range(4)]
print("Activity counts", counts)
assert counts[1] and counts[2] and counts[3]
if electra:
    def check_cycles(s):
        def pose(i, f):
            mesh = UsdGeom.Mesh.Get(s, shapes+"P%d/Body"%i)
            assert mesh and mesh.ComputePurpose()=="render"
            return mesh.GetPointsAttr().Get(f)
        assert pose(0,1)!=pose(0,7) and pose(1,1)!=pose(1,7)
        assert pose(1,1)==pose(1,1+hou.fps()) and pose(1,1+hou.fps()/4)==pose(2,1)
        assert all(pose(i,1)!=pose(i+1,1) for i in range(1,4))
    check_cycles(stage())
    assert len(pi.GetPrototypesRel().GetTargets())==5
    print("OK Electra static mesh, proxy purpose, idle, four shared walk phases")
    if tuple(map(int, version.split("."))) >= (1,54):
        current = n.node("crowds").cookCount()
        n.parm("crowd_lite").set(1)
        lite = UsdGeom.Mesh.Get(stage(), shapes+"P1/Lite0")
        assert lite and lite.ComputePurpose()=="proxy", n.node("crowd_preview").warnings()
        assert 0 < len(lite.GetFaceVertexCountsAttr().Get()) < len(body_counts := UsdGeom.Mesh.Get(stage(), shapes+"P1/Body").GetFaceVertexCountsAttr().Get())
        assert lite.GetPointsAttr().Get(1) != lite.GetPointsAttr().Get(7)
        n.parm("crowd_lite").set(0)
        assert not stage().GetPrimAtPath(shapes+"P1/Lite0")
        assert current == n.node("crowds").cookCount()
        print("OK lightweight Electra, original render mesh with",len(body_counts),"faces")
assert stage().GetPrimAtPath(base+"/Crossings").GetAttribute("points").Get()
with tempfile.TemporaryDirectory() as folder:
    n.parm("crowd_cache").set(folder)
    assert inst().GetPositionsAttr().Get(145)==p2
    assert len(list(Path(folder).glob("*.usdc")))==1
    if electra:
        saved = Usd.Stage.Open(str(next(Path(folder).glob("*.usdc"))))
        check_cycles(saved)
        del saved
        n.parm("crowd_agent").set("proxy")
        assert inst().GetPositionsAttr().Get(145)==p2
        assert not stage().GetPrimAtPath(shapes+"P0/Body")
        assert len(list(Path(folder).glob("*.usdc")))==2
        n.parm("crowd_agent").revertToDefaults()
        check_cycles(stage())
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

# 1.51 Whole City population: density per 100 m of sidewalk, weighted by district, no brushing
import random, time, math
n.setParms(dict(crowd_zones="[]",crowd_graph=0,crowd_mode="ambient",crowd_hour=12,crowd_fill="city",crowd_density=10))
gen=n.node("generate").cookCount()
city=stage().GetPrimAtPath("/World/City")
roads=json.loads(city.GetAttribute("metropolaris:walkRoads").Get())
edges,walks=m.crowd_network(roads,n.evalParm("sidewalk"))
want=m.crowd_city_count(walks,10,12)
got=len(inst().GetPositionsAttr().Get(1))
assert want>250 and got==want, (want,got)
assert gen==n.node("generate").cookCount()
assert dict(city.GetCustomDataByKey("metropolaris:crowds"))["fill"]=="city"
demand=json.loads(city.GetAttribute("metropolaris:walkDemand").Get())
assert demand["w"] and all(v>0 for _,_,v in demand["w"])
# raising the density keeps the people already there
first=list(inst().GetPositionsAttr().Get(1))
n.parm("crowd_density").set(14)
more=list(inst().GetPositionsAttr().Get(1))
assert len(more)>len(first) and more[:len(first)]==first
# an excluded zone still empties its circle, a brush is never required
n.parm("crowd_zones").set("[[150,-150,65,0]]")
assert all((x-150)**2+(z+150)**2>64**2 for x,_,z in inst().GetPositionsAttr().Get(1))
n.parm("crowd_zones").set("[]")
# the hour changes the crowd, the limit warns instead of failing
assert m.crowd_hour_factor(3)<m.crowd_hour_factor(12)<m.crowd_hour_factor(8.5)
n.parm("crowd_hour").set(3)
assert len(inst().GetPositionsAttr().Get(1))<got
n.parm("crowd_hour").set(12)
# demand weighting: busy cells attract more people than quiet ones
class Edge:
    def __init__(self,z): self.z=z
    def pose(self,d): return (d,0.,self.z),0.
slots=[(Edge(5.),d) for d in range(0,80)]+[(Edge(500.),d) for d in range(0,80)]
w=m.crowd_demand(dict(cell=40.,w=[[0,0,9.],[1,0,9.],[0,12,1.],[1,12,1.]]),slots)
assert sum(w[:80])>4*sum(w[80:]) and abs(sum(w)/len(w)-1)<.2
assert m.crowd_demand(None,slots)==[1.]*160
# the generator's field ranks districts
field=m.walk_demand([dict(c=(10,10),zone="skyscraper",h=150.),dict(c=(500,10),zone="industrial",h=12.),dict(c=(900,10),zone="park",h=0.)])
cells={(ix,iz):v for ix,iz,v in field["w"]}
assert cells[0,0]>5*cells[12,0] and cells[22,0]>0
# the batched poses equal TrafficLane.pose
table=m.crowd_pose_table(edges)
rng=random.Random(5)
every=[e for g in edges.values() for e in g]
agents=[dict(edge=e,s=rng.uniform(-1,e.length+1)) for e in rng.sample(every,min(len(every),300))]
xyz,yaw=m.crowd_poses(table,agents)
for a,p,y in zip(agents,xyz,yaw):
    (x,py,z),turn=a["edge"].pose(a["s"])
    assert max(abs(x-p[0]),abs(py-p[1]),abs(z-p[2]))<1e-6 and abs(turn-y)<1e-9
# a large city of pedestrians
n.setParms(dict(grid_sizex=1200,grid_sizey=1200,crowd_density=30,crowd_mode="ambient"))
t0=time.time()
big=len(inst().GetPositionsAttr().Get(1))
print("Whole City crowd of %d pedestrians cooked in %.1f s"%(big,time.time()-t0))
assert big>2000
print("OK Whole City population: density, district weights, stable growth, exclusion, hour, batched poses")
