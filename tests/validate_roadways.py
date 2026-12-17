"""H22 roadway design, topology, live City outputs, interactive edits and cache isolation."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import hou
from pxr import Usd, UsdGeom

root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION","1.59")
otls = Path(os.getenv("METROPOLARIS_OTLS_DIR",root/"otls"))
hou.hda.installFile(str(otls/f"metropolaris_city_{version}.hda"),change_oplibraries_file=False,force_use_assets=True)
n = hou.node("/stage").createNode("metropolaris::city::"+version,"RoadLab")
m = n.hdaModule()


def resolve(a):
    lines = [dict(id=r["id"],pts=[(x,y,z) for (x,z),y in zip(r["pts"],r.get("ys",[0]*len(r["pts"])))],
                  width=r.get("w",12.),rw=r.get("rw")) for r in a["roads"]]
    m.rw_resolve(lines)
    data = []
    for f in lines:
        if f["rw"]:
            f["socket_xyz"] = [(p[0],min(next(g for g in lines if g["id"]==port[0])["pts"],
                                key=lambda q:m.math.dist(q[::2],p))[1],p[1]) if port else None
                                for p,port in zip(f["sockets"],f["ports"])]
        data.append((f["id"],f["width"],m.rw_traffic(f) if f["rw"] else (1,1,4.,0.,0.),f["pts"]))
    return lines,m.traffic_graph(data)


for preset,count in zip(m.RW_PRESETS,[6,10,10,6,10,10,10]):
    designs = m.rw_junction(0,0,dict(preset=preset))
    assert len(designs)==count
    a = m.authored_load("")
    ids = m.rw_apply(a,designs)
    a = m.authored_load(m.authored_dump(a))
    lines,graph = resolve(a)
    assert all(l.road not in ids[:2] or t.road not in ids[:2] or l.road==t.road
               for batch in graph.values() for l in batch for t in l.next)
    for ramp in ids[2:]:
        assert (ramp,-1,0) not in graph
        assert any(t.road==ramp for batch in graph.values() for l in batch for t in l.next),(preset,ramp,"entry")
        assert graph[ramp,1,0][-1].next,(preset,ramp,"exit")
    for f,d in zip(lines,designs):
        d["samples"] = [[x,z,y] for x,y,z in f["pts"]]
    diagnostics = m.rw_checks(designs)
    assert "Check crossing" not in diagnostics["warnings"],(preset,diagnostics)
    print(preset,count,round(diagnostics["clearance"],1),diagnostics["warnings"])

assert len(m.rw_junction(5,10,dict(preset="Custom",turns=3,yaw=35)))==4
assert m.rw_checks([m.rw_design([[-50,0,0],[50,0,0]]),m.rw_design([[0,-50,3],[0,50,3]])])["marks"]
a = m.authored_load("")
k = m.authored_add_road(a,[(-900.,0.),(900.,0.)],"primary")
j = m.authored_add_road(a,[(0.,-900.),(0.,900.)],"primary")
old = {k:[[-900.,0.,0.],[900.,0.,0.]],j:[[0.,-900.,0.],[0.,900.,0.]]}
ds = m.rw_on_hosts(old,{r["id"]:r for r in a["roads"]},[[k,.5,1],[j,.5,1]],dict(preset="Diamond"))
assert len(ds)==5 and ds[0]["update"]==k
m.rw_apply(a,ds)
lines,graph = resolve(a)
assert len(lines)==6 and max(p[1] for p in lines[0]["pts"])>8.
assert all(graph[f["id"],1,0][0].next for f in lines[2:])
print("Existing streets lifted, connected and routed")
n.setParms(dict(plan_source="none",paving_mode="basic",infill=0,ia_mode="road",ia_road_type="infrastructure",
                traffic_mode="standard",traffic_start=1,traffic_end=40,traffic_stride=4))
a = m.authored_load("")
m.rw_apply(a,m.rw_junction(0,0,dict(preset="Cloverleaf")))
for j,kind in enumerate(m.RW_BRIDGES):
    z = 930+j*82
    d = m.rw_design([[-410,z,0],[410,z,0]],dict(kind="Bridge",structure=kind,bank=2.),"Approaches")
    m.rw_apply(a,[d])
n.parm("authored").set(m.authored_dump(a))
g = n.node("generate")


def cook():
    assert g.stage() and not g.errors(),g.errors()
    return m.lot_index()


def paths():
    return {str(p.GetPath()) for p in g.stage().Traverse() if "/Transport/Roadways/" in str(p.GetPath())}


def read():
    return m.authored_load(n.evalParm("authored"))


def write(a,label):
    n.parm("authored").set(m.authored_dump(a))


ix = cook()
before = paths()
for member in ("Girders","Rib","Web","Backstay","Stays","Piers","Dashes","Guard","Gantry"):
    assert any(p.endswith("/"+member) for p in before),member
s = n.stage()
assert s and not n.errors(),n.errors()
assert any(p.GetName()=="Vehicles" and p.GetAttribute("positions").GetNumTimeSamples()>1 for p in s.Traverse())
data = json.loads(s.GetPrimAtPath("/World/City").GetAttribute("metropolaris:trafficRoads").Get())
graph = m.traffic_graph(data)
for i in range(3,11):
    assert graph["ar_%03d"%i,1,0][0].next
for p in s.Traverse():
    if "/Transport/Roadways/" in str(p.GetPath()) and p.GetName() in ("Preview","Deck"):
        assert UsdGeom.Imageable(p).ComputePurpose()==("proxy" if p.GetName()=="Preview" else "render")
ctx = {"__name__":"road_test","kwargs":{"type":n.type()}}
exec(n.type().definition().sections()["ViewerStateModule"].contents(),ctx)
W = ctx["QtWidgets"]
app = W.QApplication.instance() or W.QApplication([])
parent = W.QWidget()
parent.resize(1360,820)
parent.show()
hud = ctx["HudOverlay"](parent)
state = SimpleNamespace(node=n,hud=hud,shud=None,_m=lambda:m,_authored=read,_index=cook,_write=write,_redraw=lambda:None)
panel = ctx["RoadHud"](state)
panel.show(True)
panel.switch(1)
app.processEvents()
panel.tool("Edit")
panel.load("ar_003")
serial = ix["serial"]
panel.fields["lights"].setChecked(False)
app.processEvents()
assert m.lot_index()["serial"]==serial and read()["roads"][2]["rw"]["options"]["lights"]
panel.commit()
ix = cook()
after = paths()
assert ix["road_cache"]=={"built":1,"reused":14},ix["road_cache"]
assert not ix["rebuilt_tiles"],ix["rebuilt_tiles"]
assert before-after and all("/ar_003/" in p for p in before-after)
print("Lights edit",ix["road_cache"],"city tiles",ix["rebuilt_tiles"])
panel.tool("Draw")
panel.mouse("start",(10.,50.))
panel.mouse("end",(10.,50.))
panel.mouse("start",(200.,230.))
panel.mouse("end",(200.,230.))
assert len(panel.preview)==1
panel.insert()
panel.fields["y"].setValue(12.)
assert max(p[2] for p in panel.preview[0]["samples"])>=11.9
panel.tool("Connect")
panel.mouse("start",(-300.,0.))
panel.mouse("start",(0.,300.))
assert len(panel.preview)==1
panel.tool("Junction")
panel.fields["preset"].setCurrentText("Diamond")
panel.mouse("start",(0.,0.))
panel.mouse("end",(0.,0.))
assert len(panel.preview)==6
panel.close()
hud.close()
n.setParms(dict(plan_source="grid",grid_sizex=400,grid_sizey=400,grid_blockx=100,grid_blocky=100,
                terrain_relief=4.,traffic_mode="off",infill=1))
a = m.authored_load("")
m.rw_apply(a,[m.rw_design([[-20,-130,0],[205,-140,12],[410,-120,0]],dict(kind="Flyover",bank=3.))])
write(a,"Terrain")
assert cook()["road_profiles"]["ar_001"]
assert n.stage() and not n.errors(),n.errors()
print("OK roadway profiles, terrain, five bridge styles, cached USD, Qt controls and animated lanes")
