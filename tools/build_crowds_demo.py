"""Build the portable crowds demo with H22 hython and a Python executable with Shapely 2.1 as the first argument."""
from pathlib import Path
import base64
import json
import sys
import zlib
import hou

root = Path(__file__).resolve().parents[1]
scene = root / "demos" / "metropolaris_crowds.hip"
if scene.exists():
    raise SystemExit("Scene already exists. Choose the next version.")
hou.hipFile.clear(suppress_save_prompt=True)
hou.hipFile.setName(str(scene))
if hou.nodeType(hou.lopNodeTypeCategory(), "metropolaris::city::1.42") is None:
    hou.hda.installFile("$HIP/../otls/metropolaris_city_1.42.hda", change_oplibraries_file=False)
node = hou.node("/stage").createNode("metropolaris::city::1.42", "Metropolaris")
node.setParms({"plan_source":"grid", "street_pattern":"grid", "grid_sizex":300, "grid_sizey":300,
               "grid_blockx":75, "grid_blocky":75, "lay_vehicles":1, "lay_utilities":1,
               "dens_vehicles":1.2, "traffic_mode":"standard", "traffic_speed":32, "traffic_phase":12,
               "traffic_end":288, "s_crowds":1, "s_plan":0, "look":"day"})
node.setParms({'road_wet':.42, 'road_damage':.66, 'road_tracks':.7, 'road_wear':.48})
node.setParms(dict(ia_mode="crowds", crowd_mode="intelligent", crowd_count=320,
                   crowd_graph=1, crowd_zones="[[150,-150,50,4]]"))
walk = node.createOutputNode('pythonscript','Metropolaris_Sidewalks')
group = walk.parmTemplateGroup()
for key, label, default in [('planner','Sidewalk Planner','$HIP/../src/paving_plan.py'),
                            ('interpreter','Python with Shapely 2.1','')]:
    group.append(hou.StringParmTemplate(key,label,1,default_value=(default,),string_type=hou.stringParmType.FileReference))
walk.setParmTemplateGroup(group)
if len(sys.argv)>2:
    walk.parm('planner').set(sys.argv[2])
walk.parm('interpreter').set(sys.argv[1])
walk.parm('python').set((root/'src/sidewalk_lop.py').read_text(encoding='utf8'))
walk.moveToGoodPosition()
walk.setDisplayFlag(True)
hou.setFps(24)
hou.playbar.setFrameRange(1,288)
hou.playbar.setPlaybackRange(1,288)
hou.setFrame(1)
stage = walk.stage()
assert stage and not walk.errors(), walk.errors()
key, plan = walk.cachedUserData('sidewalk_plan')
walk.setUserData('layout_key',key)
walk.setUserData('layout_data',base64.b64encode(zlib.compress(json.dumps(plan).encode(),9)).decode())
walk.parm('planner').revertToDefaults()
walk.parm('interpreter').revertToDefaults()
walk.destroyCachedUserData('sidewalk_plan')
stage = walk.stage()
assert stage and stage.GetPrimAtPath('/World/City/SidewalkKit/Stonework'), walk.errors()
assert stage and not node.errors(), node.errors()
city = stage.GetPrimAtPath("/World/City")
info = city.GetCustomDataByKey("metropolaris:traffic")
assert info and info["drivers"] > 0 and stage.GetPrimAtPath("/World/City/Traffic/Lamps")
print("Traffic shot", info)
assert city.GetCustomDataByKey("metropolaris:crowds")["count"] == 320
assert not node.evalParm("crowd_library")
hou.hipFile.save(str(scene))
print("Saved", scene)
