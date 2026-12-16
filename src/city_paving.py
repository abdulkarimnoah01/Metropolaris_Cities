"""Metropolaris Solaris sidewalk replacement. Embedded in a downstream Python LOP."""
import hou
import zipfile
import hashlib
import json
import math
import subprocess
import numpy as np
from pxr import Gf, UsdGeom, UsdShade, Sdf, Vt


def paving(stage, path, module, plan, lop, key):
    types = Sdf.ValueTypeNames
    looks = {}

    def material(name, color, metal=0., texture=False):
        base = path + '/Looks/' + name
        mat = UsdShade.Material.Define(stage,base)
        looks[name] = mat
        shader = UsdShade.Shader.Define(stage,base+'/Surface')
        shader.CreateIdAttr('ND_standard_surface_surfaceshader')
        shader.CreateInput('base',types.Float).Set(1.)
        shader.CreateInput('metalness',types.Float).Set(metal)
        shader.CreateInput('specular_roughness',types.Float).Set(.68)
        albedo = shader.CreateInput('base_color',types.Color3f)
        albedo.Set(Gf.Vec3f(*color))
        if texture:
            graph = module._MX(stage,base)
            uv = graph.n('ND_texcoord_vector2',types.Float2)
            # Vary the slab tone and scale of the procedural aggregate in metre UVs.
            tint = graph.n('ND_geompropvalue_float',types.Float,geomprop='shade')
            x,y = graph.split(uv,2)
            pos = graph.n('ND_combine3_vector3',types.Float3,in1=x,in2=y,in3=.32)
            grain = graph.n('ND_fractal3d_float',types.Float,position=pos,octaves=module._K(5,types.Int))
            value = graph.mul(tint,graph.add(.28,graph.mul(.12,grain)))
            rgb = graph.n('ND_multiply_color3FA',types.Color3f,in1=module._K(Gf.Vec3f(1.,.95,.88),types.Color3f),in2=value)
            albedo.ConnectToSource(rgb.sh.ConnectableAPI(),rgb.name)
        mat.CreateSurfaceOutput('mtlx').ConnectToSource(shader.ConnectableAPI(),'out')

    material('Stone',(.38,.35,.32),texture=True)
    material('Joint',(.055,.042,.034))
    material('Iron',(.105,.098,.091),.36)
    material('Steel',(.215,.207,.196),.55)
    material('Recess',(.014,.012,.01))

    def bind(prim, name):
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(looks[name])

    # Cache the render subtree across non-road edits. Keep large buffers out of proxy purpose.
    mesh_path = path+'/Stonework'
    if not plan['flags'] and not len(plan['rectangles']):
        return bind
    cached = lop.cachedUserData('stonework')
    layer = stage.GetEditTarget().GetLayer()
    if cached and cached[:2] == (key,mesh_path):
        Sdf.CreatePrimInLayer(layer,mesh_path)
        Sdf.CopySpec(cached[2],mesh_path,layer,mesh_path)
        return bind
    def inset(points, distance):
        # Intersection of adjacent offset edges with a bounded miter at acute angles.
        normals = []
        for a,b in zip(points[-1:]+points[:-1],points):
            length = max(math.dist(a,b),1e-8)
            normals.append(((a[1]-b[1])/length,(b[0]-a[0])/length))
        result = []
        for (x,z),a,b in zip(points,normals,normals[1:]+normals[:1]):
            scale = distance/max(.45,1+a[0]*b[0]+a[1]*b[1])
            result.append((x+(a[0]+b[0])*scale,z+(a[1]+b[1])*scale))
        return result

    def emit(dest, blocks, rects):
        points, counts, indices, uvs, shades = [], [], [], [], []

        def face(vertices,brightness,offset):
            indices.extend(range(len(points),len(points)+len(vertices)))
            counts.append(len(vertices))
            points.extend(vertices)
            shades.append(brightness)
            vertical = max(p[1] for p in vertices)-min(p[1] for p in vertices) > .018
            for x,y,z in vertices:
                if vertical:
                    run = math.hypot(x-vertices[0][0],z-vertices[0][2])
                    uvs.append((run/2.1+offset,y/1.5+offset*.7))
                else:
                    uvs.append((x/3.8+offset,-z/3.8+offset*.7))

        quads = []
        def block(ring,top,base,bevel,brightness):
            if len(ring) == 4:
                quads.append((ring,top,base,bevel,brightness))
                return
            x,z = ring[0]
            seed = math.sin(123.4*x+531.7*z)*4712.7 % 1
            brightness *= .906+.19*seed
            inner = inset(ring,bevel)
            cap = [(x,top,z) for x,z in inner]
            if len(cap) == 4:
                face(cap[::-1],brightness,seed)
            else:
                for tri in module._earclip(inner):
                    face([cap[k] for k in reversed(tri)],brightness,seed)
            lip = [(x,top-bevel,z) for x,z in ring]
            for i,a in enumerate(lip):
                b = lip[i-1]
                face([a,b,cap[i-1],cap[i]],brightness*1.18,seed)
                face([b,a,(a[0],base,a[2]),(b[0],base,b[2])],brightness*1.04,seed)

        for args in blocks:
            block(*args)
        # Rectangular slabs and curb segments share the same indexed bevel topology.
        # Reuse 12 vertices per block, compute cap offsets and normals in bulk.
        pos = np.asarray(points,np.float32).reshape(-1,3)
        uv = np.asarray(uvs,np.float32).reshape(-1,2)
        idx = np.asarray(indices,np.int32)
        sizes = np.asarray(counts,np.int32)
        shade = np.asarray(shades,np.float32)
        if quads or len(rects):
            rings,top,base,bevel,brightness = zip(*quads) if quads else ((),)*5
            q = np.concatenate((np.asarray(rings).reshape(-1,4,2),rects))
            top,base,bevel,brightness = [np.concatenate((values,np.full(len(rects),value)))
                                        for values,value in ((top,.2),(base,.18),(bevel,.006),(brightness,1.35))]
            offset = np.sin(q[:,0,0]*123.4+q[:,0,1]*531.7)*4712.7 % 1
            brightness = np.asarray(brightness)*(.906+.19*offset)
            n = q-np.roll(q,1,axis=1)
            n = n[:,:,[1,0]]*[-1,1]/np.maximum(1e-8,np.linalg.norm(n,axis=2,keepdims=True))
            m = np.roll(n,-1,axis=1)
            inner = q+(n+m)*np.asarray(bevel)[:,None,None]/np.maximum(.45,1+(n*m).sum(2,keepdims=True))
            verts = np.empty((len(q),12,3),np.float32)
            verts[:,:,[0,2]] = np.concatenate([inner,q,q],axis=1)
            verts[:,:4,1] = np.asarray(top)[:,None]
            verts[:,4:8,1] = (np.asarray(top)-bevel)[:,None]
            verts[:,8:,1] = np.asarray(base)[:,None]
            tex = verts[:,:,[0,2]]/[3.8,-3.8]+offset[:,None,None]*[1,.7]
            tex[:,8:,1] -= .08
            faces = [[3,2,1,0]]
            for i in range(4):
                j = (i-1)%4
                faces.extend([[i+4,j+4,j,i],[j+4,i+4,i+8,j+8]])
            ids = np.arange(len(q),dtype=np.int32)[:,None]*12+len(pos)
            idx = np.concatenate([idx,(ids+np.asarray(faces,np.int32).ravel()).ravel()])
            sizes = np.concatenate([sizes,np.full(9*len(q),4,np.int32)])
            pos = np.concatenate([pos,verts.reshape(-1,3)])
            uv = np.concatenate([uv,tex.reshape(-1,2).astype(np.float32)])
            shade = np.concatenate([shade,(brightness[:,None]*([1.]+[1.18,1.04]*4)).ravel().astype(np.float32)])
        prim = module._mesh(stage,dest,pos,sizes,idx,True)
        mesh = UsdGeom.Mesh(prim)
        mesh.CreatePurposeAttr('render')
        first = np.cumsum(sizes)-sizes
        starts = pos[idx[first]]
        normals = np.cross(pos[idx[first+1]]-starts,pos[idx[first+2]]-starts)
        normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
        mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals))
        mesh.SetNormalsInterpolation('uniform')
        pv = UsdGeom.PrimvarsAPI(prim)
        pv.CreatePrimvar('st',types.TexCoord2fArray,'vertex').Set(Vt.Vec2fArray.FromNumpy(uv))
        pv.CreatePrimvar('shade',types.FloatArray,'uniform').Set(Vt.FloatArray.FromNumpy(shade))
        bind(prim,'Stone')

    # Bound NumPy working sets and give render delegates spatially cullable meshes.
    rects = plan['rectangles']
    tiled = len(rects) + len(plan['flags']) > 90000
    parts, regular = {}, {}
    def group(tile):
        cell = tuple(math.floor(v/200) for v in tile[0]) if tiled else (0,0)
        return parts.setdefault(cell, [])

    for tile in plan['flags']:
        group(tile).append((tile,.2,.18,.006,1.35))
    bounds = plan.get('bounds')
    for ring in plan['curbs']:
        # CCW road faces have sidewalk on their right, including reversed island rings.
        outer = inset(ring[:-1],-plan['depth'])
        for i,(a,b) in enumerate(zip(ring,ring[1:])):
            length = math.dist(a,b)
            if length < .01:
                continue
            count = max(1,round(length/.98))
            def along(a,b,s):
                return (a[0]+(b[0]-a[0])*s,a[1]+(b[1]-a[1])*s)
            for j in range(count):
                start = (j+.005*count/length)/count
                end = (j+1-.005*count/length)/count
                c,d = outer[i],outer[(i+1)%len(outer)]
                if bounds:
                    x,z = along(a,b,(start+end)/2)
                    if not (bounds[0] <= x <= bounds[2] and bounds[1] <= z <= bounds[3]):
                        continue
                tile = [along(a,b,end),along(a,b,start),along(c,d,start),along(c,d,end)]
                group(tile).append((tile,.204,.048,min(.013,length*.09),1.29))
    if tiled:
        UsdGeom.Xform.Define(stage,mesh_path).CreatePurposeAttr('render')
        if len(rects):
            cells = np.floor(rects[:,0,:]/200).astype(np.int64)
            order = np.lexsort((cells[:,1],cells[:,0]))
            changes = np.any(np.diff(cells[order],axis=0), axis=1)
            for ids in np.split(order, np.flatnonzero(changes)+1):
                regular[tuple(cells[ids[0]])] = ids
        for cell in sorted(set(parts) | set(regular)):
            name = ('S_%d_%d' % cell).replace('-', 'm')
            emit(mesh_path+'/'+name, parts.pop(cell, ()), rects[regular[cell]] if cell in regular else rects[:0])
    else:
        emit(mesh_path, parts.get((0,0), ()), rects)
    snapshot = Sdf.Layer.CreateAnonymous('stonework.usdc')
    Sdf.CreatePrimInLayer(snapshot,mesh_path)
    Sdf.CopySpec(layer,mesh_path,snapshot,mesh_path)
    lop.setCachedUserData('stonework',(key,mesh_path,snapshot))
    return bind


