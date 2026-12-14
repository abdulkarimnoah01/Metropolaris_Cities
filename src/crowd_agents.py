"""USD Skel crowd adapters. Read sources in isolated USD sessions, never edit the gallery."""
import collections
import contextlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdSkel, Vt


def catalog_rows(path):
    """Read a Solaris catalog without changing the active database or its variant choices."""
    db = Path(path).absolute()
    uri = db.as_uri()
    if uri.startswith("file://") and not uri.startswith("file:///"):
        uri = "file:////" + uri[7:]  # SQLite treats a UNC server as part of the path.
    with contextlib.closing(sqlite3.connect(uri+"?mode=ro", uri=True, timeout=2)) as con:
        for name, file, data, image in con.execute(
                "SELECT name,item_file,item_data,thumbnail FROM items "
                "WHERE marked_for_deletion=0 AND item_type='asset' ORDER BY name"):
            if not file:
                continue
            try:
                model = json.loads(data or "{}").get("variants", {}).get("model", "")
            except (ValueError, AttributeError, TypeError):
                model = ""
            if model == "static":
                continue
            if not os.path.isabs(file) and not file.startswith("$"):
                file = str(db.parent / file)
            yield dict(name=name or Path(file).stem, file=file, thumb=image or b"")


def choices(lib, gallery, excluded):
    """One choice per USD. A static and rigged variant often share a file."""
    def key(s):
        return re.sub(r"[^a-z0-9]", "", s.casefold())

    denied = {key(s) for s in excluded.split(",") if key(s)}
    seen = set()
    assets = []
    for group, rows in (("Asset Gallery", gallery), ("Asset Library", lib.load_library()["assets"])):
        for a in rows:
            name = a["name"]
            file = lib.expand_path(a["file"]).replace("\\", "/")
            if not file.lower().endswith(lib.USD_SUFFIXES) or name.lower().endswith("(static)"):
                continue
            if key(Path(file).stem) in denied or key(re.sub(r"\s*\(rigged\)$", "", name, flags=re.I)) in denied:
                continue
            ident = os.path.normcase(os.path.normpath(file))
            if ident not in seen:
                seen.add(ident)
                assets.append(dict(a, file=file, category=group))
    return assets


def open_rig(path):
    stage = Usd.Stage.Open(path)
    stage.SetEditTarget(stage.GetSessionLayer())
    root = stage.GetDefaultPrim()
    if not root:
        raise ValueError("USD needs a default component.")
    variants = root.GetVariantSet("model")
    if "rigged" in variants.GetVariantNames():
        variants.SetVariantSelection("rigged")
    skels = [p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton)]
    if len(skels) != 1:
        raise ValueError("Select a character with one USD skeleton.")
    return stage, root, skels[0]


def _binding(root, skel, role):
    # A fresh cache per clip avoids retaining the previous variant's animation binding.
    variants = root.GetVariantSet("clip")
    names = {v.lower(): v for v in variants.GetVariantNames()}
    if role in names:
        variants.SetVariantSelection(names[role])
    else:
        clip = next((p for p in Usd.PrimRange(root)
                     if p.IsA(UsdSkel.Animation) and p.GetName().lower() == role), None)
        UsdSkel.BindingAPI.Apply(skel).CreateAnimationSourceRel().SetTargets([clip.GetPath()] if clip else [])
    cache = UsdSkel.Cache()
    for p in Usd.PrimRange(root):
        if p.IsA(UsdSkel.Root):
            cache.Populate(UsdSkel.Root(p), Usd.PrimDefaultPredicate)
    query = cache.GetSkelQuery(UsdSkel.Skeleton(skel))
    meshes = []
    for p in Usd.PrimRange(root):
        if not p.IsA(UsdGeom.Mesh) or UsdGeom.Imageable(p).ComputePurpose() in ("proxy", "guide"):
            continue
        if UsdGeom.Imageable(p).ComputeVisibility() == "invisible":
            continue
        skin = cache.GetSkinningQuery(p)
        if not skin or not skin.HasJointInfluences() or UsdSkel.BindingAPI(p).GetInheritedSkeleton().GetPrim() != skel:
            raise ValueError("All visible meshes must be bound under a SkelRoot.")
        meshes.append((p, skin))
    if not query or not meshes:
        raise ValueError("No weighted render meshes found.")
    return query, meshes


