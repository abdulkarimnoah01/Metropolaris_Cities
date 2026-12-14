"""Shared Electra poses for the City HDA and the optional standalone hython baker."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from datetime import datetime, timezone

import hou
import numpy as np
from pxr import Usd, UsdGeom, Vt

# Target joint to source bone endpoints. Directions avoid FBX pre-rotation and T vs A pose assumptions.
MAP = {"C_pelvis": ("Hips","Spine"), "C_spine_01": ("Spine","Spine1"),
       "C_spine_02": ("Spine1","Spine2"), "C_spine_03": ("Spine2","Neck"),
       "C_neck_01": ("Neck","Head"), "C_head": ("Head","HeadTop_End")}
TARGET = dict(C_pelvis="C_spine_01",C_spine_01="C_spine_02",C_spine_02="C_spine_03",
              C_spine_03="C_neck_01",C_neck_01="C_head")
for side, prefix in (("L_", "Left"), ("R_", "Right")):
    for joint, child, a, b in (("clavicle","upperarm","Shoulder","Arm"),("upperarm","lowerarm","Arm","ForeArm"),
                                ("lowerarm","hand","ForeArm","Hand"),("thigh","calf","UpLeg","Leg"),
                                ("calf","foot","Leg","Foot"),("foot","ball","Foot","ToeBase")):
        MAP[side+joint]=(prefix+a,prefix+b)
        TARGET[side+joint]=side+child


def read_pose(node):
    geo=node.geometry()
    if node.errors():
        raise ValueError(node.errors())
    points={p.attribValue("name").split(":")[-1]:p.position() for p in geo.points()}
    if len(points)!=len(geo.points()):
        raise ValueError("Ambiguous source names after removing namespaces")
    missing={k for name in TARGET for k in MAP[name]}-points.keys()
    if missing:
        raise ValueError("Missing Mixamo joints "+str(sorted(missing)))
    return points


def source(g, path, role, samples, info):
    fbx=g.createNode("kinefx::fbxanimimport")
    fbx.parm("fbxfile").set(str(path.resolve()))
    initial=read_pose(fbx)
    clip=fbx.geometry().attribValue("clipinfo")
    start,end=clip["range"]
    if initial["LeftUpLeg"][0] <= initial["RightUpLeg"][0] and role=="Rest":
        raise ValueError("Expected a Y-up rest pose facing +Z")
    info[role]=dict(file=path.name,modified_utc=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                    skeleton="Mixamo humanoid",target="Electra 2.0",sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    fps=clip["source_rate"],duration=end-start,provider="Local FBX",catalog="https://www.mixamo.com/")
    if role=="Rest":
        return initial
    if end-start<.25:
        raise ValueError("Animation is too short: "+path.name)
    poses=[]
    for i in range(samples):
        geo=fbx.geometryAtFrame(hou.timeToFrame(start+(end-start)*i/samples))
        poses.append({p.attribValue("name").split(":")[-1]:p.position() for p in geo.points()})
    if max((p["LeftFoot"]-p["RightFoot"]).distanceTo(poses[0]["LeftFoot"]-poses[0]["RightFoot"]) for p in poses)<.03 and role=="Walk":
        raise ValueError("Walk has no leg motion")
    hip=poses[0]["Hips"]
    info[role]["hip_travel_m"]=round((poses[-1]["Hips"]-hip).length(),4)
    info[role]["loop_error_m"]=round(max(((poses[-1][key]-poses[-1]["Hips"])-(poses[0][key]-hip)).length()
                                         for key in ("LeftFoot","RightFoot","LeftHand","RightHand")),4)
    return poses


def pose(rest, phase, walk, src):
    points=rest.points()
    names=rest.pointStringAttribValues("name")
    index={k:i for i,k in enumerate(names)}
    parent={b.number():a.number() for prim in rest.prims() for a,b in zip(prim.points(),prim.points()[1:])}
    positions, rotations={},{}
    identity=hou.Matrix3(1)
    for i,pt in enumerate(points):
        name=names[i]
        j=parent.get(i)
        rot=rotations.get(j,identity)
        pos=pt.position() if j is None else positions[j]+(pt.position()-points[j].position())*rot
        if src and name in TARGET:
            a,b=MAP[name]
            orig=points[index[TARGET[name]]].position()-pt.position()
            rot=orig.matrixToRotateTo(src[b]-src[a]).extractRotationMatrix3()
        elif not src:
            sign=1 if name.startswith("L_") else -1
            t=phase if sign==1 else phase+math.pi
            swing=math.sin(t)
            angle=0
            if walk:
                if name.endswith("_thigh"):
                    angle=-23*swing-5
                elif name.endswith("_calf"):
                    angle=6+38*max(0,math.cos(t))**2
                elif name.endswith("_foot"):
                    rot=identity
                elif name.endswith("_upperarm"):
                    angle=-17*swing
                elif name.endswith("_lowerarm"):
                    angle=-12
            if name=="C_spine_02":
                angle=1.5*math.cos(phase)
            if angle:
                rot=rot*hou.hmath.buildRotate((angle,0,0)).extractRotationMatrix3()
        if name=="C_pelvis":
            pos+=hou.Vector3((.022*math.cos(phase) if walk else .005*math.sin(phase), .018*math.cos(phase*2) if walk else 0,0))
        positions[i],rotations[i]=pos,rot
    out=hou.Geometry()
    out.merge(rest)
    for i,pt in enumerate(out.points()):
        pt.setPosition(positions[i])
        pt.setAttribValue("transform",(hou.Matrix3(points[i].attribValue("transform"))*rotations[i]).asTuple())
    return out


def mesh_cycle(electra, walk, poses=None, static=False):
    """Read Houdini's Electra in place. A SOP verb needs no edits to the artist's scene."""
    skin, rest = electra.geometry(), electra.geometry(1)
    deform = hou.sopNodeTypeCategory().nodeVerb("bonedeform")
    geo = hou.Geometry()
    samples = 1 if static else (24 if walk else 36)
    cycle = []
    for i in range(samples):
        skeleton = pose(rest, math.tau*i/samples, walk, poses[i] if poses else None)
        deform.execute(geo, [skin, rest, skeleton])
        if not i:
            counts = Vt.IntArray([p.numVertices() for p in geo.prims()])
            indices = Vt.IntArray([v.point().number() for p in geo.prims() for v in p.vertices()])
        pts = np.array(geo.pointFloatAttribValues("P"), dtype=np.float32).reshape(-1, 3)
        pts[:, 1] -= pts[:, 1].min()
        if not np.isfinite(pts).all() or not 1.1 < pts[:, 1].max() < 2.:
            raise ValueError("Invalid Electra body bounds")
        cycle.append(Vt.Vec3fArray.FromNumpy(pts))
    return counts, indices, cycle


def body(mesh, counts, indices):
    mesh.CreateSubdivisionSchemeAttr("none")
    mesh.CreateDisplayColorAttr([(.21, .39, .52)])
    mesh.CreateFaceVertexCountsAttr(counts)
    mesh.CreateFaceVertexIndicesAttr(indices)
    mesh.CreateExtentAttr([(-1, -.1, -1), (1, 2, 1)])
    return mesh.CreatePointsAttr()


def bake(args):
    if args.out.exists():
        raise ValueError("Choose a new output file")
    hou.setFps(30)
    g=hou.node("/obj").createNode("geo")
    electra=g.createNode("testgeometry_electra::2.0")
    info={}
    if args.rest:
        source(g,args.rest,"Rest",1,info)
    stage=Usd.Stage.CreateInMemory()
    stage.SetTimeCodesPerSecond(24)
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y)
    for role,path in (("Idle",args.idle),("Walk",args.walk),("Run",args.run)):
        if role=="Run" and not path:
            continue
        walk=role!="Idle"
        samples=24 if walk else 36
        poses=source(g,path,role,samples,info) if path else None
        if not poses:
            info[role]=dict(source="procedural")
        mesh=UsdGeom.Mesh.Define(stage,"/"+role)
        counts, indices, cycle = mesh_cycle(electra, walk, poses)
        duration=24 if walk else 72
        points=body(mesh, counts, indices)
        # Repeated samples are deduplicated in the USDC crate.
        for i in range(-samples, samples*(1+math.ceil(24*args.seconds/duration))+1):
            points.Set(cycle[i%samples],i*duration/samples)
        print(role,info[role],len(cycle),len(cycle[0]))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if not stage.GetRootLayer().Export(str(args.out.resolve())):
        raise RuntimeError("Could not export library")
    args.out.with_suffix(".json").write_text(json.dumps(info,indent=2))
    print(args.out)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--seconds",type=int,default=100)
    for role in ("walk","idle","run","rest"):
        parser.add_argument("--"+role,type=Path)
    bake(parser.parse_args())
