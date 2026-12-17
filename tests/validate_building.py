"""Validate otls/metropolaris_building_1.59.hda (SOP building generator) and its use as a Metropolaris model library.

    hython tests/validate_building.py
"""
import collections
import os
import shutil
import sys
import tempfile
import time

import hou
from pxr import Usd, UsdGeom, UsdShade

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, ROOT + "/src")
import metropolaris as m

OTLS = os.environ.get("METROPOLARIS_OTLS_DIR") or ROOT + "/otls"  # another Houdini's build
HDA = OTLS + "/metropolaris_building_1.59.hda"
hou.hda.installFile(HDA, change_oplibraries_file=False)
d = hou.hda.definitionsInFile(HDA)[0]
assert d.nodeTypeName() == "metropolaris::building::1.59"
PARTS = {"wall", "trim", "glass", "frame", "metal", "shop", "door", "sign", "awning", "roof", "wood"}

# 1. native SOPs only: no Python nodes, no Python module, the export button is HScript
assert "PythonModule" not in d.sections(), "generator must not carry Python"
geo = hou.node("/obj").createNode("geo")
b = geo.createNode("metropolaris::building::1.59")
b.cook(force=True)  # a locked asset creates its contents on first cook
kinds = collections.Counter(n.type().name() for n in b.allSubChildren())
assert len(kinds) > 10 and not any("python" in k for k in kinds), kinds
assert d.parmTemplateGroup().find("export").scriptCallbackLanguage() == hou.scriptLanguage.Hscript


def cook(**kw):
    for k, v in kw.items():
        b.parm(k).set(v)
    t = time.time()
    b.cook(force=True)
    g = b.geometry()
    assert g and not b.errors(), b.errors()
    return g, time.time() - t


def centroid_z(p):
    return sum(v.point().position()[2] for v in p.vertices()) / p.numVertices()


# 2. conventions: base centred on the origin, every prim named after its material, street front +Z
g, t_def = cook()
bb = g.boundingBox()
assert abs(bb.minvec()[1]) < 1e-4 and abs(bb.center()[0]) < 1e-3 and abs(bb.center()[2]) < 1e-3, bb
names = collections.Counter(p.attribValue("name") for p in g.prims())
assert set(names) <= PARTS and "" not in names, names
assert {"wall", "glass", "shop", "door", "trim"} <= set(names), names
assert all(centroid_z(p) > 0 for p in g.prims() if p.attribValue("name") in ("shop", "door", "sign", "awning")), "street front is not +Z"
walls = [p for p in g.prims() if p.attribValue("name") == "wall"]
zf = max(centroid_z(p) for p in walls)
assert all(p.normal()[2] > .99 for p in walls if centroid_z(p) > zf - 1e-3), "front wall faces inward"

# 3. massing parameters drive the size; seeds vary the layout deterministically
h4 = cook(floors=4)[0].boundingBox().sizevec()[1]
h12 = cook(floors=12)[0].boundingBox().sizevec()[1]
assert abs(h12 - h4 - 8 * b.parm("floor_h").eval()) < 1e-3, (h4, h12)
gx = cook(width=30, floors=8)[0]
glass_x = [v.point().position()[0] for p in gx.prims() if p.attribValue("name") == "glass" for v in p.vertices()]
assert max(glass_x) - min(glass_x) <= 30 + 1e-3, "windows outside the wall"


def pieces(**kw):
    cook(**kw)
    return collections.Counter(p.attribValue("piece") for p in b.node("layout").geometry().points())


p_res = pieces(style=0, balcony=1, width=20)
p_off = pieces(style=2)
assert p_res["balcony"] > 0 and "curtain" not in p_res, p_res
assert p_off["curtain"] > 0 and not p_off["balcony"] and not p_off["window"], p_off
sig = lambda: round(sum(sum(pt.position()) for pt in b.geometry().points()), 3)
cook(style=0, balcony=.4, seed=1); s1 = sig()
cook(seed=2); s2 = sig()
cook(seed=1); s1b = sig()
assert s1 == s1b and s1 != s2, (s1, s1b, s2)
_, t_big = cook(tiers=3, floors=30, width=40, depth=30, tank=1)
assert b.geometry().boundingBox().sizevec()[0] < 41.5
tris_big = sum(p.numVertices() - 2 for p in b.geometry().prims())
assert t_big < 2.0, t_big

