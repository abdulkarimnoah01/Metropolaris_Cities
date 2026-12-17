"""Build the portable crowds demo with H22 hython."""
from pathlib import Path
import hou

root = Path(__file__).resolve().parents[1]
scene = root / "h22" / "Traffic_Crowds" / "metropolaris_crowds_v003.hip"
if scene.exists():
    raise SystemExit("Scene already exists. Choose the next version.")
hou.hipFile.clear(suppress_save_prompt=True)
hou.hipFile.setName(str(scene))
if hou.nodeType(hou.lopNodeTypeCategory(), "metropolaris::city::1.46") is None:
    hou.hda.installFile("$HIP/../../otls/metropolaris_city_1.46.hda", change_oplibraries_file=False)
node = hou.node("/stage").createNode("metropolaris::city::1.46", "Metropolaris")
node.setParms({"plan_source":"grid", "street_pattern":"grid", "grid_sizex":300, "grid_sizey":300,
               "grid_blockx":75, "grid_blocky":75, "lay_vehicles":1, "lay_utilities":1,
               "dens_vehicles":1.2, "traffic_mode":"standard", "traffic_speed":32, "traffic_phase":12,
               "traffic_end":288, "s_crowds":1, "s_plan":0, "look":"day"})
node.setParms({'road_wet':.42, 'road_damage':.66, 'road_tracks':.7, 'road_wear':.48})
node.setParms(dict(ia_mode="crowds", crowd_mode="intelligent", crowd_count=320,
                   crowd_graph=1, crowd_zones="[[150,-150,50,4]]"))
node.setDisplayFlag(True)
hou.setFps(24)
hou.playbar.setFrameRange(1,288)
hou.playbar.setPlaybackRange(1,288)
hou.setFrame(1)
stage = node.stage()
assert stage and stage.GetPrimAtPath('/World/City/SidewalkKit/Stonework'), node.node('sidewalks').errors()
assert stage and not node.errors(), node.errors()
city = stage.GetPrimAtPath("/World/City")
info = city.GetCustomDataByKey("metropolaris:traffic")
assert info and info["drivers"] > 0 and stage.GetPrimAtPath("/World/City/Traffic/Lamps")
print("Traffic shot", info)
assert city.GetCustomDataByKey("metropolaris:crowds")["count"] == 320
assert not node.evalParm("crowd_library")
hou.hipFile.save(str(scene))
print("Saved", scene)