def hardware(stage,root,module,kind,bind):
    def boxes(name,parts,look):
        prim = module._mesh(stage,root+'/'+name,*module._prism(parts))
        bind(prim,look)

    if kind == 'Median':
        boxes('Block',[(-.497,.497,0,.21,-.96,.96),(-.48,.48,.21,.23,-.91,.91)],'Joint')
    elif kind == 'Tactile':
        boxes('Plate',[(-.585,.585,0,.009,-.265,.265)],'Iron')
        points,counts,indices = [],[],[]
        for i in range(17):
            for j in range(7):
                x,z = (i-8)*.068,(j-3)*.068
                start = len(points)
                for radius,y in ((.017,.009),(.011,.016)):
                    for k in range(8):
                        angle = k*math.pi/4
                        points.append((x+radius*math.cos(angle),y,z+radius*math.sin(angle)))
                for k in range(8):
                    a,b = start+k,start+(k+1)%8
                    indices.extend([a,a+8,b+8,b])
                    counts.append(4)
                indices.extend(range(start+15,start+7,-1))
                counts.append(8)
        bind(module._mesh(stage,root+'/Studs',points,counts,indices),'Steel')
    elif kind == 'Base':
        boxes('Shoe',[(-.165,.165,0,.037,-.165,.165)],'Iron')
        boxes('Bolts',[(x-.017,x+.017,.037,.062,z-.017,z+.017)
                       for x in (-.12,.12) for z in (-.12,.12)],'Steel')
    else:
        boxes('Frame',[(-.34,.34,0,.005,-.25,.25)],'Iron')
        boxes('Inset',[(-.318,.318,.005,.007,-.228,.228)],'Recess')
        if kind == 'Grate':
            boxes('Bars',[(x,x+.022,.007,.012,-.22,.22) for x in np.linspace(-.31,.29,15)]
                  + [(-.31,.31,.007,.012,-.018,.018)],'Iron')
        else:
            boxes('Lid',[(-.305,.305,.007,.01,-.212,.212)],'Steel')
            boxes('Slots',[(x-.046,x+.046,.01,.012,z-.012,z+.012)
                           for x in (-.23,.23) for z in (-.155,.155)],'Recess')


