"""H22 hython. 1.59 street and traffic lighting: Lookdev > Lighting parameters, the lighting stage, the Lookdev HUD."""
from pathlib import Path
import os

import hou
from pxr import Usd, UsdGeom, UsdLux

root_dir = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.60")
hou.hda.installFile(str(root_dir/"otls"/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
n = hou.node("/stage").createNode(f"metropolaris::city::{version}")
m = n.hdaModule()
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80, grid_blocky=80,
                lay_people=0, lay_trees=0, look="night"))
root = "/World/City"


def stage():
    s = n.stage()
    assert s and not n.errors(), (n.errors(), [(c.path(), c.errors()) for c in n.children() if c.errors()])
    return s


# ----- Task 1: the parameters
def folder_of(name):
    ptg, out, t = n.parmTemplateGroup(), [], name
    while True:
        try:
            f = ptg.containingFolder(t)
        except hou.OperationFailed:
            return out
        out.append(f.label())
        t = f


for key, title in (("look_on", "Sun / Dome"), ("lamp_master", "Street Lights & Signals"), ("look_emission", "Windows & Signs")):
    assert n.evalParm(key) and n.parm(key).parmTemplate().label() == title and folder_of(key)[0] == "Lookdev"
NEW = ["lamp_on", "lamp_when", "lamp_intensity", "lamp_exposure", "lamp_color", "lamp_temp_on", "lamp_temp", "lamp_spread",
       "lamp_softness", "lamp_bulb", "lamp_view", "lamp_view_limit", "sig_on", "sig_exposure", "sig_red", "sig_amber", "sig_green",
       "sig_spread", "sig_softness"]
for k in NEW + ["traffic_glow", "traffic_spill", "traffic_light_limit"]:
    assert n.parm(k) or n.parmTuple(k), k
    assert "Lighting" in folder_of(k) and "Lookdev" in folder_of(k), (k, folder_of(k))
assert n.evalParm("traffic_glow") == 6 and n.evalParm("traffic_spill") == 1 and n.evalParm("traffic_light_limit") == 24
assert n.parm("lamp_when").evalAsString() == "always" and n.evalParm("lamp_temp") == 3200 and n.evalParm("lamp_spread") == 110
stage()
counts = lambda: [n.node(k).cookCount() for k in ("generate", "sidewalks", "optimize")]
before = counts()
for k, v in (("lamp_intensity", 2.), ("sig_red", 2.), ("traffic_glow", 3.)):
    n.parm(k).set(v)
    stage()
assert counts() == before, (counts(), before)
n.parm("sig_red").set(1.)
n.parm("traffic_glow").set(6.)
print("OK lighting parameters in Lookdev > Lighting, lighting edits never recook the city")


# ----- Task 2: the lighting stage and the lamp lights
for merge in (0, 1):
    n.parm("merge_on").set(merge)
    s = stage()
    protos = m.lamp_prototypes(s, root)
    assert protos and all(str(p.GetPath()).startswith(root + ("/Merged/" if merge else "/Tiles/")) for p in protos), merge
    lamps = [p.GetChild(m.LAMP_NAME) for p in protos]
    assert all(l and l.IsA(UsdLux.SphereLight) and l.IsActive() for l in lamps), merge
    assert len({str(p.GetPath()) for p in protos}) == len(protos)
