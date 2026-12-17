"""H22 hython tests/validate_midtown.py [scene.hip] [review.usdc]"""
import os,sys,time
from pathlib import Path
import numpy as np
import hou
from pxr import Usd,UsdGeom,UsdRender,UsdLux,UsdUtils,Gf,Sdf,Vt
root=Path(__file__).resolve().parents[1]
scene=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'h22/Manhattan/Live/metropolaris_manhattan_live_v004.hip'
version=os.getenv('METROPOLARIS_CITY_VERSION', '1.60')
city_type=f'metropolaris::city::{version}'
hou.hda.installFile(str(root/'otls'/f'metropolaris_city_{version}.hda'),change_oplibraries_file=False,force_use_assets=True)
hou.hipFile.load(scene.as_posix(),suppress_save_prompt=True)
n=hou.node('/stage/Metropolaris')
if version != '1.46' and n.type().name() != city_type:
    n=n.changeNodeType(city_type, keep_network_contents=False)
walk=n.node('sidewalks')
assert n.type().name()==city_type and walk and not hou.node('/stage/Midtown_Paving')
out=hou.node('/stage/karmarendersettings') or hou.node('/stage/harbor_water')
start=time.monotonic()
s=out.stage()
print('open',time.monotonic()-start,[(a.name(),a.errors(),a.warnings()) for a in (n,walk,out)])
assert s and not any(a.errors() for a in (n,walk,out))
base='/World/City/'
c=s.GetPrimAtPath('/World/City')
print('city',[(k,c.GetCustomDataByKey('metropolaris:'+k)) for k in ('traffic','crowds','buildings','timing')])
for k in ('Merged/Vehicles','Crowds/Pedestrians','Merged/Paint_proxy','Traffic/Lamps','SidewalkKit/Modules','Merged/Massing'):
    pi=UsdGeom.PointInstancer.Get(s,base+k)
    assert pi and pi.ComputeVisibility(1)!='invisible',k
    a=pi.GetPositionsAttr()
    p=np.asarray(a.Get(1))
    close=np.linalg.norm(p[:,[0,2]]-[94,-2],axis=1)<55
    print(k,len(p),'near',int(close.sum()),'samples',a.GetNumTimeSamples())
    if k in ('Merged/Vehicles','Crowds/Pedestrians'):
        assert close.any() and a.Get(1)!=a.Get(97)
        print('moving nearby',int(((np.linalg.norm(np.asarray(a.Get(97))-p,axis=1)>.1)&close).sum()))
    if k=='Traffic/Lamps':
        assert pi.GetProtoIndicesAttr().Get(1)!=pi.GetProtoIndicesAttr().Get(190)
    if k=='Merged/Paint_proxy':
        assert close.any() and pi.ComputePurpose()=='proxy'
assert s.GetPrimAtPath('/World/Cameras/Fifth_34th')
for name,purpose in [('Proxy','proxy'),('Stonework','render')]:
    m=UsdGeom.Mesh.Get(s,base+'SidewalkKit/'+name)
    print(name,len(m.GetFaceVertexCountsAttr().Get()))
    assert m.ComputePurpose()==purpose and len(m.GetPointsAttr().Get())>1000
gen=n.node('generate')
before=gen.cookCount(),walk.cookCount()
start=time.monotonic()
for f in (4,19,48,97,165,240):
    hou.setFrame(f)
    s=out.stage()
    assert s.GetPrimAtPath(base+'Crowds/Pedestrians').GetAttribute('positions').Get(f)
print('scrub',time.monotonic()-start,before,(gen.cookCount(),walk.cookCount()))
assert (gen.cookCount(),walk.cookCount())==before
if len(sys.argv)>2:
    # Keep the local neighborhood for a small Karma test frame.
    layer=UsdUtils.FlattenLayerStack(s)
    shot=Usd.Stage.Open(layer)
    for p in shot.Traverse():
        if p.IsA(UsdGeom.PointInstancer) and '/Prototypes/' not in str(p.GetPath()):
            pi=UsdGeom.PointInstancer(p)
            points=pi.GetPositionsAttr().Get(97)
            if not points: continue
            ids=pi.GetIdsAttr().Get(97) or range(len(points))
            hidden=set(pi.GetInvisibleIdsAttr().Get(97) or [])
            hidden.update(i for i,q in zip(ids,points) if (q[0]-94)**2+(q[2]+2)**2>145**2)
            pi.GetInvisibleIdsAttr().Set(list(hidden),97)
    settings=UsdRender.Settings.Define(shot,'/ReviewSettings')
    settings.CreateCameraRel().SetTargets(['/World/Cameras/Fifth_34th'])
    settings.CreateResolutionAttr(Gf.Vec2i(800,450))
    settings.CreateIncludedPurposesAttr(['default','render'])
    settings.GetPrim().CreateAttribute('karma:global:pathtracedsamples',Sdf.ValueTypeNames.Int).Set(6)
    layer.Export(str(Path(sys.argv[2]).resolve()))
print('OK Midtown')