# 4. export: one self-contained USD with a material per part, Y-up metres, default prim
tmp = tempfile.mkdtemp().replace("\\", "/")
usd_dir = set(os.listdir(ROOT + "/usd")) if os.path.isdir(ROOT + "/usd") else set()
lib_dir = tmp + "/GenKit"
specs = [dict(style=0, floors=6, width=18, depth=14, seed=1, tiers=1, tank=1),
         dict(style=0, floors=9, width=24, depth=16, seed=2, tiers=1, tank=0),
         dict(style=1, floors=4, width=26, depth=18, seed=3, tiers=1),
         dict(style=1, floors=7, width=20, depth=20, seed=4, tiers=2),
         dict(style=2, floors=16, width=28, depth=24, seed=5, tiers=2),
         dict(style=2, floors=30, width=34, depth=30, seed=6, tiers=3)]
sizes = {}
for i, kw in enumerate(specs):
    cook(**kw)
    sizes["b%d" % i] = b.geometry().boundingBox().sizevec()
    b.parm("export_file").set("%s/b%d.usd" % (lib_dir, i))
    b.parm("export").pressButton()
assert sorted(os.listdir(lib_dir)) == ["b%d.usd" % i for i in range(len(specs))], os.listdir(lib_dir)
assert (set(os.listdir(ROOT + "/usd")) if os.path.isdir(ROOT + "/usd") else set()) == usd_dir, "export wrote side files"
st = Usd.Stage.Open(lib_dir + "/b0.usd")
assert st.GetDefaultPrim().GetPath() == "/Building" and UsdGeom.GetStageUpAxis(st) == "Y"
meshes = [p for p in st.Traverse() if p.IsA(UsdGeom.Mesh)]
assert {p.GetName() for p in meshes} <= PARTS and len(meshes) >= 8
assert all(UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0] for p in meshes), "unbound part"

# 5. Metropolaris: the export folder is a model library
lib = m.load_library(lib_dir, "SciFi", 1e7)
assert [x["name"] for x in lib] == ["GenKit_b%d" % i for i in range(len(specs))], [x["name"] for x in lib]
for x in lib:
    s_ = sizes[x["name"].split("_")[1]]
    assert abs(x["w"] - s_[0]) < 1e-2 and abs(x["h"] - s_[1]) < 1e-2 and abs(x["d"] - s_[2]) < 1e-2, (x, s_)
pf = m.street_plan("grid", 600, 600, 120, 80, seed=1)
stage = Usd.Stage.CreateInMemory()
r = m.build(stage, pf, dict(library=lib, lot_frontage=26, lot_depth=24, min_height=12, max_height=90))
used = sum(1 for p in stage.Traverse() if p.IsInstanceable() and p.GetPath().pathString.count("/Prototypes/GenKit_"))
assert r["buildings"] > 50 and used >= 3 and r["fallbacks"] < r["buildings"], (r["buildings"], used, r["fallbacks"])
shutil.rmtree(tmp, ignore_errors=True)
print("OK  building: native SOPs only (%d nodes, no Python), base centred, parts named, front +Z, floors and width "
      "drive size, seeds deterministic; default cook %.2f s, 30-floor 3-tier %.2f s (%d tris); export: single USD, "
      "materials per part, Y-up; Metropolaris library from the export folder: %d models, %d buildings, %d prototypes used, "
      "%d fallbacks" % (sum(kinds.values()), t_def, t_big, tris_big, len(lib), r["buildings"], used, r["fallbacks"]))

# 2. the Update button of both HDAs: offline, a bare clone stands in for GitHub

import hda_update  # noqa: E402

CITY = OTLS + "/metropolaris_city_1.59.hda"
src_upd = open(ROOT + "/src/hda_update.py", encoding="utf-8").read()
for f in (HDA, CITY):
    hou.hda.installFile(f, change_oplibraries_file=False)  # the city file is not always on the HOUDINI_PATH (a version not installed yet)
    df = [d_ for d_ in hou.hda.definitionsInFile(f) if "::atmolayer::" not in d_.nodeTypeName()][0]  # 1.28: + the layer SOP
    assert df.sections()["update.py"].contents() == src_upd, (f, "update.py section out of date: rebuild the HDA")
    pt = df.parmTemplateGroup().find("update")
    assert pt and "sections()['update.py']" in pt.scriptCallback() and pt.scriptCallbackLanguage() == hou.scriptLanguage.Python, f
ns = {}
exec(src_upd, ns)  # the section runs only when the button passes kwargs
assert callable(ns["run"])


print("OK  update: both HDAs carry the shared update.py section and its button")
# The git-clone Update test and the old release-package test lived here until 1.46; releases are now checked by
# tests/validate_release.py.
