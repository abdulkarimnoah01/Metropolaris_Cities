"""H22 hython. Shared signal clock, stop geometry, render lights and Plan compatibility."""
from pathlib import Path
import json
import os

import hou
from pxr import UsdGeom, UsdLux

root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.59")
hou.hda.installFile(str(root/"otls"/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
hou.setFps(25)
n = hou.node("/stage").createNode(f"metropolaris::city::{version}")
m = n.hdaModule()
profile = [1,1,3.25,0.,2.25]
roads = [("X",11.,profile,[(-80.,0.,0.),(0.,0.,0.),(80.,0.,0.)]),
         ("Z",11.,profile,[(0.,0.,80.),(0.,0.,0.),(0.,0.,-80.)])]
graph = m.traffic_graph(roads)
assert len(m.signal_approaches(graph)) == 4
assert len(m.signal_approaches(m.traffic_graph([roads[0], (*roads[1][:3],roads[1][3][:2])]))) == 3
assert not m.signal_approaches(m.traffic_graph([(k,w,p,pts[:2]) for k,w,p,pts in roads]))
bridge = [(x,8.,z) for x,y,z in roads[1][3]]
assert not m.signal_approaches(m.traffic_graph([roads[0],(*roads[1][:3],bridge)],3.,{"Z":["","",True]}))
lane, target = graph["X",1,0]
bar = lane.length-lane.stop_margin
assert abs(lane.pose(bar)[0][0]+12.7)<.01
def driver(dist):
    car = m.TrafficDriver(str(dist),lane,bar-dist,8.,1)
    car.target = target
    return car

queue = [driver(10),driver(20)]
turns = {}
for t in range(72):
    m.traffic_step(queue,1/12,6+t/12,True,6.,turns)
    assert queue[0].lane is lane and queue[0].s <= bar and queue[0].s-queue[1].s >= 6.499
print("Red",[(round(c.s-bar,3),round(c.speed,3)) for c in queue])
assert bar-queue[0].s < .09 and queue[0].speed == 0.
for t in range(36):
    m.traffic_step(queue,1/12,12+t/12,True,6.,turns)
assert queue[0].lane is not lane and queue[1].s>bar-6.6
for dist, commit in [(3,True),(29,False)]:
    c = driver(dist)
    m.traffic_step([c],1/12,3.,True,6.,{})
    assert c.committed == commit
assert m.signal_street_names(roads,{"X":["Market Street","",False]},9)["X"]=="Market Street"
assert len(set(m.signal_street_names(roads,{k:["","same",False] for k in "XZ"},9).values())) == 1
tabs = [t.label() for t in n.parmTemplateGroup().find("s_plan").parmTemplates() if not t.isHidden()]
print("Plan", tabs)
assert len(tabs)==9 and {"Blueprint","Terrain","Roads / Streets"}.isdisjoint(tabs)
assert all(n.parm(k) for k in ("terrain_relief","sidewalk","seed_terrain","lay_water"))
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240,
                grid_blockx=80, grid_blocky=80, traffic_mode="standard", traffic_start=1001, traffic_end=1310,
                traffic_phase=6., traffic_stride=7, traffic_light_limit=4, lay_people=0, lay_trees=0))
base = "/World/City/Traffic/"
def stage():
    s = n.stage()
    assert s and not n.errors(), (n.errors(),[(c.path(),c.errors()) for c in n.children() if c.errors()])
    return s
s = stage()
p = s.GetPrimAtPath(base+"Lamps")
a = p.GetAttribute("protoIndices")
events = [1001,1076,1126,1151,1226,1276,1301]
assert a.GetTimeSamples() == events, a.GetTimeSamples()
ids = list(p.GetAttribute("metropolaris:instanceIds").Get())
groups = list(p.GetAttribute("metropolaris:phaseGroups").Get())
assert len(ids)==36 and set(groups)=={0,1}
disks = s.GetPrimAtPath(base+"Spill").GetChildren()
assert len(disks)==4
for f in range(1001,1311):
    indices = list(a.Get(f))
    assert indices == [m.traffic_light(g,(f-1001)/25,6.) for g in groups]
    for d in disks:
        i = ids.index(d.GetName()) if d.GetName() in ids else [m._legal(k) for k in ids].index(d.GetName())
        color = UsdLux.DiskLight(d).GetColorAttr().Get(f)
        assert max(abs(x-y) for x,y in zip(color,m._SIGNAL_COLORS[indices[i]]))<1e-5
for state in ("Red","Amber","Green"):
    path = base+"Lamps/Prototypes/"+state
    assert UsdGeom.Imageable(s.GetPrimAtPath(path+"/Model/Head/"+state)).ComputePurpose()=="render"
    assert UsdGeom.Imageable(s.GetPrimAtPath(path+"/Guide/"+state)).ComputePurpose()=="proxy"
    assert s.GetAttributeAtPath(path+"/Model/_materials/"+state+"/Karma.inputs:emission").Get()==6.
def cooks():
    return [n.node(k).cookCount() for k in ("generate","traffic","crowds")]
def names(s):
    return json.loads(s.GetPrimAtPath("/World/City").GetAttribute("metropolaris:streetNames").Get())
old = names(s)
before = cooks()
n.setParms(dict(traffic_name_seed=33,traffic_spill=0.))
s = stage()
print("Upstream",before,cooks())
assert old != names(s) and before == cooks() and not s.GetPrimAtPath(base+"Spill")
n.setParms(dict(merge_on=0,lay_vehicles=0))
s = stage()
assert s.GetPrimAtPath(base+"Lamps").GetAttribute("protoIndices").GetTimeSamples()==events
for mode in ("lite","off"):
    n.parm("traffic_mode").set(mode)
    s = stage()
    assert not s.GetPrimAtPath(base+"Spill")
    assert s.GetPrimAtPath(base+"Lamps/Prototypes/Off/Model/Head/Red")
    assert not s.GetPrimAtPath(base+"Lamps").GetAttribute("protoIndices").GetTimeSamples()
print("OK 25 fps, frame 1001, stride 7, queue, amber, release, spill, street names, tabs, tiled, no drivers and Off/Lite")
