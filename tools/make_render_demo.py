"""Build the H22 City Render & Sample study in a fresh hython session."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import hou

from portable_signals import write_public_demo

VERSION = "1.60"
root = Path(__file__).resolve().parents[1]
dest = Path(sys.argv[1]) if len(sys.argv) > 1 else root/"h22/Look_Publish/metropolaris_render_v001.hip"
if hou.isUIAvailable() or dest.exists():
    raise RuntimeError("Use fresh hython and an unused HIP path.")
hou.hda.installFile((root/"otls"/f"metropolaris_city_{VERSION}.hda").as_posix(),
                    change_oplibraries_file=False, force_use_assets=True)
hou.setFps(24)
hou.playbar.setFrameRange(1, 120)
hou.playbar.setPlaybackRange(1, 120)
hou.setFrame(1)
city = hou.node("/stage").createNode("metropolaris::city::" + VERSION, "City")
city.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80,
                   grid_blocky=80, max_height=60, look="night", traffic_mode="standard", traffic_phase=6.,
                   traffic_start=1, traffic_end=120, traffic_stride=2, traffic_light_limit=36, lay_vehicles=1,
                   dens_vehicles=1.2, lay_trees=0, lay_people=0, lamp_view=0, lamp_draft=0,
                   kr_resolutionx=1280, kr_resolutiony=720, kr_shot="Street", s_plan=0, s_render=1))
city.setComment("Render & Sample | Street at night\nChange the camera, sampling and AOVs here.")
city.setGenericFlag(hou.nodeFlag.DisplayComment, True)
rop = city.createOutputNode("usdrender_rop", "Render_City")
rop.parm("rendersettings").set("/Render/Metropolaris")
rop.moveToGoodPosition()
city.setDisplayFlag(True)
city.setCurrent(True, clear_all_selected=True)
s = city.stage()
assert s and s.GetPrimAtPath("/Render/Metropolaris") and not city.errors(), city.errors()
assert not any(c.errors() or c.warnings() for c in city.children())
with TemporaryDirectory() as tmp:
    source = Path(tmp)/"render.hip"
    hou.hipFile.save(source.as_posix())
    write_public_demo(source, dest, VERSION, "City")
print(dest)
