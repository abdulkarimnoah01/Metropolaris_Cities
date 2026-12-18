"""Create a bounded viewport study from Manhattan Aerial v008 in fresh H22 hython."""
from pathlib import Path
from tempfile import TemporaryDirectory

import hou
from portable_signals import write_public_demo

root = Path(__file__).resolve().parents[1]
folder = root / "h22/Manhattan/Aerial"
source = folder / "metropolaris_manhattan_live_v008.hip"
target = folder / "metropolaris_manhattan_live_v012.hip"
if hou.isUIAvailable() or target.exists():
    raise RuntimeError("Use fresh hython and an unused scene version.")
hou.setUpdateMode(hou.updateMode.Manual)
hou.hipFile.load(source.as_posix(), suppress_save_prompt=True)
city = hou.node("/stage/Metropolaris")
assert city.type().name() == "metropolaris::city::1.60" and city.matchesCurrentDefinition()
assert not city.evalParm("manhattan_kits")
# The old KitBash Root spare parameter stored the entire 1.55 layout. Houdini
# otherwise appends new Lighting and Render controls at the bottom of the pane.
assert {p.name() for p in city.spareParms() if p.parmTemplate().type() != hou.parmTemplateType.FolderSet} == {"manhattan_kits"}
layout = city.type().definition().parmTemplateGroup()
layout.insertBefore((0,), city.parm("manhattan_kits").parmTemplate())
city.setParmTemplateGroup(layout)
assert "Lookdev" in city.parm("lamp_master").containingFolders()
assert "Render & Sample" in city.parm("kr_enable").containingFolders()
# Keep emission, layout and traffic. Fast Preview skips the light inside each instanced fixture.
city.setParms(dict(lamp_draft=1, lamp_view=0, lamp_view_limit=8, crowd_fill="target",
                   crowd_count=920, crowd_lite=0, lamp_master=1, look_on=1, look_emission=1,
                   look="day", view_proxy="boxes", kr_picture="$HIP/render/Midtown_Day.$F4.exr"))
hou.node("/stage/cam_Midtown_Aerial").parm("focalLength").set(27.)
for section in city.parmTemplateGroup().entries():
    if section.label() in ("Plan & Layout", "Lookdev & Atmosphere"):
        city.parm(section.name()).set(int(section.label() == "Lookdev & Atmosphere"))
city.setComment("Midtown Day  /  v012\nFast Preview  |  920 pedestrians")
city.setGenericFlag(hou.nodeFlag.DisplayComment, True)
for i, name in enumerate(("harbor_water", "Aerial_Layout", "Render_Aerial")):
    hou.node("/stage/" + name).setPosition(city.position() + hou.Vector2(0, -2.2 - i * 1.6))
hou.node("/stage/Aerial_Layout").setDisplayFlag(True)
city.setCurrent(True, clear_all_selected=True)
hou.setUpdateMode(hou.updateMode.AutoUpdate)
with TemporaryDirectory() as tmp:
    f = Path(tmp) / "preview.hip"
    hou.hipFile.save(f.as_posix())
    write_public_demo(f, target, "1.60", "Metropolaris")
print("Saved", target)
