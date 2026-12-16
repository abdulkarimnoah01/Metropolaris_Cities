"""Bake the supplied Traffic.usd into four instanced parts. Run once in hython with the source directory."""
from pathlib import Path
import sys
import re
import shutil
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, Sdf, Vt, Gf
from collections import defaultdict

folder = Path(__file__).resolve().parents[1]/"assets/traffic"
source = Path(sys.argv[1])/"Traffic.usd"
if source.resolve().parent == folder.resolve():
    raise ValueError("Use the original asset directory, separate from assets/traffic.")
looks = (source.parent/"Looks.usda").read_text(encoding="utf-8")
# Replace the fixed lettering with enamel. The City supplies the new border and text.
start = looks.index('        def Material "Sign"')
end = looks.index('        def Material "Amber"', start)
looks = looks[:start] + """        def Material "Sign"
        {
            token outputs:mtlx:surface.connect = </Traffic/_materials/Sign/Karma.outputs:out>
            token outputs:surface.connect = </Traffic/_materials/Sign/Preview.outputs:surface>
            def Shader "Karma"
            {
                uniform token info:id = "ND_standard_surface_surfaceshader"
                color3f inputs:base_color = (0.006, 0.095, 0.054)
                float inputs:specular_roughness = 0.42
                token outputs:out
            }
            def Shader "Preview"
            {
                uniform token info:id = "UsdPreviewSurface"
                color3f inputs:diffuseColor = (0.006, 0.095, 0.054)
                token outputs:surface
            }
        }

""" + looks[end:]
maps = set(re.findall(r"Textures/([A-Za-z]+[.]png)",looks))
assert len(maps)==16, maps
(folder/"Textures").mkdir(parents=True,exist_ok=True)
for name in sorted(maps):
    shutil.copyfile(source.parent/"Textures"/name,folder/"Textures"/name)
(folder/"Looks.usda").write_text(looks.rstrip()+"\n",encoding="utf-8")
src = Usd.Stage.Open(source.as_posix())
stage = Usd.Stage.CreateInMemory()
root = UsdGeom.Xform.Define(stage, "/Traffic").GetPrim()
stage.SetDefaultPrim(root)
UsdGeom.SetStageMetersPerUnit(stage, 1.)
UsdGeom.SetStageUpAxis(stage, "Y")
# Preserve the original MaterialX and Preview graphs, including all four state variants.
layer = stage.GetRootLayer()
Sdf.CopySpec(src.GetRootLayer(), "/Traffic", layer, "/Traffic")
root = stage.GetPrimAtPath("/Traffic")
root.SetSpecifier(Sdf.SpecifierDef)
root.SetTypeName("Xform")
layer.subLayerPaths = ["./Looks.usda"]
stage.SetDefaultPrim(root)
stage.SetMetadata("upAxis","Y")
stage.SetMetadata("metersPerUnit",1.)
cache = UsdGeom.XformCache()
parts = defaultdict(list)
for p in src.Traverse():
    if not p.IsA(UsdGeom.Mesh):
        continue
    m = UsdGeom.Mesh(p)
    xf = np.asarray(cache.GetLocalToWorldTransform(p))
    pts = np.asarray(m.GetPointsAttr().Get()) @ xf[:3,:3] + xf[3,:3]
    name = p.GetParent().GetName()
    # Break at the two arm clamps. Only the bare tube stretches on wider roads.
    if name == "Arm":
        part = "Arm"
        pts[:,0] += .08
    elif pts[:,0].mean() < -7.9:
        part = "End"
        pts[:,0] += 8.08
    elif pts[:,0].mean() < -4:
        part = "Head"
        pts += [6.21,-6.1,0]
    else:
        part = "Mast"
    count = np.asarray(m.GetFaceVertexCountsAttr().Get())
    idx = np.asarray(m.GetFaceVertexIndicesAttr().Get())
    uv = np.asarray(UsdGeom.PrimvarsAPI(p).GetPrimvar("st").ComputeFlattened())
    norm = np.asarray(m.GetNormalsAttr().Get()) @ xf[:3,:3]
    if m.GetNormalsInterpolation()=="vertex":
        norm = norm[idx]
    assert len(idx)==len(uv)==len(norm)
    subsets = UsdGeom.Subset.GetAllGeomSubsets(m)
    for sub in subsets or [None]:
        mat = UsdShade.MaterialBindingAPI(sub.GetPrim() if sub else p).ComputeBoundMaterial()[0]
        mask = np.ones(len(count),bool)
        if sub:
            mask[:] = False
            mask[np.asarray(sub.GetIndicesAttr().Get())] = True
        use = np.repeat(mask,count)
        verts,local = np.unique(idx[use],return_inverse=True)
        parts[part,mat.GetPrim().GetName()].append((pts[verts],count[mask],local,norm[use],uv[use]))
for (part,mat),chunks in sorted(parts.items()):
    UsdGeom.Xform.Define(stage,"/Traffic/"+part)
    mesh = UsdGeom.Mesh.Define(stage,"/Traffic/"+part+"/"+mat)
    pos,counts,ids,norm,uv = zip(*chunks)
    f3=lambda a:Vt.Vec3fArray.FromNumpy(np.concatenate(a).astype('f'))
    ints=lambda a:Vt.IntArray.FromNumpy(np.concatenate(a).astype('i'))
    data = f3(pos)
    mesh.CreatePointsAttr(data)
    mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(data))
    mesh.CreateFaceVertexCountsAttr(ints(counts))
    mesh.CreateFaceVertexIndicesAttr(ints([v+offset for v,offset in zip(ids,np.cumsum([0]+list(map(len,pos))))]))
    mesh.CreateNormalsAttr(f3(norm))
    mesh.SetNormalsInterpolation("faceVarying")
    mesh.CreateSubdivisionSchemeAttr("none")
    UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st",Sdf.ValueTypeNames.TexCoord2fArray,"faceVarying").Set(
        Vt.Vec2fArray.FromNumpy(np.concatenate(uv).astype('f')))
    mesh.GetPrim().CreateRelationship("material:binding",False).SetTargets(["/Traffic/_materials/"+mat])
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim())
    print(part,mat,len(data))
layer.Export((folder/'Traffic.usdc').as_posix())
