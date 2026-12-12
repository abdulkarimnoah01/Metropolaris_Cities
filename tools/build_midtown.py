"""H22 hython build_midtown.py PYTHON_WITH_SHAPELY [--source=scene.hip] [--out=new.hip] [--library=...] [--planner=...]"""
import base64,json,sys,zlib,time
from pathlib import Path
import hou
from pxr import UsdGeom
import numpy as np
root=Path(__file__).resolve().parents[1]
args=dict(a[2:].split('=',1) for a in sys.argv[2:])
out=Path(args.get('out',root/'demos/metropolaris_manhattan_live_v002.hip')).resolve()
if out.exists():
    raise SystemExit('Choose an unused output name')
hou.setUpdateMode(hou.updateMode.Manual)
hou.hda.installFile((root/'otls/metropolaris_city_1.43.hda').as_posix(),change_oplibraries_file=False,force_use_assets=True)
if 'source' in args:
    hou.hipFile.load(str(Path(args['source']).resolve()))
    city=hou.node('/stage/Metropolaris')
    water=city.outputs()[0]
    final=hou.node('/stage/karmarendersettings')
else:
    hou.hipFile.clear(suppress_save_prompt=True)
    hou.hipFile.setName(out.as_posix())
    net=hou.node('/stage')
    city=net.createNode('metropolaris::city::1.43','Metropolaris')
    city.setParms(dict(plan_source='none',gis_file='$HIP/../fixtures/manhattan.geojson',zone_mode='painted',
        region='generic',lot_frontage=42,lot_depth=55,max_height=300,min_height=12,
        library_max_tris=2000000,library_detail='full',tags_on=0,zone_tint=0,lib_fill=1,
        lot_cover=1,parcel_fill=1,park_density=20,library_csv='$HIP/../buildings/manhattan',library_kits='',
        tile_size=500,lod_dir='$HIP/cache/lod',lay_water=0,look='day'))
    city.parmTuple('zone_cell').set((60,60))
    final=water=city.createOutputNode('cube','harbor_water')
    water.setParms(dict(primpath='/World/Harbor/Water',size=1,ty=-1.1,sx=60000,sy=1,sz=60000))
    water.parm('xn__primvarsdisplayColor_control_qmb').set('set')
    water.parmTuple('xn__primvarsdisplayColor_p8a').set((.07,.18,.25))
hou.setFps(24)
hou.playbar.setFrameRange(1,240)
hou.playbar.setPlaybackRange(1,240)
hou.setFrame(1)
prev=city.inputs()[0] if city.inputs() else None
shots=[('Fifth_34th',(73,28,-13.2),(95,1,-1),15),('Crosswalk',(80,2.05,1),(100,1,-5),20)]
if not prev:
    shots.insert(0,('Midtown_Aerial',(-1030,620,520),(0,140,0),30))
for name,eye,target,focal in shots:
    cam=city.parent().createNode('camera','cam_'+name)
    cam.setParms(dict(primpath='/World/Cameras/'+name,lookatenable=1,focalLength=focal,clippingRange2=60000))
    cam.parmTuple('t').set(eye)
    cam.parmTuple('lookatposition').set(target)
    if prev: cam.setInput(0,prev)
    cam.moveToGoodPosition()
    prev=cam
city.setInput(0,prev)
city.setParms(dict(lod_camera='/World/Cameras/Fifth_34th',lod_scale=.62,cam_on=1,cam_prim='/World/Cameras/Fifth_34th',
    cam_frustum=0,cam_behind='keep',lod_on=1,lod_by='screen',lod_s1=2,lod_s2=.65,lod_s3=.075,
    lodg_on=1,lodg_1=25,lodg_2=12,lodg_proxy='boxes',view_proxy='boxes',merge_on=1,
    lay_roads=1,view_paint=1,lay_roaddetail=1,lay_vehicles=1,lay_utilities=1,lay_people=0,
    road_damage=.56,road_tracks=.72,road_wet=.24,road_wear=.38,dens_vehicles=1.52,
    traffic_mode='standard',traffic_phase=7,traffic_start=1,traffic_end=240,traffic_stride=3,traffic_speed=29,
    crowd_mode='intelligent',crowd_count=920,crowd_hour=8.5,crowd_stride=3,crowd_graph=0,
    crowd_zones='[[0,0,50000,0],[94,-2,335,1],[94,-2,135,4],[94,-2,55,9]]',
    crowd_library=args.get('library',''),traffic_cache='$HIP/cache/midtown',crowd_cache='$HIP/cache/midtown'))