lamp = UsdLux.SphereLight(lamps[0])
assert abs(lamp.GetIntensityAttr().Get() - m.LAMP_BASE * 2.) < 1e-3  # lamp_intensity 2 from Task 1
assert lamps[0].GetAttribute("mp:role").Get() == "street" and lamps[0].GetAttribute("mp:fixture").Get() == str(protos[0].GetPath())
assert not n.node("lighting").warnings(), n.node("lighting").warnings()
pt = m.bulb_point(s, protos[0])
assert abs(pt[0] - 1.625) < .01 and abs(pt[1] - 7.57) < .01 and abs(pt[2]) < .01, pt  # built-in head: x 1.3-1.95, y 7.62
n.setParms(dict(lamp_temp=2850, lamp_spread=80, lamp_softness=.35, lamp_exposure=1.5))
s = stage()
L = s.GetPrimAtPath(lamps[0].GetPath())
assert L.GetAttribute("inputs:colorTemperature").Get() == 2850 and L.GetAttribute("inputs:exposure").Get() == 1.5
assert abs(L.GetAttribute("inputs:shaping:cone:angle").Get() - 40) < 1e-4
assert abs(L.GetAttribute("inputs:shaping:cone:softness").Get() - .35) < 1e-4
glow = lambda: s.GetAttributeAtPath(root + "/Looks/lamp_bulb/surface.inputs:emission").Get()
assert glow() == m.LAMP_GLOW, glow()
for look, when, lit in (("day", "auto", False), ("dusk", "auto", True), ("clay", "auto", False), ("day", "always", True),
                        ("night", "never", False)):
    n.setParms(dict(look=look, lamp_when=when))
    s = stage()
    assert s.GetPrimAtPath(lamps[0].GetPath()).IsActive() == lit and (glow() > 0) == lit, (look, when)
n.setParms(dict(look="night", lamp_when="auto", look_on=0))
s = stage()
assert s.GetPrimAtPath(lamps[0].GetPath()).IsActive() and glow() > 0
assert not s.GetPrimAtPath("/World/Lights/Sun") and not s.GetPrimAtPath("/World/Lights/Sky")
n.parm("look_on").set(1)
k = Usd.Stage.CreateInMemory()  # a kit lamp: an instanceable referenced prototype still gets a rendered light
pi = UsdGeom.PointInstancer.Define(k, "/World/City/Tiles/T/Dressing/StreetLights")
proto = k.DefinePrim("/World/City/Tiles/T/Dressing/StreetLights/Prototypes/kit")
UsdGeom.Cube.Define(k, "/Src/pole").CreateSizeAttr(1.)
proto.GetReferences().AddInternalReference("/Src")
proto.SetInstanceable(True)
pi.CreatePrototypesRel().SetTargets([proto.GetPath()])
assert m.author_lamps(k, "/World/City", m.light_parms(n)) == 1
assert not proto.IsInstanceable() and proto.GetChild(m.LAMP_NAME).IsA(UsdLux.SphereLight)
print("OK lamp lights in every StreetLights prototype, Lit follows the Light menu, kit prototypes lit")


# ----- Task 3: the signal look on top of cook_signals
n.setParms(dict(traffic_mode="standard", traffic_start=1001, traffic_end=1310, traffic_phase=6., traffic_light_limit=4, sig_red=2., traffic_glow=6.))
s = stage()
T = root + "/Traffic"
red = s.GetAttributeAtPath(T + "/Lamps/Prototypes/Red/Model/_materials/Red/Karma.inputs:emission")
assert red and abs(red.Get() - 12.) < 1e-4, red.Get() if red else None
guide = s.GetAttributeAtPath(T + "/Lamps/Prototypes/Red/Guide/Looks/Red/mtlx.inputs:emission")
assert abs(guide.Get() - 12.) < 1e-4, guide.Get()
spill = [p for p in s.GetPrimAtPath(T + "/Spill").GetChildren() if p.IsA(UsdLux.DiskLight)]
assert spill and all(p.GetAttribute("mp:role").Get() == "signal" and p.GetAttribute("mp:fixture").Get() == p.GetName() for p in spill)
n.setParms(dict(sig_exposure=2., sig_spread=90., sig_softness=.2))
s = stage()
d = s.GetPrimAtPath(spill[0].GetPath())
assert d.GetAttribute("inputs:exposure").Get() == 2. and abs(d.GetAttribute("inputs:shaping:cone:angle").Get() - 45.) < 1e-4
assert abs(d.GetAttribute("inputs:shaping:cone:softness").Get() - .2) < 1e-4
cs = [s.GetPrimAtPath(p.GetPath()).GetAttribute("inputs:color") for p in spill]
reds = [c.Get(f) for c in cs for f in c.GetTimeSamples() if c.Get(f)[1] < .1 and c.Get(f)[0] > .5]
assert reds and all(abs(v[0] - 2.) < 1e-3 for v in reds), reds
# All three switches must work independently, including with a studio lighting rig.
lamp_path, spill_path = lamps[0].GetPath(), spill[0].GetPath()
for city_on in (0, 1):
    for lamp in (0, 1):
        for signal in (0, 1):
            n.setParms(dict(look_on=city_on, lamp_on=lamp, lamp_when="always", sig_on=signal, look="day"))
            s = stage()
            assert bool(s.GetPrimAtPath("/World/Lights/Sun")) == bool(city_on)
            assert s.GetPrimAtPath(lamp_path).IsActive() == bool(lamp)
            assert (glow() > 0) == bool(lamp)
            assert bool(s.GetPrimAtPath(spill_path)) == bool(signal)
            assert (s.GetAttributeAtPath(red.GetPath()).Get() > 0) == bool(signal)