def _bone(name):
    name = re.sub(r"[^a-z0-9]", "", name.split("/")[-1].split(":")[-1].lower()).removeprefix("mixamorig")
    for side, sign in (("left", 1), ("right", -1), ("l", 1), ("r", -1)):
        for stem in (name.removeprefix(side), name.removesuffix(side)):
            if stem == name:
                continue
            for part, variants in (("hip", ("upperleg", "upleg", "thigh")),
                                   ("knee", ("lowerleg", "leg", "calf", "shin")),
                                   ("shoulder", ("upperarm", "arm")), ("elbow", ("lowerarm", "forearm"))):
                if stem in variants:
                    return part, sign
    return ("chest" if name in ("chest", "spine2", "spine02") else "", 0)


def _generic(query, world):
    """Procedural fallback for a skinned humanoid without named clips. No fixed joint indices."""
    bones = [_bone(n) for n in query.GetJointOrder()]
    if not {(part, sign) for part in ("hip","knee","shoulder","elbow") for sign in (1,-1)}.issubset(bones):
        raise ValueError("Supply idle and walk clips or named left/right upper and lower arm and leg joints.")
    bind = query.GetJointWorldBindTransforms()
    pivots = [(m * world).ExtractTranslation() for m in bind]
    parents = query.GetTopology().GetParentIndices()
    inverse = world.GetInverse()
    down = Gf.Vec3d(0, -1, 0)
    lower = {}
    for i, (part, sign) in enumerate(bones):
        if part == "shoulder":
            arm = pivots[bones.index(("elbow",sign))] - pivots[i]
            lower[i] = Gf.Rotation(arm.GetNormalized(), down).GetQuat()

    def sample(t, walk):
        deltas = []
        for i, (part, sign) in enumerate(bones):
            turn = Gf.Matrix4d(1)
            if i in lower:
                turn.SetRotate(Gf.Rotation(lower[i]))
            phase = t if sign == 1 else t+math.pi
            swing = math.sin(phase) if walk else 0.
            bend = max(0., math.cos(phase))**2 if walk else 0.
            angle = dict(hip=-24*swing-4*bend, knee=36*bend, shoulder=16*swing,
                         elbow=-10, chest=1.8*math.cos(t)).get(part, 0)
            turn *= Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0), angle))
            p = pivots[i]
            delta = Gf.Matrix4d(1).SetTranslate(-p) * turn * Gf.Matrix4d(1).SetTranslate(p)
            if parents[i] >= 0:
                delta *= deltas[parents[i]]
            deltas.append(delta)
        return Vt.Matrix4dArray([world * d * inverse for d in deltas])
    return sample


def _surface(p):
    # Store only topology, shading primvars and material references. Normals regenerate on the moving mesh.
    attrs = []
    for a in p.GetAuthoredAttributes():
        k = a.GetName()
        if k in ("faceVertexCounts", "faceVertexIndices", "doubleSided", "orientation", "subdivisionScheme",
                 "holeIndices") or (k.startswith("primvars:") and not k.startswith(("primvars:skel:", "primvars:normals"))):
            attrs.append((k, a.GetTypeName(), a.Get(), a.GetMetadata("interpolation"), a.GetMetadata("elementSize")))
    def material(prim):
        mat = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
        if mat:
            for spec in mat.GetPrim().GetPrimStack():
                if spec.layer.realPath and spec.specifier == Sdf.SpecifierDef and not spec.path.ContainsPrimVariantSelection():
                    return spec.layer.realPath.replace("\\","/"), spec.path
            raise ValueError("Material needs a referenceable USD definition.")
    subsets = [(sub.GetIndicesAttr().Get(), material(sub.GetPrim()))
               for sub in UsdShade.MaterialBindingAPI(p).GetMaterialBindSubsets()]
    return attrs, material(p), subsets


