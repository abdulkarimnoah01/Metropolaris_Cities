"""H22 regression with synthetic UsdSkel data, no catalog or character dependencies."""
import json
import os
from pathlib import Path
import sqlite3
import tempfile

import hou
from pxr import Gf, Usd, UsdGeom, UsdSkel

version = os.environ.get("METROPOLARIS_CITY_VERSION", "1.54")
otls = Path(os.environ.get("METROPOLARIS_OTLS_DIR", Path(__file__).resolve().parents[1]/"otls"))
hou.hda.installFile(str(otls/f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
node = hou.node("/stage").createNode("metropolaris::city::"+version)
m = node.hdaModule()
adapter = m.crowd_adapter(node)


def make_character(file):
    s = Usd.Stage.CreateNew(str(file))
    UsdGeom.SetStageMetersPerUnit(s, 1.)
    root = UsdSkel.Root.Define(s, "/Actor")
    s.SetDefaultPrim(root.GetPrim())
    skeleton = UsdSkel.Skeleton.Define(s, "/Actor/Rig")
    joints = ["Hips", "Hips/Chest"]
    xyz = [(0, 1, 0), (0, 1.3, 0)]
    for side, sign in (("Left",1), ("Right",-1)):
        leg = "Hips/"+side+"UpLeg"
        arm = "Hips/Chest/"+side+"Arm"
        joints.extend([leg, leg+"/"+side+"Leg", arm, arm+"/"+side+"ForeArm"])
        xyz.extend([(.1*sign,1,0), (.1*sign,.5,0), (.2*sign,1.4,0), (.5*sign,1.4,0)])
    bind = [Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(*v)) for v in xyz]
    skeleton.CreateJointsAttr(joints)
    skeleton.CreateBindTransformsAttr(bind)
    skeleton.CreateRestTransformsAttr(UsdSkel.ComputeJointLocalTransforms(UsdSkel.Topology(joints), bind))
    mesh = UsdGeom.Mesh.Define(s, "/Actor/Body")
    mesh.CreatePointsAttr([(.1,0,0),(-.1,0,0),(0,1.7,0),(.8,1.4,0),(-.8,1.4,0)])
    mesh.CreateFaceVertexCountsAttr([3,3])
    mesh.CreateFaceVertexIndicesAttr([0,2,1,2,3,4])
    mesh.CreateSubdivisionSchemeAttr("none")
    skin = UsdSkel.BindingAPI.Apply(mesh.GetPrim())
    skin.CreateSkeletonRel().SetTargets([skeleton.GetPath()])
    skin.CreateJointIndicesPrimvar(False, 1).Set([3,7,1,5,9])
    skin.CreateJointWeightsPrimvar(False, 1).Set([1.]*5)
    skin.CreateGeomBindTransformAttr(Gf.Matrix4d(1))
    s.GetRootLayer().Save()


with tempfile.TemporaryDirectory() as folder:
    file = Path(folder)/"actor.usda"
    make_character(file)
    db = Path(folder)/"assetCatalog.db"
    con = sqlite3.connect(str(db))
    con.execute("create table items (name, item_file, item_data, thumbnail, marked_for_deletion, item_type)")
    for name, model in (("Actor","rigged"), ("Static","static"), ("Skip","rigged")):
        con.execute("insert into items values (?,?,?,null,0,'asset')",
                    (name, "./"+name.lower()+".usda", json.dumps({"variants":{"model":model}})))
    con.commit()
    con.close()
    class Library:
        USD_SUFFIXES = (".usd", ".usda")
        expand_path = staticmethod(str)
        load_library = staticmethod(lambda: {"assets": [dict(name="Local",file="local.usd")]})
    rows = adapter.choices(Library, adapter.catalog_rows(db), "Skip")
    assert [r["name"] for r in rows] == ["Actor", "Local"]
    asset = rows[0]["file"]
    assert Path(asset) == file
    token, data = adapter.prepare(asset)
    assert data["walk"][2] == "procedural" and data["idle"][2] == "procedural"
    assert adapter.prepare(asset)[1] is data
    node.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=300, grid_sizey=300,
                       grid_blockx=75, grid_blocky=75, paving_mode="basic", traffic_start=1001, traffic_end=1040,
                       crowd_count=32, crowd_mode="ambient", crowd_rigs=json.dumps([asset])))
    stage = node.stage()
    assert stage and not node.errors(), node.errors()
    base = "/World/City/Crowds/Pedestrians"
    pi = UsdGeom.PointInstancer.Get(stage, base)
    assert len(pi.GetPrototypesRel().GetTargets()) == 5
    assert len(pi.GetPositionsAttr().Get(1001)) == 32
    for i in (0,1,2,3,4):
        path = base+f"/Shapes/P{i}"
        mesh = UsdGeom.Mesh.Get(stage, path+"/Agent/Skin0")
        assert mesh.ComputePurpose()=="render" and UsdGeom.Imageable.Get(stage,path+"/Guide").ComputePurpose()=="proxy"
        points = mesh.GetPointsAttr()
        assert points.Get(1001)!=points.Get(1008)
        assert min(v[1] for v in points.Get(1008))==0
    gen = node.node("generate").cookCount()
    if tuple(map(int, version.split("."))) >= (1,54):
        assert not node.evalParm("crowd_lite")
        sim = node.node("crowds").cookCount()
        path = base+"/Shapes/P1"
        original = stage.GetPrimAtPath(path+"/Agent/Skin0").GetAttribute("points").Get(1008)
        for enabled in (True, False, True):
            node.parm("crowd_lite").set(enabled)
            stage = node.stage()
            assert not node.errors() and not node.node("crowd_preview").warnings(), node.node("crowd_preview").warnings()
            assert node.node("crowds").cookCount() == sim
            assert stage.GetPrimAtPath(path+"/Agent/Skin0").GetAttribute("points").Get(1008) == original
            lite = UsdGeom.Mesh.Get(stage, path+"/Lite0")
            assert bool(lite) == enabled
            assert stage.GetPrimAtPath(path+"/Guide").IsActive() != enabled
            if lite:
                assert lite.ComputePurpose() == "proxy"
                assert lite.GetPointsAttr().Get(1008) == original
                assert lite.GetPointsAttr().Get(1001) != original
        print("OK character proxy, cache reuse, render isolation and no simulation recook")
    node.parm("crowd_mode").set("static")
    assert not node.stage().GetPrimAtPath(base+"/Shapes/P0/Agent/Skin0").GetAttribute("points").GetTimeSamples()
    node.parm("crowd_rigs").set("")
    assert node.stage().GetPrimAtPath(base+"/Shapes/P0/Body")
    assert gen == node.node("generate").cookCount()
print("OK Asset Library and read-only catalog, exclusions, clip-free humanoid, static, animation and reset")
