"""H22 hython. Verify Karma, edit isolation, bypass and publish on the City HDA."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import hou
from pxr import Usd, UsdRender

root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.60")
hou.hda.installFile(str(root/"otls"/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False, force_use_assets=True)
net = hou.node("/stage")
n = net.createNode(f"metropolaris::city::{version}")
path = "/Render/Metropolaris"
native = n.node("karma_settings")
assert n.matchesCurrentDefinition() and native.isEditableInsideLockedHDA()
assert n.parmTemplateGroup().find("s_render").label() == "Render & Sample"
n.setParms(dict(plan_source="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80, grid_blocky=80,
                lay_people=0, lay_trees=0, look="night", merge_on=1, kr_resolutionx=512, kr_resolutiony=288,
                kr_samplesperpixel=6, kr_picture="$HIP/render/test.$F4.exr", kr_enablemblur=0))


def stage():
    s = n.stage()
    assert s and not n.errors(), [(c.path(), c.errors()) for c in n.children() if c.errors()]
    assert not s.GetPrimAtPath("/World/Render/Settings")
    return s


def product(s):
    r = UsdRender.Settings.Get(s, path)
    p, = r.GetProductsRel().GetTargets()
    prod = UsdRender.Product.Get(s, p)
    planes = [s.GetPrimAtPath(x).GetAttribute("driver:parameters:aov:husk:name").Get()
              for x in prod.GetOrderedVarsRel().GetTargets()]
    assert len(set(planes)) == len(planes)
    return r, prod, set(planes)


def counts():
    return [n.node(k).cookCount() for k in ("generate", "optimize", "sidewalks", "traffic", "lighting")]


s = stage()
r, p, planes = product(s)
assert r.GetCameraRel().GetTargets() == ["/World/Cameras/Skyline"]
assert tuple(r.GetResolutionAttr().Get()) == (512, 288)
assert r.GetPrim().GetAttribute("karma:global:samplesperpixel").Get() == 6
assert r.GetPrim().GetAttribute("disableMotionBlur").Get()
assert p.GetProductNameAttr().Get(2).endswith("/test.0002.exr")
assert {"C", "mp_building", "mp_district", "mp_category", "mp_type", "crypto_building", "crypto_category",
        "light_street", "light_signals", "light_sun", "light_sky", "emission", "depth", "albedo", "N", "P"} <= planes
assert any(pr.GetAttribute("primvars:mp_building").Get() for pr in s.Traverse() if pr.GetTypeName() == "PointInstancer")
before = counts()
native.parm("imagemode").set("Bucket")
n.setParms(dict(kr_engine="xpu", kr_pathtracedsamples=48, kr_shot="Street", kr_resolutionx=960, kr_resolutiony=540,
                kr_oracle_variance=.005, kr_crypto=0, kr_data=0, kr_groups=0, aov_light=0))
r, p, planes = product(stage())
assert r.GetPrim().GetAttribute("husk:default_delegate").Get() == "BRAY_HdKarmaXPU"
assert r.GetPrim().GetAttribute("karma:global:pathtracedsamples").Get() == 48
assert json.loads(r.GetPrim().GetAttribute("karma:global:pixeloracle").Get())[1]["variance"] == .005
assert r.GetCameraRel().GetTargets() == ["/World/Cameras/Street"] and tuple(r.GetResolutionAttr().Get()) == (960, 540)
assert planes == {"C", "mp_building", "mp_district", "mp_category", "mp_type"}
n.setParms(dict(kr_shot="custom", kr_camera=""))
assert product(stage())[0].GetCameraRel().GetTargets() == ["/World/Cameras/Skyline"]
assert n.node("city_aovs").warnings()
n.parm("kr_camera").set("/World/Cameras/Plan")
assert product(stage())[0].GetCameraRel().GetTargets() == ["/World/Cameras/Plan"]
assert not n.node("city_aovs").warnings()
n.parm("kr_enable").set(0)
assert not stage().GetPrimAtPath("/Render")
assert before == counts()
n.setParms(dict(kr_enable=1, aov_ids=0))
assert product(stage())[2] == {"C"}
n.setParms(dict(aov_ids=1, kr_crypto=1, kr_groups=1, kr_engine="cpu"))
with TemporaryDirectory() as tmp:
    f = n.hdaModule().publish_stage(stage(), tmp)
    saved = Usd.Stage.Open(f)
    assert saved.GetMetadata("renderSettingsPrimPath") == path
    assert "crypto_building" in product(saved)[2]
    del saved
external = net.createNode("karmarendersettings", "external")
external.parm("primpath").set("/Render/Studio")
n.parm("kr_enable").set(0)
n.setInput(0, external)
s = stage()
assert not s.GetPrimAtPath(path) and s.GetPrimAtPath("/Render/Studio")
print("OK Render & Sample, AOVs, custom camera recovery, cook counts, bypass and USD publish")
