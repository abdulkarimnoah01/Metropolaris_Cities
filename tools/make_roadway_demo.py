"""Create a standalone H22 roadway study in a fresh hython process. No external model libraries."""
from pathlib import Path
import sys

import hou

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]) if len(sys.argv)>1 else root/"h22/Streets/metropolaris_roadways_v001.hip"
if hou.isUIAvailable() or output.exists():
    raise RuntimeError("Use a fresh hython process and an unused output HIP path.")
hou.hda.installFile((root/"otls/metropolaris_city_1.57.hda").as_posix(),
                    change_oplibraries_file=False,force_use_assets=True)
net = hou.node("/stage")
n = net.createNode("metropolaris::city::1.57","Roadways")
m = n.hdaModule()
a = m.authored_load("")
# The through roads share the existing arterial network. Leave a corridor for the river.
cid = m.rw_apply(a,m.rw_junction(0,0,dict(preset="Cloverleaf",reach=440.,radius=48.,lanes=3,
                                          elevation=10.,merge=67.,grade=7.)))
def street(pts,cls="secondary"):
    return m.authored_add_road(a,pts,cls)

west = street([(-780,0),(-440,0)],"primary")
north = street([(0,-720),(0,-440)],"primary")
south = street([(0,440),(0,720)],"primary")
east = street([(1050,0),(1400,0)],"primary")
for r in a["roads"]:
    if r["id"]==cid[0]:
        r["rw"]["links"][0] = [west,1.,1]
    elif r["id"]==cid[1]:
        r["rw"]["links"] = [[north,1.,1],[south,0.,1]]
span = m.rw_design([[440,0,0],[1050,0,0]],dict(kind="Bridge",structure="Cable-stayed",elevation=11.,
                   lane=3.6,lanes=3,shoulder=1.8,grade=7.,span=216.,support=52.,spacing=39.),
                   "Approaches",[[cid[0],1.,1],[east,0.,1]])
m.rw_apply(a,[span])
m.authored_river_add(a,[(743,-780),(755,-195),(735,190),(756,780)],156.,10.)
# Urban blocks on each bank, with frontage streets kept clear of the ramp envelopes.
for sign in (-1,1):
    for x in (-720,-610,-500,1120,1240,1360):
        street([(x,0),(x,sign*610)])
    for z in (112,222,332,442,552):
        street([(-720,sign*z),(-500,sign*z)])
        street([(1120,sign*z),(1360,sign*z)])
    for z in (495,590,680):
        street([(-500,sign*z),(500,sign*z)])
    for x in (-390,-260,-130,130,260,390,500):
        street([(x,sign*495),(x,sign*680)])
n.setParms(dict(plan_source="none",authored=m.authored_dump(a),ia_mode="road",ia_road_type="infrastructure",
                tile_size=250,zone_mode="auto",lot_method="parcels",parcel_fill=1,terrain_relief=0,
                paving_mode="full",lay_vehicles=1,dens_vehicles=.68,traffic_mode="standard",
                traffic_start=1,traffic_end=120,traffic_stride=3))
n.setComment("Enter on this City to edit roads. Select a deck in Infrastructure. Use Render purpose for street detail.")
n.setGenericFlag(hou.nodeFlag.DisplayComment,True)
out = net.createNode("pythonscript","Review_Cameras")
out.setInput(0,n)
out.parm("python").set("""node = hou.pwd()
m = node.inputs()[0].hdaModule()
stage = node.editableStage()
m._camera(stage, "/World/Cameras/Interchange", (365,485,450), (0,0,0))
m._camera(stage, "/World/Cameras/River", (515,97,246), (740,18,0))
m._camera(stage, "/World/Cameras/Merge", (208,38,81), (5,6,0))
m._camera(stage, "/World/Cameras/Overview", (650,1320,990), (245,0,0))
""")
out.setDisplayFlag(True)
net.layoutChildren()
n.setCurrent(True,clear_all_selected=True)
hou.playbar.setFrameRange(1,120)
hou.playbar.setPlaybackRange(1,120)
hou.setFrame(1)
stage = out.stage()
for node in (n.node("generate"),n.node("sidewalks"),n,out):
    print(node.path(),node.errors(),node.warnings())
    assert not node.errors()
assert stage and stage.GetPrimAtPath("/World/Cameras/River")
names = [p for p in stage.Traverse() if p.GetName()=="Deck" and "/Roadways/" in str(p.GetPath())]
assert len(names)==11,len(names)
assert any(p.GetName()=="Stays" for p in stage.Traverse())
print("Roadways",len(names),"buildings",len(m.lot_index()["ids"]))
hou.hipFile.save(output.as_posix())
print(output)