n.setParms(dict(look="night", lamp_when="auto"))
for sun in (0, 1):
    n.parm("look_on").set(sun)
    for master in (0, 1):
        n.parm("lamp_master").set(master)
        s = stage()
        for name in ("Sun", "Sky"):
            assert bool(s.GetPrimAtPath("/World/Lights/" + name)) == bool(sun)
        assert s.GetPrimAtPath(lamp_path).IsActive() == bool(master)
        assert (glow() > 0) == bool(master)
        assert bool(s.GetPrimAtPath(spill_path)) == bool(master)
        assert (s.GetAttributeAtPath(red.GetPath()).Get() > 0) == bool(master)
        assert n.evalParm("lamp_on") and n.evalParm("sig_on")
        for mat in ("glass", "sign_a"):
            assert s.GetAttributeAtPath(root + "/Looks/" + mat + "/surface.inputs:emission").Get() > 0
n.parm("look_emission").set(0)
s = stage()
assert s.GetPrimAtPath("/World/Lights/Sky") and glow() > 0 and s.GetAttributeAtPath(red.GetPath()).Get() > 0
for mat in ("glass", "sign_a"):
    assert s.GetAttributeAtPath(root + "/Looks/" + mat + "/surface.inputs:emission").Get() == 0
n.parm("look_emission").set(1)
print("OK independent masters, architectural emission and individual lamp and signal switches")
n.parm("sig_on").set(0)
s = stage()
assert not s.GetPrimAtPath(T + "/Spill").IsActive() and s.GetAttributeAtPath(red.GetPath()).Get() == 0
for mode in ("off", "lite"):
    n.setParms(dict(traffic_mode=mode, sig_on=1))
    s = stage()
    assert not n.node("lighting").errors(), mode
print("OK signal gains, exposure, cone and Enabled over the 1.58 signal look; Off and Lite cook")


# ----- Task 4: viewport preview lamps
n.setParms(dict(traffic_mode="off", lamp_view=1, lamp_view_limit=5))
s = stage()
v = s.GetPrimAtPath(root + "/Lighting/ViewLamps")
assert v and len(v.GetChildren()) == 5, v and len(v.GetChildren())
assert all(p.IsA(UsdLux.SphereLight) and UsdGeom.Imageable(p).GetPurposeAttr().Get() == "proxy" for p in v.GetChildren())
w = UsdGeom.Xformable(v.GetChildren()[0]).ComputeLocalToWorldTransform(0).ExtractTranslation()
assert 7. < w[1] < 8., w  # at a bulb, not at the instancer origin
n.parm("lamp_view").set(0)
s = stage()
assert not s.GetPrimAtPath(root + "/Lighting/ViewLamps")
print("OK viewport preview lamps: nearest N, proxy purpose")