def layout(city, request):
    output = city.hdaModule().plan_worker(city, "PavingPlanner.py", request)
    header, data = output.split(b'\n', 1)
    result = json.loads(header)
    result['rectangles'] = np.frombuffer(data, '<f8').reshape(-1,4,2)
    return result


def cook(lop):
    city = lop.parent()
    mode = city.parm('paving_mode').evalAsString()
    root = city.evalParm('city_root').rstrip('/')
    width = city.evalParm('sidewalk')
    if mode == 'basic' or width <= 0 or not city.evalParm('lay_roads') or city.evalParm('terrain_relief') > 0:
        for slot in ('sidewalk_plan','stonework'):
            if lop.cachedUserData(slot) is not None:
                lop.destroyCachedUserData(slot)
        return
    stage = lop.editableStage()
    roads, originals, details, signals = [], [], [], []
    bounds = None
    imported = bool(city.evalParm("gis_file"))
    tiles = stage.GetPrimAtPath(root+'/Tiles')
    if not tiles:
        return
    if mode == 'auto' and not imported:
        extents = []
        for tile in tiles.GetChildren():
            transport = tile.GetChild('Transport')
            walks = transport and transport.GetChild('Sidewalks')
            if walks:
                extents.append(np.asarray(UsdGeom.Mesh(walks).GetExtentAttr().Get())[:,[0,2]])
        if not extents:
            return
        coords = np.concatenate(extents)
        if np.ptp(coords,axis=0).max() > 1050:
            x,z = ((coords.min(0)+coords.max(0))*.5).tolist()
            bounds = [x-300,z-300,x+300,z+300]
    elif mode == 'focus':
        x, z = city.evalParm('paving_x'), city.evalParm('paving_z')
        w, h = max(10.,city.evalParm('paving_width')/2), max(10.,city.evalParm('paving_depth')/2)
        bounds = [x-w,z-h,x+w,z+h]
    def outside(points, pad):
        return not imported and bounds and (points[:,0].max()<bounds[0]-pad or points[:,2].max()<bounds[1]-pad or
                           points[:,0].min()>bounds[2]+pad or points[:,2].min()>bounds[3]+pad)
    for tile in tiles.GetChildren():
        transport = tile.GetChild('Transport')
        if not transport:
            continue
        walks = transport.GetChild('Sidewalks')
        if walks and not outside(np.asarray(UsdGeom.Mesh(walks).GetExtentAttr().Get()),0):
            originals.append(walks)
        if transport.GetChild('Details'):
            details.append(transport.GetChild('Details'))
        dressing = tile.GetChild('Dressing')
        if dressing and dressing.GetChild('Signals'):
            signals.append(dressing.GetChild('Signals'))
        streets = transport.GetChild('Streets')
        if not streets:
            continue
        for street in streets.GetChildren():
            if street.GetCustomDataByKey('metropolaris:kind') != 'road':
                continue
            points = np.asarray(UsdGeom.Mesh(street).GetPointsAttr().Get())
            if len(points) >= 4 and not outside(points,16):
                if np.ptp(points[:,1]) > .01:
                    return
                roads.append(points[:,[0,2]].reshape(2,-1,2).round(4).tolist())
    # A large OSM download publishes the distant ground roads as batched quads.
    # Use the actual edges, so junctions spanning the detail boundary share one curb.
    far = stage.GetPrimAtPath(root+'/Far') if imported else None
    if far:
        for tile in far.GetChildren():
            mesh = UsdGeom.Mesh.Get(stage, tile.GetPath().AppendChild('Roads'))
            if not mesh:
                continue
            pts = np.asarray(mesh.GetPointsAttr().Get())[:,[0,2]]
            idx = np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,4)
            roads.extend(pts[idx[:,[0,1,3,2]]].reshape(-1,2,2,2).round(4).tolist())
    if not roads or (not originals and not imported):
        return
    raw = stage.GetPrimAtPath(root).GetAttribute("metropolaris:roadExclusion").Get()
    request = dict(roads=sorted(roads),width=width,bounds=bounds,imported=imported)
    if raw:
        request["exclusion"] = json.loads(raw)
    request = json.dumps(request).encode()
    key = hashlib.sha256(request).hexdigest()
    module = city.hdaModule()
    saved = lop.cachedUserData('sidewalk_plan')
    # One shared entry also covers a second City with the same street layout.
    shared = getattr(module, '_last_paving', None)
    if shared and shared[0] == key and shared[1] == root:
        lop.setCachedUserData('sidewalk_plan',shared[2])
        lop.setCachedUserData('stonework',shared[3])
        saved = shared[2]
    if saved and saved[0] == key:
        plan = saved[1]
    else:
        try:
            plan = layout(city, request)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, zipfile.BadZipFile) as exc:
            raise hou.NodeWarning("Using basic sidewalks. Paving planner failed: " + str(exc))
        lop.setCachedUserData('sidewalk_plan',(key,plan))
    if not plan['proxy'] or (not plan['surface'] and not plan['surround']):
        return
    path = root+'/SidewalkKit'

    def slab(name, triangles, height, purpose):
        points, counts, indices = [], [], []
        for tri in triangles:
            indices.extend(range(len(points),len(points)+3))
            counts.append(3)
            points.extend((x,height,z) for x,z in reversed(tri))
        edges = plan['proxy_edges'] if purpose == 'proxy' else plan['edges']
        if name == 'Surround':
            edges = plan['surround_edges']
        for ring in ([] if name == 'Apron' else edges):
            for a,b in zip(ring,ring[1:]):
                indices.extend(range(len(points),len(points)+4))
                counts.append(4)
                points.extend([(a[0],height,a[1]),(b[0],height,b[1]),(b[0],0,b[1]),(a[0],0,a[1])])
        prim = module._mesh(stage,path+'/'+name,points,counts,indices)
        mesh = UsdGeom.Mesh(prim)
        mesh.CreatePurposeAttr(purpose)
        mesh.CreateDisplayColorAttr([(.45,.43,.4)])
        if name == 'Apron':
            mesh.CreateDisplayColorAttr().Set([(.055,.055,.06)])
            road = stage.GetPrimAtPath(root+'/Looks/road')
            if road:
                UsdShade.MaterialBindingAPI.Apply(prim).Bind(UsdShade.Material(road))
            coords = np.asarray([(x,-z) for x,y,z in points],np.float32)
            UsdGeom.PrimvarsAPI(prim).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,
                'vertex').Set(Vt.Vec2fArray.FromNumpy(coords))
            for key, value in [('mk_lane',(3.25,0.,0.)), ('mk_f',(0.,0.,0.))]:
                UsdGeom.PrimvarsAPI(prim).CreatePrimvar(key,Sdf.ValueTypeNames.Float3,'constant').Set(Gf.Vec3f(*value))
        elif name == 'Surround':
            bind(prim,'Stone')
            pv = UsdGeom.PrimvarsAPI(prim)
            coords = np.asarray(points,np.float32)[:,[0,2]]/[3.8,-3.8]
            pv.CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,'vertex').Set(
                Vt.Vec2fArray.FromNumpy(coords.astype(np.float32)))
            pv.CreatePrimvar('shade',Sdf.ValueTypeNames.Float,'constant').Set(1.35)
        elif purpose == 'render':
            bind(prim,'Joint')

    if bounds:
        plan['bounds'] = bounds
    bind = paving(stage,path,module,plan,lop,key)
    module._last_paving = (key,root,lop.cachedUserData('sidewalk_plan'),lop.cachedUserData('stonework'))
    if plan['apron']:
        slab('Apron',plan['apron'],.059,'default')
    slab('Proxy',plan['proxy'],.2,'proxy')
    if plan['surface']:
        slab('Paving',plan['surface'],.18,'render')
    if plan['surround']:
        slab('Surround',plan['surround'],.2,'render')
    for prim in originals:
        if bounds and not imported:
            # Keep the distant ribbon quads. Split boundary faces along the
            # four sides to avoid gaps or overlapping coplanar surfaces.
            mesh = UsdGeom.Mesh(prim)
            vertices = np.asarray(mesh.GetPointsAttr().Get())
            quads = np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,4)
            points, counts = [], []
            for quad in quads:
                poly = vertices[quad].tolist()
                for axis,cut,sign in ((0,bounds[0],1),(0,bounds[2],-1),(2,bounds[1],1),(2,bounds[3],-1)):
                    if len(poly)<3:
                        break
                    keep, rest = [], []
                    for a,b in zip(poly[-1:]+poly[:-1],poly):
                        da,db = (a[axis]-cut)*sign,(b[axis]-cut)*sign
                        if (da<0)!=(db<0):
                            c = [x+(y-x)*da/(da-db) for x,y in zip(a,b)]
                            rest.append(c)
                            keep.append(c)
                        (rest if db<0 else keep).append(b)
                    if len(rest)>=3:
                        points.extend(rest)
                        counts.append(len(rest))
                    poly = keep
            if points:
                module._mesh(stage,str(prim.GetPath()),points,counts,list(range(len(points))))
                continue
        UsdGeom.Imageable(prim).MakeInvisible()
    pi = UsdGeom.PointInstancer.Define(stage,path+'/Modules')
    pi.CreatePurposeAttr('render')
    prototypes, ids, positions, scales, rotations = {}, [], [], [], []

    def place(code, part, position, scale, rotation):
        key = (code,part)
        if key not in prototypes:
            proto = UsdGeom.Xform.Define(stage,path+'/Modules/Prototypes/'+code+'_'+str(part)).GetPrim()
            hardware(stage,str(proto.GetPath()),module,code,bind)
            prototypes[key] = len(prototypes)
            pi.CreatePrototypesRel().AddTarget(proto.GetPath())
        ids.append(prototypes[key])
        positions.append(position)
        scales.append(scale)
        rotations.append(rotation)

    hardware_on = city.evalParm('lay_roaddetail')
    for code,part,(x,z),(dx,dz),sx,sz in plan['pieces']:
        if code != 'Median' and not hardware_on:
            continue
        angle = -.5*math.atan2(dz,dx)
        y = .06 if code == 'Median' else .2
        place(code,part,(x,y,z),(sx,1.,sz),Gf.Quath(math.cos(angle),0,math.sin(angle),0))
    def inside(p):
        return not bounds or (bounds[0] <= p[0] <= bounds[2] and bounds[1] <= p[2] <= bounds[3])
    for signal in signals:
        for pos in UsdGeom.PointInstancer(signal).GetPositionsAttr().Get() or []:
            if inside(pos):
                place('Base',0,pos,(1,1,1),Gf.Quath(1))
    for prim in details:
        old = UsdGeom.PointInstancer(prim)
        targets = old.GetPrototypesRel().GetTargets()
        positions_old = old.GetPositionsAttr().Get()
        hidden = set(old.GetInvisibleIdsAttr().Get() or [])
        original_ids = old.GetIdsAttr().Get()
        for i,idx in enumerate(old.GetProtoIndicesAttr().Get()):
            if targets[idx].name == 'tactile' and inside(positions_old[i]):
                hidden.add(original_ids[i] if original_ids else i)
        if hidden:
            old.CreateInvisibleIdsAttr().Set(sorted(hidden))
    if not ids:
        stage.RemovePrim(path+'/Modules')
        return
    pi.CreateProtoIndicesAttr(ids)
    pi.CreatePositionsAttr(positions)
    pi.CreateScalesAttr(scales)
    pi.CreateOrientationsAttr(rotations)
    pi.GetPrim().SetCustomDataByKey('moduleCount',len(ids))


cook(hou.pwd())