def _street_arms(query, world):
    """Repose only the arm chains. Keep the source gait, spine and shoulder anchors."""
    bones = [_bone(n) for n in query.GetJointOrder()]
    if not {(part, sign) for part in ("hip", "knee", "shoulder", "elbow")
            for sign in (1,-1)}.issubset(bones):
        return None
    parents = query.GetTopology().GetParentIndices()
    pivots = [(m * world).ExtractTranslation() for m in query.GetJointWorldBindTransforms()]
    inv = world.GetInverse()
    arms = []
    for sign in (1,-1):
        arm, elbow, hip, knee = [bones.index((part, sign)) for part in ("shoulder","elbow","hip","knee")]
        arms.append((sign, arm, elbow, hip, knee))

    def repose(transforms, pose, phase, walk):
        deltas = {}
        for sign, arm, elbow, hip, knee in arms:
            shoulder = (pose[arm]*world).ExtractTranslation()
            thigh = (pose[knee]*world).ExtractTranslation() - (pose[hip]*world).ExtractTranslation()
            swing = -.72*thigh.GetNormalized()[2] if walk else .035*math.sin(phase)*sign
            direction = Gf.Vec3d(sign*.24, -1, swing-.06).GetNormalized()
            turn = Gf.Rotation((pivots[elbow]-pivots[arm]).GetNormalized(), direction)
            deltas[arm] = (Gf.Matrix4d(1).SetTranslate(-pivots[arm]) *
                           Gf.Matrix4d(1).SetRotate(turn) * Gf.Matrix4d(1).SetTranslate(shoulder))
            joint = deltas[arm].Transform(pivots[elbow])
            bend = Gf.Rotation(Gf.Vec3d(1,0,0), -12-max(0.,swing)*18)
            deltas[elbow] = (deltas[arm] * Gf.Matrix4d(1).SetTranslate(-joint) *
                             Gf.Matrix4d(1).SetRotate(bend) * Gf.Matrix4d(1).SetTranslate(joint))
        for i, parent in enumerate(parents):
            if i not in deltas and parent in deltas:
                deltas[i] = deltas[parent]
            if i in deltas:
                transforms[i] = world * deltas[i] * inv
    return repose