# ----- Task 5: the Lookdev Section HUD (model, actions and real Qt widgets offscreen)
definition = n.type().definition()
mod = {"__name__": "metropolaris_lighting_test", "kwargs": {"type": n.type()}}
exec(definition.sections()["ViewerStateModule"].contents(), mod)
mod["STRICT"] = True
state = mod["CityState"].__new__(mod["CityState"])
state.node, state.picker, state.stroke, state.shud_msg = n, None, None, ""
state._switch = n.parm("ia_mode").set
state._hud = lambda: None
assert mod["KEYS"]["lookdev"] == "L" and mod["section_of"]("lookdev") == "lookdev"
n.parm("ia_mode").set("lookdev")
model = state._shud_model("lookdev")
assert [t["tool"] for t in model["bar"]][:3] == ["day", "dusk", "night"]
assert model["lookdev"]["lamps"][0][0] == "lamp_intensity" and len(model["lookdev"]["lamps"]) == 6
assert [r[0] for r in model["lookdev"]["signals"]][:2] == ["traffic_glow", "traffic_spill"] and len(model["lookdev"]["signals"]) == 8
state._section_do("set", key="lamp_intensity", value=3.)
assert n.evalParm("lamp_intensity") == 3.
state._section_do("tool", tool="dusk")
assert n.parm("look").evalAsString() == "dusk"
state._section_do("when", value="always")
assert n.parm("lamp_when").evalAsString() == "always"
state._section_do("toggle", key="sig_on")
assert n.evalParm("sig_on") == 0
state._section_do("color", value=(1., .8, .6))
assert tuple(round(v, 3) for v in n.parmTuple("lamp_color").eval()) == (1., .8, .6)
try:
    state._section_do("set", key="seed", value=1)
    raise SystemExit("seed accepted")
except ValueError:
    pass
if mod["QtCore"] is not None:
    widgets = mod["QtWidgets"]
    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = widgets.QWidget()
    view = widgets.QWidget(window)
    view.setObjectName("RE_WindowDrawable")
    view.resize(1280, 720)
    hud = mod["SectionHud"](view, state._section_action)
    hud.update("lookdev", state._shud_model("lookdev"))
    assert hud.inspector.isVisibleTo(window) or not window.isVisible()
    boxes = hud.inspector.findChildren(widgets.QDoubleSpinBox)
    assert len(boxes) == 14, len(boxes)
    assert not hud.switch_buttons["lookdev"].icon().isNull()
    n.parm("lamp_intensity").set(20.)  # beyond the soft range: the HUD must not clamp it
    hud.update("lookdev", state._shud_model("lookdev"))
    assert 20. in [x.value() for x in hud.inspector.findChildren(widgets.QDoubleSpinBox)]
    n.parm("lamp_intensity").set(2.003)
    state.shud, state.shud_on, state.hud_hidden = hud, True, False
    hud.update("lookdev", state._shud_model("lookdev"))
    assert state._shud_model("lookdev")["lookdev"]["look_on"]
    previous = (n.evalParm("lamp_on"), n.evalParm("sig_on"))
    def click_master(title):
        next(b for b in hud.inspector.findChildren(widgets.QPushButton) if b.accessibleName() == title).click()
    click_master("Sun / Dome")
    assert n.evalParm("lamp_master")
    click_master("Street Lights & Signals")
    assert not n.evalParm("lamp_master") and not hud.inspector.findChildren(widgets.QDoubleSpinBox)
    click_master("Street Lights & Signals")
    assert n.evalParm("lamp_master") and len(hud.inspector.findChildren(widgets.QDoubleSpinBox)) == 14
    assert not n.evalParm("look_on") and previous == (n.evalParm("lamp_on"), n.evalParm("sig_on"))
    state._section_do("toggle", key="look_on")
    def fast_button():
        return next(b for b in hud.inspector.findChildren(widgets.QPushButton) if b.text() == "Fast Preview")
    assert not n.evalParm("lamp_draft")
    box = hud.inspector.findChildren(widgets.QDoubleSpinBox)[0]
    box.editingFinished.emit()
    assert abs(n.evalParm("lamp_intensity") - 2.003) < 1.e-5
    fast_button().click()
    assert n.evalParm("lamp_draft") and "FAST PREVIEW" in hud.status_label.text()
    fast_button().click()
    assert not n.evalParm("lamp_draft")
    n.parm("lamp_intensity").set(2.)
print("OK Lookdev HUD: model, actions, widgets")


