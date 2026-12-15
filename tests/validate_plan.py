"""H22 interactive Plan tools, isolated generator and real Qt controls."""
import os
from pathlib import Path
from types import SimpleNamespace
import hou

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION","1.55")
otls = Path(os.getenv("METROPOLARIS_OTLS_DIR",root/"otls"))
hou.hda.installFile(str(otls/f"metropolaris_city_{version}.hda"),change_oplibraries_file=False,force_use_assets=True)
n = hou.node("/stage").createNode("metropolaris::city::"+version)
m = n.hdaModule()
n.setParms(dict(plan_source="grid",grid_sizex=490,grid_sizey=490,grid_blockx=80,grid_blocky=80,
                zone_mode="auto",lot_method="parcels",parcel_fill=1,tile_size=120,paving_mode="basic"))
ctx = {"__name__":"plan_test","kwargs":{"type":n.type()}}
exec(n.type().definition().sections()["ViewerStateModule"].contents(),ctx)
W = ctx["QtWidgets"]
app = W.QApplication.instance() or W.QApplication([])
parent = W.QWidget()
parent.resize(1280,800)
parent.show()
hud = ctx["HudOverlay"](parent)
g = n.node("generate")
def cook():
    assert g.stage() and not g.errors(),g.errors()
    return m.lot_index()
def read():
    return m.authored_load(n.evalParm("authored"))
def write(a,label):
    n.parm("authored").set(m.authored_dump(a))
def nothing(*_args,**_kw):
    pass
state = SimpleNamespace(node=n,hud=hud,shud=None,_m=lambda:m,_authored=read,_write=write,
    _switch=n.parm("ia_mode").set,_redraw=nothing,_index=cook,_hud=nothing,_overlays=nothing,
    _mode=lambda:"inspect",ring=SimpleNamespace(show=nothing),ghost=SimpleNamespace(show=nothing),
    scene_viewer=SimpleNamespace(setPromptMessage=nothing))
ix = cook()
before = ix["pick"].copy()
tiles = len(ix["rebuilt_tiles"])
key = next(k for k,v in ix["parcels"].items() if not v["locked"] and v["zone"]!="park"
           and len(v["ids"])==1 and v["ids"][0] in ix["row"] and v["frontages"][0][1]>14)
first = ix["parcels"][key]["ids"][0]
other = next(i for i in before if i!=first)
z = ctx["ZoningHud"](state,parent,ix)
z.select({key})
z.buildings()
assert state.plan_ids==[first]
z.show(False)
def accept(dialog, form, *args):
    dialog.show()
    app.processEvents()
    dialog.hide()
    return True
ctx["plan_accept"] = accept
assert ctx["development_dialog"](z,read()) is None
assert ctx["plan_properties"](state,ix,[first])=={}
assert not read()["development"]
dev = dict(occupancy=1.,coverage=.64,parts=3,floors=[4,4])
z.apply_development(read(),dev)
ix = cook()
ids = ix["parcels"][key]["ids"]
assert len(ids)==3 and ids[0]==first
assert all(ix["h"][ix["row"][i]]==4*n.evalParm("level_height") for i in ids)
assert 0<len(ix["rebuilt_tiles"])<tiles
assert all(ix["pick"].get(i)==v for i,v in before.items() if i!=first)
assert not read()["parcel_zones"]
z.sync(ix)
z.apply_development(read(),dict(occupancy=0.))
ix = cook()
assert not set(ids).intersection(ix["row"])
z.sync(ix)
z.apply_development(read(),{})
ix = cook()
assert ix["pick"]==before and not n.evalParm("authored")
z.close()
hud.show(True)
state.plan_ids=[first,other]
action = lambda key:ctx["plan_action"](state,key)
action("lock")
assert set(read()["locked"])==set(state.plan_ids)
action("delete")
assert not read()["demolished"]
action("lock")
assert not read()["locked"]
state.plan_ids=[first]
action("copy")
state.plan_ids=[other]
action("paste")
assert read()["overrides"][other]["h"]==round(state.plan_copy["h"],3)
action("reset")
assert not read()["overrides"]
state.plan_ids=[first,other]
action("delete")
assert set(read()["demolished"])==set(state.plan_ids)
action("reset")
assert not read()["demolished"]
action("random")
ix = cook()
assert set(read()["variations"])==set(state.plan_ids)
assert not n.errors()
a = read()
a["variations"][first] = m.plan_variation(first,["model","height","style","occupancy"],45)
write(a,"all variations")
ix=cook()
assert not g.errors()
action("reset")
assert cook()["pick"]==before and not n.evalParm("authored")
model = ctx["hud_model"]("edit",{"v_hover":"VeryLongBuildingName_12345678_123456789"},n.name(),version)
model.update(selection=2,copied=True)
hud.update(model)
for width in (740,1280):
    parent.resize(width,740)
    hud.layout()
    app.processEvents()
    assert hud.bar.isVisible() and parent.rect().contains(hud.bar.geometry()),hud.bar.geometry()
    assert hud.card.isVisible() and parent.rect().contains(hud.card.geometry()),hud.card.geometry()
    assert not hud.bar.geometry().intersects(hud.rail.geometry())
    if os.getenv("PLAN_PREVIEW"):
        parent.grab().save(os.getenv("PLAN_PREVIEW")+str(width)+".png")
hud.close()
parent.close()
print("OK",hou.applicationVersionString(),"Plan actions, multi-selection, dialogs, development, tile reuse and reset")