def _cycle(stage, root, skel, role, relax):
    query, meshes = _binding(root, skel, role)
    anim = query.GetAnimQuery()
    times = anim.GetJointTransformTimeSamples() if anim else []
    walk = role == "walk"
    unit = UsdGeom.GetStageMetersPerUnit(stage) if stage.HasAuthoredMetadata("metersPerUnit") else 1.
    conversion = Gf.Matrix4d(1).SetScale(unit)
    if UsdGeom.GetStageUpAxis(stage) == "Z":
        conversion *= Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),-90))
    world = UsdGeom.XformCache().GetLocalToWorldTransform(skel) * conversion
    if len(times) > 1:
        arms = _street_arms(query, world) if relax else None
        rate = stage.GetTimeCodesPerSecond()
        duration = (times[-1]-times[0]+1)/rate
        samples = min(96, max(4, round(duration*rate)))
        fallback = None
    else:
        duration, samples = (1.,24) if walk else (3.,36)
        fallback = _generic(query, world)
    bodies = [(_surface(p), []) for p, _ in meshes]
    for i in range(samples):
        frame = 0. if fallback else times[0] + i*duration*rate/samples
        if fallback:
            transforms = fallback(math.tau*i/samples, walk)
            offset = np.zeros(3)
        else:
            transforms = query.ComputeSkinningTransforms(frame)
            pose = query.ComputeJointSkelTransforms(frame)
            if arms:
                arms(transforms, pose, math.tau*i/samples, walk)
            pos = np.array((pose[0]*world).ExtractTranslation())
            if not i:
                origin = pos
            offset = (pos-origin) * [1,0,1]
        arrays = []
        for p, skin in meshes:
            pts = p.GetAttribute("points").Get()
            if not skin.ComputeSkinnedPoints(transforms, pts, frame):
                raise ValueError("USD skin deformation failed.")
            m = np.asarray(world)
            arrays.append(np.asarray(pts) @ m[:3,:3] + m[3,:3] - offset)
        floor = min(a[:,1].min() for a in arrays)
        for a, (_, cycle) in zip(arrays, bodies):
            a[:,1] -= floor
            if not np.isfinite(a).all():
                raise ValueError("Invalid skin bounds.")
            cycle.append(Vt.Vec3fArray.FromNumpy(a.astype(np.float32)))
    if walk and all(c[0] == c[len(c)//4] == c[len(c)//2] for _, c in bodies):
        raise ValueError("The walk clip has no motion.")
    return duration, bodies, "procedural" if fallback else "clip"


def _stamp(files):
    return tuple((p, os.stat(p).st_mtime_ns) for p in files)


_CACHE = collections.OrderedDict()


def prepare(path, relax=True):
    key = (path, relax)
    cached = _CACHE.get(key)
    if cached and cached[0] == _stamp(p for p, _ in cached[0]):
        _CACHE.move_to_end(key)
        return cached
    stage, root, skel = open_rig(path)
    result = {role: _cycle(stage, root, skel, role, relax) for role in ("idle", "walk")}
    result["character"] = root.GetCustomDataByKey("displayName") or root.GetName()
    stamp = _stamp(sorted({layer.realPath for layer in stage.GetUsedLayers() if layer.realPath}))
    _CACHE[key] = stamp, result
    if len(_CACHE) > 12:
        _CACHE.popitem(last=False)
    return stamp, result


def author(stage, path, data, phase, frames, fps, speed):
    """Five shared prototypes per character, regardless of population. No per-pedestrian rigs."""
    duration, bodies, source = data["walk" if phase else "idle"]
    if phase:
        duration *= 1.38/speed
    render = UsdGeom.Xform.Define(stage, path)
    render.CreatePurposeAttr("render")
    render.GetPrim().SetCustomDataByKey("metropolaris:character", data["character"])
    render.GetPrim().SetCustomDataByKey("metropolaris:motion", source)
    for j, ((attrs, mat, subsets), cycle) in enumerate(bodies):
        mesh = UsdGeom.Mesh.Define(stage, path+"/Skin%d"%j)
        prim = mesh.GetPrim()
        for key, kind, value, interpolation, size in attrs:
            a = prim.CreateAttribute(key, kind, custom=False)
            if value is not None:
                a.Set(value)
            if interpolation:
                a.SetMetadata("interpolation", interpolation)
            if size:
                a.SetMetadata("elementSize", size)
        binding = UsdShade.MaterialBindingAPI.Apply(prim)
        for k, (indices, ref) in enumerate([(None, mat)]+subsets):
            if ref:
                target = binding
                if indices is not None:
                    sub = binding.CreateMaterialBindSubset("Part%d"%k, indices)
                    target = UsdShade.MaterialBindingAPI.Apply(sub.GetPrim())
                material = UsdShade.Material.Define(stage, path+"/Look%d_%d"%(j,k))
                material.GetPrim().GetReferences().AddReference(*ref)
                target.Bind(material)
        offset = round((phase-1)*len(cycle)/4) if phase else 0
        points = mesh.CreatePointsAttr()
        if len(frames) == 1:
            points.Set(cycle[offset])
        else:
            step = duration*fps/len(cycle)
            for i in range(math.ceil((frames[-1]-frames[0])/step)+1):
                points.Set(cycle[(i+offset) % len(cycle)], frames[0]+i*step)


# A view-only layer built from the already composed skin samples. No skeleton or
# texture lookups are needed when scrubbing the resulting point instancer.
PROXY_FACES = 650


def _tint(mesh, faces, retained):
    """Sample the material once, in linear RGB. Fall back to the authored display color."""
    display = mesh.GetDisplayColorAttr().Get()
    fallback = np.asarray(display)[0] if display else np.array([.19, .32, .44])
    if display and mesh.GetDisplayColorPrimvar().GetInterpolation() == "vertex":
        if len(display) > max(retained):
            return np.asarray(display)[retained]
    mat = UsdShade.MaterialBindingAPI(mesh.GetPrim()).ComputeBoundMaterial()[0]
    if not mat:
        return fallback
    shader = mat.ComputeSurfaceSource()[0]
    diffuse = shader.GetInput("diffuseColor") if shader else None
    if not diffuse:
        return fallback
    connection = diffuse.GetConnectedSource()
    if not connection:
        return np.asarray(diffuse.Get()) if diffuse.Get() is not None else fallback
    tex = UsdShade.Shader(connection[0].GetPrim())
    file = tex.GetInput("file") if tex else None
    asset = file.Get() if file else None
    st = UsdGeom.PrimvarsAPI(mesh).GetPrimvar("st")
    if not asset or not asset.resolvedPath or not st:
        return fallback
    from PIL import Image
    try:
        with Image.open(asset.resolvedPath) as image:
            pixels = np.asarray(image.convert("RGB").resize((256, 256), Image.Resampling.BOX))
    except OSError:
        return fallback
    uv = np.asarray(st.ComputeFlattened())
    if uv.ndim != 2 or uv.shape[1] != 2:
        return fallback
    if st.GetInterpolation() == "faceVarying" and len(uv) == len(faces):
        # A vertex may have several UVs at a seam. Pick a real corner, never an averaged UV.
        corner = np.zeros(int(faces.max()) + 1, np.int32)
        corner[faces] = np.arange(len(faces))
        uv = uv[corner[retained]]
    elif st.GetInterpolation() in ("vertex", "varying") and len(uv) > max(retained):
        uv = uv[retained]
    else:
        return fallback
    u, v = np.floor((uv % 1.) * 256).astype(int).clip(0, 255).T
    c = pixels[255-v, u].astype(np.float32) / 255.
    return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


def _reduce(mesh, budget):
    """Weld split UV seams for reduction, then retain original skin vertex indices."""
    import hou
    points = np.asarray(mesh.GetPointsAttr().Get(Usd.TimeCode.EarliestTime()))
    counts = np.asarray(mesh.GetFaceVertexCountsAttr().Get())
    indices = np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
    retained = np.arange(len(points))
    faces = indices
    if len(counts) > budget:
        _, unique, remap = np.unique(points.round(5), axis=0, return_index=True, return_inverse=True)
        corners = remap.reshape(-1)[indices]
        geo = hou.Geometry()
        geo.createPoints(points[unique].tolist())
        polys = (corners.reshape(-1, 3).tolist() if np.all(counts == 3) else
                 [f.tolist() for f in np.split(corners, np.cumsum(counts)[:-1])])
        geo.createPolygons(polys)
        reduced = hou.Geometry()
        verb = hou.sopNodeTypeCategory().nodeVerb("polyreduce::2.0")
        # A small edge length penalty keeps thin limbs when reducing a dense torso.
        verb.setParms(dict(target=2, finalcount=budget, originalpoints=1, equalizelengths=.02))
        verb.execute(reduced, [geo])
        if not reduced.prims():
            raise ValueError("PolyReduce produced an empty character")
        # The verb keeps original positions but does not retain integer point IDs.
        by_position = {tuple(points[i]): i for i in unique}
        xyz = np.asarray(reduced.pointFloatAttribValues("P"), np.float32).reshape(-1, 3)
        retained = np.array([by_position[tuple(p)] for p in xyz])
        counts = [p.numVertices() for p in reduced.prims()]
        faces = [v.point().number() for p in reduced.prims() for v in p.vertices()]
    colors = _tint(mesh, indices, retained)
    return (retained, Vt.IntArray.FromNumpy(np.asarray(counts, np.int32)),
            Vt.IntArray.FromNumpy(np.asarray(faces, np.int32)), colors)


def _write_lite(output, path, skin, reduced):
    retained, counts, faces, colors = reduced
    lite = UsdGeom.Mesh.Define(output, path)
    lite.CreatePurposeAttr("proxy")
    lite.CreateSubdivisionSchemeAttr("none")
    lite.CreateDoubleSidedAttr(True)
    lite.CreateFaceVertexCountsAttr(counts)
    lite.CreateFaceVertexIndicesAttr(faces)
    lite.CreateOrientationAttr(skin.GetOrientationAttr().Get())
    lite.CreateDisplayColorAttr(Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(colors.reshape(-1,3), np.float32)))
    lite.GetDisplayColorPrimvar().SetInterpolation("vertex" if colors.ndim == 2 else "constant")
    old, new = skin.GetPointsAttr(), lite.CreatePointsAttr()
    for frame in old.GetTimeSamples() or [Usd.TimeCode.Default()]:
        pts = np.asarray(old.Get(frame))[retained]
        new.Set(Vt.Vec3fArray.FromNumpy(pts), frame)


def preview_layer(stage, output, targets):
    """Reduce once per character. Its idle and walk poses use identical topology."""
    reduced = {}
    for i, path in enumerate(targets):
        agent = stage.GetPrimAtPath(path.AppendChild("Agent"))
        skins = ([UsdGeom.Mesh(p) for p in agent.GetChildren() if p.IsA(UsdGeom.Mesh)]
                 if agent else [UsdGeom.Mesh.Get(stage, path.AppendChild("Body"))])
        if not skins or not skins[0]:
            continue  # Static model pulls and capsule-only cities keep their guides.
        character = i//5
        if character not in reduced:
            sizes = [len(m.GetFaceVertexCountsAttr().Get()) for m in skins]
            total = max(1, sum(sizes))
            reduced[character] = [_reduce(m, max(12, round(PROXY_FACES*n/total))) for m,n in zip(skins,sizes)]
        if len(skins) != len(reduced[character]):
            raise ValueError("Character topology changes between clips")
        for j, skin in enumerate(skins):
            _write_lite(output, path.AppendChild("Lite%d" % j), skin, reduced[character][j])
        output.OverridePrim(path.AppendChild("Guide")).SetActive(False)
