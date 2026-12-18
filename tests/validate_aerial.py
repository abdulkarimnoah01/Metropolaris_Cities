"""H22 hython. Check Manhattan Aerial v012, or pass --full for the original full-light v008."""
from pathlib import Path
import json
import sys
import time

import hou
from pxr import Usd, UsdGeom, UsdLux, UsdRender

root = Path(__file__).resolve().parents[1]
preview = "--full" not in sys.argv
version = "012" if preview else "008"
scene = root / f"h22/Manhattan/Aerial/metropolaris_manhattan_live_v{version}.hip"
hou.hipFile.load(scene.as_posix(), suppress_save_prompt=True)
city = hou.node("/stage/Metropolaris")
assert city.type().name() == "metropolaris::city::1.60" and city.matchesCurrentDefinition()
assert Path(city.type().definition().libraryFilePath()).samefile(root / "otls/metropolaris_city_1.60.hda")
assert "Embedded" not in hou.hda.loadedFiles()
assert city.userData("midtown_public") == "v007" and not city.evalParm("manhattan_kits")
assert len(json.loads(city.evalParm("deploy_assets"))) == 46
assert len(json.loads(city.evalParm("authored"))["overrides"]) == 126
assert Path(city.evalParm("gis_file")).samefile(root / "fixtures/manhattan.geojson")
assert bool(city.evalParm("lamp_draft")) == preview and not city.evalParm("lamp_view")
assert city.parm("look").evalAsString() == ("day" if preview else "dusk")
if preview:
    for key in ("look_on", "lamp_master", "look_emission"):
        assert city.evalParm(key) and "Lookdev" in city.parm(key).containingFolders()
    assert "Render & Sample" in city.parm("kr_enable").containingFolders()
    assert hou.node("/stage/cam_Midtown_Aerial").evalParm("focalLength") == 27.
    assert city.parm("view_proxy").evalAsString() == "boxes"
out = hou.node("/stage/Aerial_Layout")
assert out.isDisplayFlagSet()
assert hou.node("/stage/Render_Aerial").evalParm("rendersettings") == "/Render/Metropolaris"
print("OK portable 1.60 layout, 46 entries and 126 overrides", flush=True)
start = time.monotonic()
s = out.stage()
for node in (*city.children(), city, out):
    if node.errors() or node.warnings():
        print(node.name(), node.errors(), node.warnings(), flush=True)
    assert not node.errors()
assert s
print("cook", time.monotonic() - start, flush=True)
base = "/World/City"
stats = s.GetPrimAtPath(base)
print("City", {k: stats.GetCustomDataByKey("metropolaris:" + k) for k in ("buildings", "traffic", "crowds")}, flush=True)
assert s.GetPrimAtPath("/World/Lights/Sun") and not s.GetPrimAtPath("/World/Lights/MidtownFill")
assert s.GetPrimAtPath("/World/Harbor/Water")
for shot in ("Midtown_Aerial", "Fifth_34th", "Crosswalk"):
    assert UsdGeom.Camera.Get(s, "/World/Cameras/" + shot)
assert not s.GetPrimAtPath("/World/Render/Settings")
settings = UsdRender.Settings.Get(s, "/Render/Metropolaris")
assert settings.GetCameraRel().GetTargets() == ["/World/Cameras/Midtown_Aerial"]
product = UsdRender.Product.Get(s, settings.GetProductsRel().GetTargets()[0])
names = {p.name for p in product.GetOrderedVarsRel().GetTargets()}
assert {"building", "crypto_building", "light_street", "light_signals", "light_sky", "light_sun"} <= names
protos = city.hdaModule().lamp_prototypes(s, base)
lamps = [p.GetChild("mp_Lamp") for p in protos if p.GetChild("mp_Lamp")]
signals = s.GetPrimAtPath(base + "/Traffic/Spill")
print("Street lamp prototypes", len(lamps), "signal lights", len(signals.GetChildren()) if signals else 0, flush=True)
fixtures = UsdGeom.PointInstancer.Get(s, base + "/Merged/StreetLights")
mask = fixtures.ComputeMaskAtTime(1)
count = sum(mask) if mask else len(fixtures.GetProtoIndicesAttr().Get(1))
print("Visible street fixtures", count, flush=True)
assert count > 8
if preview:
    assert protos and not lamps
    local = s.GetPrimAtPath(base + "/Lighting/ViewLamps")
    assert local and len(local.GetChildren()) == 8
    assert all(light.IsA(UsdLux.SphereLight) for light in local.GetChildren())
    assert signals and len(signals.GetChildren()) == 4
    assert s.GetAttributeAtPath(base + "/Looks/lamp_bulb/surface.inputs:emission").Get() > 0
    assert stats.GetCustomDataByKey("metropolaris:crowds")["count"] == 920
    assert not city.evalParm("crowd_lite")
    assert stats.GetCustomDataByKey("metropolaris:buildings") == 23143
    assert stats.GetCustomDataByKey("metropolaris:traffic")["drivers"] == 718
    print("OK 8 street lights and 4 signal lights, bulb emission, no instanced lights", flush=True)
else:
    assert lamps and all(p.IsActive() and p.IsA(UsdLux.SphereLight) for p in lamps)
    assert signals and 0 < len(signals.GetChildren()) <= 36
mass = UsdGeom.PointInstancer.Get(s, base + "/Merged/Massing")
assert mass and mass.ComputePurpose() == "proxy"
assert len(mass.GetPositionsAttr().Get()) > 20000
assert mass.GetPrim().GetAttribute("primvars:mp_building").Get()
before = [city.node(k).cookCount() for k in ("generate", "sidewalks")]
if preview:
    for enabled in (0, 1):
        city.parm("lamp_master").set(enabled)
        s = out.stage()
        assert s.GetPrimAtPath("/World/Lights/Sun") and s.GetPrimAtPath("/World/Lights/Sky")
        for suffix, limit in (("/Lighting/ViewLamps", 8), ("/Traffic/Spill", 4)):
            group = s.GetPrimAtPath(base + suffix)
            assert (len(group.GetChildren()) if group and group.IsActive() else 0) == limit * enabled
for frame in (1, 97, 240):
    hou.setFrame(frame)
    s = out.stage()
    assert s.GetPrimAtPath(base + "/Crowds/Pedestrians").GetAttribute("positions").Get(frame)
assert before == [city.node(k).cookCount() for k in ("generate", "sidewalks")]
print("OK Aerial", version, "with Karma controls, IDs and timeline")
