"""Upgrade the public Manhattan Aerial layout to City 1.60. Run with H22 hython."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

import hou
from portable_signals import write_public_demo

root = Path(__file__).resolve().parents[1]
folder = root / "h22/Manhattan/Aerial"
source = folder / "metropolaris_manhattan_live_v007.hip"
target = folder / "metropolaris_manhattan_live_v008.hip"
version = "1.60"
if hou.isUIAvailable() or target.exists():
    raise RuntimeError("Use fresh hython with an unused target.")
hou.setUpdateMode(hou.updateMode.Manual)
# The source carries an older embedded definition.
hou.hipFile.load(source.as_posix(), suppress_save_prompt=True, ignore_load_warnings=True)
hou.hda.installFile((root / "otls" / f"metropolaris_city_{version}.hda").as_posix(),
                    change_oplibraries_file=False, force_use_assets=True)
net = hou.node("/stage")
city = net.node("Metropolaris")
assert city.type().name() == "metropolaris::city::1.55"
saved = {k: city.parm(k).rawValue() for k in ("authored", "deploy_assets", "gis_file", "manhattan_kits",
                                              "crowd_zones", "cam_prim", "traffic_mode", "crowd_count")}
city = city.changeNodeType("metropolaris::city::" + version, keep_network_contents=False)
assert city.matchesCurrentDefinition() and all(city.parm(k).rawValue() == v for k, v in saved.items())
assert len(json.loads(city.evalParm("deploy_assets"))) == 46 and not city.evalParm("manhattan_kits")
# v007 identifies the portable snapshot format recognised by City.
city.setUserData("midtown_public", "v007")
city.setParms(dict(look_on=1, look="dusk", lamp_on=1, lamp_when="always", sig_on=1,
                   traffic_light_limit=36, lamp_view=0, lamp_draft=0, kr_enable=1, kr_shot="custom",
                   kr_camera="/World/Cameras/Midtown_Aerial", kr_resolutionx=1920, kr_resolutiony=1080,
                   aov_ids=1, aov_light=1, kr_groups=1, kr_crypto=1, s_plan=0, s_look=1,
                   traffic_cache="", crowd_cache=""))
# Keep the harbor and the public layout's proxy purpose. No downstream light or camera overrides.
net.node("karmarendersettings").destroy()
layout = net.node("Midtown_Daylight")
layout.setName("Aerial_Layout")
layout.parm("python").set("""import hou
from pxr import UsdGeom
if not hou.pwd().node('../Metropolaris').evalParm('manhattan_kits').strip():
    stage = hou.pwd().editableStage()
    mass = stage.GetPrimAtPath('/World/City/Merged/Massing')
    if mass:
        UsdGeom.Imageable(mass).CreatePurposeAttr('proxy')
""")
layout.setDisplayFlag(True)
rop = layout.createOutputNode("usdrender_rop", "Render_Aerial")
rop.parm("rendersettings").set("/Render/Metropolaris")
rop.moveToGoodPosition()
city.setCurrent(True, clear_all_selected=True)
for definition in hou.hda.definitionsInFile("Embedded"):
    assert definition.nodeTypeName() == "metropolaris::city::1.55"
    definition.destroy()
hou.setFrame(1)
hou.setUpdateMode(hou.updateMode.AutoUpdate)
with TemporaryDirectory() as tmp:
    f = Path(tmp) / "aerial.hip"
    hou.hipFile.save(f.as_posix())
    write_public_demo(f, target, version, "Metropolaris")
print("Saved", target)
