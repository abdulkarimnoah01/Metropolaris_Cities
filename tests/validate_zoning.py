"""Exercise parcel edits and the real embedded Qt zoning workspace on an isolated City."""
import json
import os
import tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import hou
from pxr import Usd, UsdGeom

root=Path(__file__).resolve().parents[1]
version=os.getenv("METROPOLARIS_CITY_VERSION","1.57")
lib=Path(os.getenv("METROPOLARIS_OTLS_DIR",root/"otls"))/f"metropolaris_city_{version}.hda"
hou.hda.installFile(str(lib),change_oplibraries_file=False,force_use_assets=True)
n=hou.node("/stage").createNode(f"metropolaris::city::{version}")
m=n.hdaModule()
n.setParms(dict(plan_source="grid",grid_sizex=490,grid_sizey=490,grid_blockx=80,grid_blocky=80,zone_mode="auto",
                paving_mode="basic",tile_size=120,lot_method="parcels",parcel_fill=1))
g=n.node("generate")
def cook():
    s=g.stage()
    assert s and not g.errors(),g.errors()
    return m.lot_index()
ix=cook()
before=g.cookCount()
baseline=dict(ix["pick"])
tiles=len(ix["rebuilt_tiles"])
from types import SimpleNamespace
import time
ctx = {"__name__":"zoning_test","kwargs":{"type":n.type()}}
exec(n.type().definition().sections()["ViewerStateModule"].contents(),ctx)
ctx["STRICT"]=True
Qt=ctx["QtCore"].Qt
W=ctx["QtWidgets"]
app=W.QApplication.instance() or W.QApplication([])
parent=W.QWidget()
parent.setObjectName("RE_WindowDrawable")
parent.resize(1450,1010)
parent.show()
hud=ctx["HudOverlay"](parent)
hud.update(ctx["hud_model"]("zone",{},n.name(),n.type().nameComponents()[3]))
hud.show(False)
sh=ctx["SectionHud"](parent,lambda *_:None)
sh.update("plan",{})
sh.show(True)
writes=[]
noop=lambda *xs:None
state=SimpleNamespace(hud=hud,shud=sh,node=n,_m=lambda:m,_authored=lambda:m.authored_load(n.evalParm("authored")),
                      _switch=noop,_redraw=noop,ring=SimpleNamespace(show=noop),ghost=SimpleNamespace(show=noop))
def write(a,label):
    writes.append(label)
    n.parm("authored").set(m.authored_dump(a))
state._write=write
t=time.monotonic()
z=ctx["ZoningHud"](state,parent,ix)
app.processEvents()
print("HUD",round(time.monotonic()-t,3),flush=True)
assert z.index.valid
z.choose("mixed")
z.choose_tool("Freehand")
x,y,w,h=z.extent
ring=[(x+sx*w,y+sy*h) for sx,sy in ((-.17,-.15),(.03,-.17),(.2,-.09),(.15,.12),(-.04,.16),(-.17,.05))]
z.mouse("start",ring[0],Qt.NoModifier)
for pt in ring[1:]:
    z.mouse("drag",pt,Qt.NoModifier)
z.mouse("end",ring[0],Qt.NoModifier)
app.processEvents()
print("Selected",z.summary.text(),flush=True)
if os.getenv("ZONING_PREVIEW"):
    parent.grab().save(os.environ["ZONING_PREVIEW"])
assert z.selection and z.preview and not writes
assert z.geometry(list(z.preview),True).intrinsicValue("primitivecount")>0
z.history(False)
assert not z.selection
z.history(True)
assert z.selection
z.assign("Redistribute")
assert abs(sum(t=="commercial" for t in z.preview.values())-len(z.preview)*.4)<=.5
z.assign("Fill")
z.select(set())
z.choose_tool("Polygon")
for pt in ring:
    z.mouse("start",pt,Qt.NoModifier)
    z.mouse("end",pt,Qt.NoModifier)
z.mouse("start",ring[0],Qt.NoModifier)
z.mouse("end",(ring[0][0]+2,ring[0][1]),Qt.NoModifier)
assert len(z.path)==len(ring)
z.finish_polygon()
assert z.selection
key=next(k for k in sorted(z.index.valid) if ix["parcels"][k]["zone"]!="park" and z.index.rows[k])
pos=ix["parcels"][key]["c"]
for tool in ("Brush","Block","Connected","Parcel"):
    z.choose_tool(tool)
    z.mouse("start",pos,Qt.NoModifier)
    z.mouse("end",pos,Qt.NoModifier)
    assert key in z.selection,(key,tool)
    z.mouse("start",pos,Qt.ControlModifier)
    z.mouse("end",pos,Qt.ControlModifier)
    assert not z.selection
z.switch(0)
parent.resize(1140,770)
z.layout()
app.processEvents()
z.select({key})
z.assign("Replace")
z.source.setCurrentIndex(z.source.findData(ix["parcels"][key]["zone"]))
assert z.preview=={key:"mixed"}
z.choose("park")
z.assign("Fill")
assert not writes and g.cookCount()==before
z.commit()
assert len(writes)==1
z.close()
hud.close()
sh.close()
parent.close()
app.processEvents()
ix=cook()
rec=ix["parcels"][key]
assert rec["zone"]=="park" and not (set(rec["ids"]) & set(ix["pick"]))
assert ix["regenerated"]==len(rec["ids"]) and 0<len(ix["rebuilt_tiles"])<tiles
assert all(ix["pick"].get(k)==v for k,v in baseline.items() if k not in rec["ids"])
assert any(str(p.GetPath()).endswith("/Planning/park") for p in g.stage().Traverse())
a=m.authored_load(n.evalParm("authored"))
a["zone_types"]["custom_1"]=dict(name="Arts",base="commercial",density=1.,height=34.,coverage=.7,color="#5cceba")
a["parcel_zones"][key]="custom_1"
n.parm("authored").set(m.authored_dump(a))
ix=cook()
assert all(ix["h"][ix["row"][i]]==34 for i in rec["ids"])
assert ix["parcels"][key]["zone"]=="custom_1"
n.parm("authored").set("")
ix=cook()
assert ix["pick"]==baseline and not m.authored_dump(m.authored_load(""))
a=m.authored_load("")
i=rec["ids"][0]
a["locked"][i]={"h":29,"zone":"residential"}
n.parm("authored").set(m.authored_dump(a))
ix=cook()
assert key not in ctx["ParcelSelection"](m,ix).valid
assert n.stage() and not n.errors(),n.errors()

# A model palette on one tile must leave the road tagging helper callable on subsequent tiles.
with tempfile.TemporaryDirectory() as tmp:
    path=(Path(tmp)/"office.usda").as_posix()
    model=Usd.Stage.CreateNew(path)
    model.SetDefaultPrim(UsdGeom.Cube.Define(model,"/Office").GetPrim())
    model.GetRootLayer().Save()
    del model
    row=dict(name="office",file=path,district="commercial",type="office",
             w=2.,h=2.,d=2.,tris=12,lods=["","",""])
    a=m.authored_load("")
    a["zone_types"]["commercial"]=dict(base="commercial",models=["office"],density=1.)
    a["parcel_zones"]={pid:"commercial" for pid in ix["parcels"]}
    n.setParms(dict(authored=m.authored_dump(a),deploy="match",deploy_assets=json.dumps([row])))
    ix=cook()
    assert len(ix["rebuilt_tiles"])>1 and ix["pick"]
    assert all(pick[:2]==("office","palette") for pick in ix["pick"].values())
print("OK zoning selection, edit isolation, USD reuse, rules, reset and locking",hou.applicationVersionString())