walk=city.createOutputNode('pythonscript','Midtown_Paving')
water.setInput(0,walk)
group=walk.parmTemplateGroup()
for key,label,value in [('planner','Sidewalk Planner','$HIP/../src/paving_plan.py'),('interpreter','Python with Shapely 2.1','')]:
    group.append(hou.StringParmTemplate(key,label,1,default_value=(value,),string_type=hou.stringParmType.FileReference))
walk.setParmTemplateGroup(group)
walk.setUserData('focus_bounds','[-85,-170,275,170]')
walk.parm('planner').set(args.get('planner',str(root/'src/paving_plan.py')))
walk.parm('interpreter').set(sys.argv[1])
walk.parm('python').set((root/'src/sidewalk_lop.py').read_text(encoding='utf8'))
walk.moveToGoodPosition()
# Both cameras are static. Evaluating $FF would rebuild LOD and paving on every scrub.
city.parm('cam_frame').deleteAllKeyframes()
city.parm('cam_frame').set(1)
# A dedicated shot branch leaves any custom atmospheric and compositing
# networks in the source scene available for alternate shots.
harbor = city.parent().node('harbor_water')
harbor.setInput(0,walk)
light=harbor.createOutputNode('pythonscript','Midtown_Daylight')
light.parm('python').set("""import hou
from pxr import UsdLux,UsdGeom,Gf,UsdRender
s=hou.pwd().editableStage()
sun=UsdLux.DistantLight.Get(s,'/World/Lights/Sun')
if sun:
    sun.GetIntensityAttr().Set(1.45)
    UsdGeom.Xformable(sun).MakeMatrixXform().Set(Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),-86)))
UsdLux.DomeLight.Define(s,'/World/Lights/MidtownFill').CreateIntensityAttr(1.75)
UsdRender.Settings.Define(s,'/World/Render/Settings').CreateCameraRel().SetTargets(['/World/Cameras/Fifth_34th'])
""")
if 'source' not in args:
    final=light.createOutputNode('karmarenderproperties','karmarendersettings')
else:
    # Keep the original harbor and its lighting chain intact.
    harbor.setInput(0,water)
    shot_water=hou.copyNodesTo((harbor,),city.parent())[0]
    shot_water.setName('Midtown_Water',unique_name=True)
    shot_water.setInput(0,walk)
    light.setInput(0,shot_water)
    final.setInput(0,light)
final.parm('camera').set('/World/Cameras/Fifth_34th')
light.moveToGoodPosition()
if 'source' not in args: city.parent().layoutChildren()
city.setSelected(True,clear_all_selected=True)
final.setDisplayFlag(True)
start=time.monotonic()
hou.setUpdateMode(hou.updateMode.AutoUpdate)
stage=city.stage()
print('City',time.monotonic()-start,city.errors(),city.warnings())
assert stage and not city.errors()
base='/World/City'
c=stage.GetPrimAtPath(base)
print([c.GetCustomDataByKey('metropolaris:'+k) for k in ('buildings','traffic','crowds','timing')])
for name in ('Merged/Vehicles','Crowds/Pedestrians','Traffic/Lamps','Merged/Paint_proxy'):
    p=stage.GetPrimAtPath(base+'/'+name)
    if not p:
        print('missing',name)
        continue
    a=p.GetAttribute('positions')
    v=np.asarray(a.Get(1))
    close=np.linalg.norm(v[:,[0,2]]-[94,-2],axis=1)<55
    print(name,len(v),int(close.sum()),'moving',int((np.linalg.norm(np.asarray(a.Get(97))-v,axis=1)>.1).sum()))
    if name in ('Merged/Vehicles','Crowds/Pedestrians'):
        assert close.any() and a.Get(1)!=a.Get(97)
print('paving')
stage=walk.stage()
print(walk.errors(),walk.warnings())
assert stage and not walk.errors() and walk.cachedUserData('sidewalk_plan')
key,plan=walk.cachedUserData('sidewalk_plan')
print('paving',len(plan['flags']),len(plan['pieces']))
walk.setUserData('layout_key',key)
walk.setUserData('layout_data',base64.b64encode(zlib.compress(json.dumps(plan).encode(),9)).decode())
for key in ('planner','interpreter'):walk.parm(key).revertToDefaults()
walk.destroyCachedUserData('sidewalk_plan')
stage=final.stage()
print('output',final.errors(),final.warnings(),walk.warnings())
assert stage and not final.errors() and stage.GetPrimAtPath(base+'/SidewalkKit/Stonework')
assert stage.GetPrimAtPath(base+'/Traffic/Lamps')
assert not out.exists()
hou.hipFile.save(out.as_posix())
print('saved',out,time.monotonic()-start)