# ----- Final review fixes
def box_mesh(stage, path, lo, hi):
    mesh = UsdGeom.Mesh.Define(stage, path)
    mesh.CreatePointsAttr([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    mesh.CreateFaceVertexCountsAttr([4] * 6)
    mesh.CreateFaceVertexIndicesAttr([0, 1, 3, 2, 4, 6, 7, 5, 0, 4, 5, 1, 2, 3, 7, 6, 0, 2, 6, 4, 1, 5, 7, 3])
    mesh.CreateExtentAttr([lo, hi])
    return mesh


def kit(*meshes):
    k = Usd.Stage.CreateInMemory()
    UsdGeom.Xform.Define(k, "/World/City")
    pi = UsdGeom.PointInstancer.Define(k, "/World/City/Tiles/T/Dressing/StreetLights")
    proto = UsdGeom.Xform.Define(k, "/World/City/Tiles/T/Dressing/StreetLights/Prototypes/kit").GetPrim()
    for name, lo, hi in meshes:
        box_mesh(k, str(proto.GetPath()) + "/" + name, lo, hi)
    pi.CreatePrototypesRel().SetTargets([proto.GetPath()])
    return k, pi, proto


P = m.light_parms(n)
P.update(lamp_on=1, lamp_when="always", lamp_view=1, lamp_view_limit=8)
k, pi, proto = kit(("head", (1.3, 7.62, -.18), (1.95, 7.8, .18)))  # a hidden lamp must not shift the preview lights
pi.CreatePositionsAttr([(0, 0, 0), (100, 0, 0), (200, 0, 0)])
pi.CreateProtoIndicesAttr([0, 0, 0])
pi.CreateInvisibleIdsAttr([0])
m.author_lamps(k, "/World/City", P)
assert m.author_lamp_preview(k, "/World/City", P, n) == 2
xs = sorted(round(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0).ExtractTranslation()[0])
            for p in k.GetPrimAtPath("/World/City/Lighting/ViewLamps").GetChildren())
assert xs == [102, 202], xs
k, pi, proto = kit(("LampPost_geo", (-.1, 0, -.1), (1.9, 8, .1)))  # a whole-pole "lamp" mesh is not the bulb
pt = m.bulb_point(k, proto)
assert abs(pt[1] - 7.65) < .01 and abs(pt[0] - 1.6) < .01, pt
k, pi, proto = kit(("Lamp", (1.3, 7.6, -.2), (1.9, 7.8, .2)), ("pole", (-.1, 0, -.1), (.1, 8, .1)))  # a kit child named Lamp
m.author_lamps(k, "/World/City", P)
assert proto.GetChild("Lamp").IsA(UsdGeom.Mesh) and proto.GetChild(m.LAMP_NAME).IsA(UsdLux.SphereLight)
n.setParms(dict(look="night", lamp_when="never", lamp_view=0, traffic_mode="off"))  # car lights keep the shared lamp material
s = stage()
assert s.GetAttributeAtPath(root + "/Looks/lamp/surface.inputs:emission").Get() == 5.0
n.parm("lamp_when").set("always")
s = stage()
assert s.GetAttributeAtPath(root + "/Looks/lamp/surface.inputs:emission").Get() == 5.0
heads = [q for pr in m.lamp_prototypes(s, root) for q in Usd.PrimRange(pr) if q.IsA(UsdGeom.Mesh)
         and [str(t) for t in q.GetRelationship("material:binding").GetTargets()] == [root + "/Looks/lamp_bulb"]]
assert heads and s.GetAttributeAtPath(root + "/Looks/lamp_bulb/surface.inputs:emission").Get() == m.LAMP_GLOW * n.evalParm("lamp_bulb")
n.parm("view_proxy").set(1)  # render / proxy children: the head is still found, one light per prototype
s = stage()
for pr in m.lamp_prototypes(s, root):
    assert pr.GetChild(m.LAMP_NAME), pr.GetPath()
    q = m.bulb_point(s, pr)
    assert abs(q[0] - 1.625) < .01 and abs(q[1] - 7.57) < .01, (pr.GetPath(), q)
print("OK review fixes: hidden lamps, pole meshes, kit Lamp children, car lights, view proxies, HUD range")

# Lookdev once sent mouse clicks through Density Paint, including the viewport
# click that commits a focused HUD field. No pick or ray is needed in this mode.
import json
from types import SimpleNamespace

old = n.evalParm("authored")
for reason in ("Located", "Start", "Active", "Changed", "Picked"):
    event = SimpleNamespace(reason=lambda: getattr(hou.uiEventReason, reason))
    assert state.onMouseEvent({"ui_event": event}) is False
assert n.evalParm("authored") == old and state.stroke is None
damaged = dict(lookdev={"32,-16": 1.25, "-20,15": .8, "lot:keep": {"occupancy": .3},
                        "zone:residential": {"wear": 1.3}}, density={"32,-16": .75})
clean = m.authored_load(json.dumps(damaged))
assert clean["lookdev"] == {k:v for k,v in damaged["lookdev"].items() if ":" in k}
assert clean["density"] == damaged["density"]
for malformed in ({"lot:keep": 1.25}, {"zone:residential": {"typo": 1.}},
                  {"32,-16": True}, {"32,-16": {"wear": 1.}}):
    try:
        m.authored_load(json.dumps({"lookdev": malformed}))
    except ValueError:
        continue
    raise AssertionError(malformed)
try:
    m.authored_paint_height(clean, 0, 0, 1, 1.25, set(), "lookdev")
except ValueError:
    pass
else:
    raise AssertionError("Invalid brush accepted")
n.setParms(dict(authored=json.dumps(damaged), traffic_mode="standard", look="night",
                lamp_on=1, lamp_when="always", sig_on=1, traffic_light_limit=36, lamp_view_limit=32,
                lamp_draft=0, lamp_view=0, traffic_glow=6., traffic_spill=1., sig_red=1.))
s = stage()
assert state._authored()["lookdev"] == clean["lookdev"]
def upstream():
    return [n.node(k).cookCount() for k in ("generate","sidewalks","optimize","traffic","crowds","traffic_signals")]
def disks(s):
    p = s.GetPrimAtPath(T + "/Spill")
    return len(p.GetChildren()) if p and p.IsActive() else 0
full = disks(s)
assert full > 4
frozen = upstream()
signal_count = n.node("signal_look").cookCount()
for val in (1.2, 2., .8):
    n.parm("lamp_intensity").set(val)
    stage()
assert signal_count == n.node("signal_look").cookCount()
for key in ("traffic_glow", "traffic_spill"):
    for val in (0., 2., 1.):
        n.parm(key).set(val)
        s = stage()
        assert disks(s) == (full if val else 0)
        red = s.GetAttributeAtPath(T + "/Lamps/Prototypes/Red/Model/_materials/Red/Karma.inputs:emission")
        assert red.Get() == n.evalParm("traffic_glow")
        if val:
            d = s.GetPrimAtPath(T + "/Spill").GetChildren()[0]
            assert d.GetAttribute("inputs:intensity").Get() == 4*n.evalParm("traffic_glow")*n.evalParm("traffic_spill")
state._section_do("toggle", key="lamp_draft")
assert state._shud_model("lookdev")["lookdev"]["lamp_draft"]
s = stage()
assert disks(s) == 4
assert len(s.GetPrimAtPath(root + "/Lighting/ViewLamps").GetChildren()) == 8
assert all(not p.GetChild(m.LAMP_NAME) for p in m.lamp_prototypes(s, root))
assert glow() > 0
for draft in (0, 1):
    n.setParms(dict(lamp_master=0, lamp_draft=draft))
    s = stage()
    assert disks(s) == 0 and not s.GetPrimAtPath(root + "/Lighting/ViewLamps") and glow() == 0
    assert s.GetAttributeAtPath(red.GetPath()).Get() == 0
    assert s.GetAttributeAtPath(root + "/Looks/signal/surface.inputs:emission").Get() == 0
    assert s.GetPrimAtPath("/World/Lights/Sun") and s.GetPrimAtPath("/World/Lights/Sky")
    n.parm("lamp_master").set(1)
    s = stage()
    assert disks(s) == (4 if draft else full) and glow() > 0
state._section_do("toggle", key="lamp_draft")
s = stage()
assert disks(s) == full and not s.GetPrimAtPath(root + "/Lighting/ViewLamps")
assert all(p.GetChild(m.LAMP_NAME).IsActive() for p in m.lamp_prototypes(s, root))
assert upstream() == frozen and json.loads(n.evalParm("authored")) == damaged
print("OK passive Lookdev, 1.59 data recovery, stable upstream cook counts, full and fast light budgets")
