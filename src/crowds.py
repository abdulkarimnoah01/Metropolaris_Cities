"""Pedestrian layer. Embedded after traffic.py so signals, metres and the shot clock agree."""


def crowd_network(roads, width):
    """Use the same arc lengths as street scatter and zebra paint. Weld shared corners at centimetre precision."""
    lines = [dict(id=i, width=w, pts=p, src=src, kind="road", elevated=False) for i, w, p, src in roads]
    edges, walks = collections.defaultdict(list), []

    def link(points, signal=None):
        a, b = map(_road_key, (points[0], points[-1]))
        if a == b:
            return
        for start, end, path in ((a, b, points), (b, a, points[::-1])):
            e = TrafficLane(path, end, None, 1, 0)
            e.signal = signal
            e.crossing = signal is not None
            edges[start].append(e)
            if not e.crossing:
                walks.append(e)

    for g, _, cum, s0, s1, j0, j1 in _road_spans(lines, width):
        if s1-s0 < 4:
            continue
        start, stop = s0 - j0*width/2, s1 + j1*width/2
        steps = max(1, int((s1-s0)/5))
        samples = ([start] if j0 else []) + [s0+(s1-s0)*k/steps for k in range(steps+1)] + ([stop] if j1 else [])
        paths = [[], []]
        for s in samples:
            (x, z), (tx, tz) = _at(g["pts"], cum, s)
            i = min(len(cum)-2, max(0, bisect.bisect_right(cum, s)-1))
            y0, y1 = g["pts"][i][1], g["pts"][i+1][1]
            y = y0+(y1-y0)*(s-cum[i])/max(.001, cum[i+1]-cum[i])
            for path, sign in zip(paths, (-1, 1)):
                off = sign*(g["width"]+width)/2
                path.append((x-tz*off, y+.20, z+tx*off))
        for path in paths:
            link(path)
        for k, junction in ((0, j0), (-1, j1)):
            if junction:
                a, b = paths[0][k], paths[1][k]
                # Signal group for traffic travelling perpendicular to the pedestrian.
                group = int(abs(b[0]-a[0]) > abs(b[2]-a[2]))
                def curb(t):
                    return (a[0]+(b[0]-a[0])*t, a[1]-.13, a[2]+(b[2]-a[2])*t)
                t = width/2/(width+g["width"])
                link([a, curb(t), curb(1-t), b], group)
    return edges, walks


def crowd_conflicts(city, frames, cells):
    """Index swept car paths once per sample, including turns and stationary vehicles."""
    tiles = city.GetChild("Tiles")
    parents = [t.GetChild("Dressing") for t in tiles.GetChildren()] if tiles else []
    parents.append(city.GetChild("Merged"))
    grid = collections.defaultdict(int)
    for parent in parents:
        prim = parent.GetChild("Vehicles") if parent else None
        if not prim or not prim.IsActive() or not prim.IsA(UsdGeom.PointInstancer):
            continue
        if UsdGeom.Imageable(prim).ComputeVisibility() == "invisible":
            continue
        pi = UsdGeom.PointInstancer(prim)
        hidden = set(pi.GetInvisibleIdsAttr().Get() or ())
        ids = pi.GetIdsAttr().Get()
        mat = UsdGeom.XformCache().GetLocalToWorldTransform(prim)
        attr = pi.GetPositionsAttr()
        moving = attr.ValueMightBeTimeVarying()
        previous = None
        for i, frame in enumerate(frames if attr.ValueMightBeTimeVarying() else frames[:1]):
            points = [mat.Transform(Gf.Vec3d(q)) for j,q in enumerate(attr.Get(frame))
                      if not hidden or (ids[j] if ids else j) not in hidden]
            for a, b in zip(previous or points, points):
                # Match clearance in XYZ, so hills and overpasses stay independent.
                height = math.floor((a[1]+b[1])*.5)
                for x in range(math.floor(min(a[0], b[0])-2.5), math.ceil(max(a[0], b[0])+2.5)):
                    for z in range(math.floor(min(a[2], b[2])-2.5), math.ceil(max(a[2], b[2])+2.5)):
                        if (x,z) in cells:
                            grid[x,z,height] |= 1 << i if moving else -1
            previous = points
    return grid


def crowd_can_enter(edge, speed, seconds, phase, index, interval, conflicts, standard):
    if standard and traffic_light(edge.signal, seconds, phase) != 0:
        return False
    for k in range(math.ceil(edge.length/.45)+1):
        dist = min(edge.length, k*.45)
        (x, y, z), _ = edge.pose(dist)
        occupied = 0
        for h in range(math.floor(y)-1,math.floor(y)+2):
            occupied |= conflicts.get((math.floor(x), math.floor(z), h),0)
        if occupied:
            arrival = index + dist/speed/interval
            if occupied & (15 << max(0,math.floor(arrival)-1)):
                return False
    return True


def crowd_motion(walks, edges, count, seed, speed, hour, mode, frames, fps, phase, standard, conflicts, width, zones):
    # Shuffle slots independently of all building and street random streams.
    slots = [(e, d) for e in walks[::2] for d in range(1, int(e.length), 2)]
    sampler = random.Random("%s:crowd" % seed)
    if zones:
        def weight(slot):
            (x, _, z), _ = slot[0].pose(slot[1])
            return next((w for cx, cz, r, w in reversed(zones) if (x-cx)**2+(z-cz)**2 <= r*r), 1.)
        weighted = [(sampler.expovariate(w), i, slot) for i,slot in enumerate(slots) if (w := weight(slot)) > 0]
        slots = [slot for _,_,slot in sorted(weighted)]
    else:
        sampler.shuffle(slots)
    agents = []
    rush = 7 <= hour < 10 or 16 <= hour < 19
    for ident, (e, d) in enumerate(slots[:count]):
        rng = random.Random("%s:walker:%s" % (seed, ident))
        if rng.random() < .5:
            e, d = next(o for o in edges[e.end] if o.end == _road_key(e.points[0]) and not o.crossing), e.length-d
        agents.append(dict(edge=e, s=d, rng=rng, speed=speed*rng.uniform(.87, 1.13)*(1.08 if rush else 1),
                           dwell=rng.uniform(2, 8) if rng.random() < (.05 if rush else .25) else 0.,
                           target=None, phase=rng.randrange(4)))
    interval = (frames[1]-frames[0])/fps if len(frames)>1 else 1.
    for i, frame in enumerate(frames):
        dt = (frame-frames[max(0,i-1)])/fps
        seconds = (frame-frames[0])/fps
        positions, rotations, poses, states = [], [], [], []
        fronts = {}
        entrances = {}
        occupied = set()
        clearance = .72
        for a in agents:
            if a["s"] < clearance:
                occupied.add(_road_key(a["edge"].points[0]))
            entrances[a["edge"]] = min(entrances.get(a["edge"], float("inf")), a["s"])
        # Front to back per directed edge. Keep a queue behind a pedestrian waiting at the curb.
        for a in sorted(agents, key=lambda a:-a["s"]):
            e, d = a["edge"], a["s"]
            a["waiting"] = False
            moving = mode != "static" and a["dwell"] <= 0
            a["dwell"] -= dt
            dest = d + (a["speed"]*dt if moving else 0.)
            dest = min(dest, max(d, fronts.get(e, float("inf"))-.78))
            # Keep the corner free for exits. Wait one body length back for red or a busy junction.
            if dest >= e.length-clearance and moving:
                choices = [t for t in edges[e.end] if t.end != _road_key(e.points[0]) and not (e.crossing and t.crossing)]
                if a["target"] is None:
                    a["target"] = a["rng"].choice(choices or edges[e.end])
                t = a["target"]
                blocked = (e.end in occupied and d <= e.length-clearance) or min(entrances.get(t, 10), fronts.get(t, 10)) < 1
                if blocked or (t.crossing and mode == "intelligent" and
                    not crowd_can_enter(t, a["speed"], seconds, phase, i, interval, conflicts, standard)):
                    dest, a["waiting"] = max(d, e.length-clearance), True
                elif dest >= e.length:
                    occupied.add(e.end)
                    fronts[e] = e.length
                    dest, e = dest-e.length, t
                    a["edge"], a["target"] = e, None
            if dest > e.length-clearance:
                occupied.add(e.end)
            fronts[e] = dest
            a["s"] = dest
            a["moving"] = moving and (not i or abs(d-dest) > .0001)
        for a in agents:
            e = a["edge"]
            (x, y, z), yaw = e.pose(a["s"])
            offset = min(.35, width*.18)*min(1., a["s"], e.length-a["s"])
            positions.append((x+math.sin(yaw)*offset, y, z+math.cos(yaw)*offset))
            if "yaw" in a:
                delta = math.remainder(yaw-a["yaw"],math.tau)
                yaw = a["yaw"] + max(-dt*5., min(dt*5.,delta))
            a["yaw"] = yaw
            h = (yaw+math.pi/2)*.5
            rotations.append(Gf.Quath(math.cos(h), Gf.Vec3h(0, math.sin(h), 0)))
            poses.append(1+a["phase"] if a["moving"] else 0)
            states.append(2 if a["waiting"] else 3 if e.crossing else int(a["moving"]))
        yield frame, positions, rotations, poses, states


def crowd_shapes(stage, base, library, frames, fps, files=()):
    paths = []
    for i in range(len(files) * 5 if files else 5):
        shape, phase = divmod(i, 5)
        path = base + "/Shapes/P%d" % i
        paths.append(path)
        UsdGeom.Xform.Define(stage, path)
        proxy = UsdGeom.Xform.Define(stage, path+"/Guide")
        if files:
            proxy.CreatePurposeAttr("proxy")
            render = UsdGeom.Xform.Define(stage, path+"/Asset")
            render.CreatePurposeAttr("render")
            ref = stage.OverridePrim(path+"/Asset/Model")
            ref.GetReferences().AddReference(files[shape])
            ref.SetInstanceable(True)
        elif library:
            proxy.CreatePurposeAttr("proxy")
            render = UsdGeom.Mesh.Define(stage, path+"/Body")
            render.CreatePurposeAttr("render")
            render.GetPrim().GetReferences().AddReference(library, "/Walk" if i else "/Idle",
                Sdf.LayerOffset(frames[0]-(i-1)*fps/4 if i else frames[0]))
            if len(frames)==1:
                render.CreatePointsAttr().Set(render.GetPointsAttr().Get(frames[0]))
        for part, y, radius, length, side in (("Head",1.52,.105,.02,0), ("Torso",1.15,.162,.35,0),
            ("Left",.83,.075,.67,1), ("Right",.83,.075,.67,-1), ("ArmL",1.33,.05,.48,1), ("ArmR",1.33,.05,.48,-1)):
            cap = UsdGeom.Capsule.Define(stage, path+"/Guide/"+part)
            cap.CreateRadiusAttr(radius)
            cap.CreateHeightAttr(length)
            cap.CreateAxisAttr("Y")
            cap.CreateDisplayColorAttr([(.65,.43,.31) if part=="Head" else (.12,.32,.43) if y>1 else (.08,.10,.15)])
            cap.AddTranslateOp().Set(Gf.Vec3d(side*(.21 if y>1 else .09), y, 0))
            if side:
                op = cap.AddRotateXOp()
                for f in frames if phase else frames[:1]:
                    op.Set(side*(23 if y<1 else -18)*math.sin(math.tau*((f-frames[0])/fps+(phase-1)/4)) if phase else 0., f)
                cap.AddTranslateOp(opSuffix="pivot").Set(Gf.Vec3d(0,-length/2,0))
    return paths


def cook_crowds(lop):
    import hou
    import loputils
    node = lop.parent()
    mode = node.parm("crowd_mode").evalAsString()
    if mode == "off":
        return
    root = node.evalParm("city_root").rstrip("/")
    start, end, phase, width = (node.evalParm(k) for k in ("traffic_start","traffic_end","traffic_phase","sidewalk"))
    count, seed, speed, hour, stride, library, debug, folder = (node.evalParm("crowd_"+k) for k in
        ("count","seed","speed","hour","stride","library","graph","cache"))
    if not (0 <= end-start <= 2400 and 0 <= count <= 5000 and speed > 0 and 1 <= stride <= 12):
        raise hou.NodeError("Check crowd count, speed, sample spacing and traffic frame range.")
    if width < .7:
        return
    fps = hou.fps()
    frames = [start] if mode=="static" else list(range(start,end,stride))+[end]
    files = [f for f in json.loads(node.evalParm("crowd_files") or "[]") if os.path.isfile(f)]
    if files:
        library = ""
    if library:
        library = os.path.abspath(library).replace(chr(92), "/")
        lib = Usd.Stage.Open(library) if os.path.isfile(library) else None
        if not lib or not all(lib.GetPrimAtPath(p) for p in ("/Idle","/Walk")):
            raise hou.NodeError("Select a prepared Electra library or clear the library path for proxies.")
    try:
        zones = json.loads(node.evalParm("crowd_zones"))
        if not isinstance(zones,list) or any(len(z)!=4 or not all(math.isfinite(v) for v in z) or z[2]<=0 or z[3]<0 for z in zones):
            raise ValueError
    except (TypeError,ValueError):
        raise hou.NodeError("Use population zones of the form [[x,z,radius,weight]].")
    stage = lop.editableStage()
    city = stage.GetPrimAtPath(root)
    roads = city.GetAttribute("metropolaris:walkRoads").Get() if city else None
    if not roads:
        return
    network = json.loads(roads)
    # A zero-demand catchment around the whole map lets a shot concentrate
    # pedestrians in a few districts. Keep a travel buffer and adjoining arms.
    if zones and zones[0][3] == 0 and not debug:
        cx, cz, radius, _ = zones[0]
        buffer = (end-start)/fps*speed*1.25 + 60.
        def relevant(road):
            xs, _, zs = zip(*road[2])
            l, r, b, t = min(xs), max(xs), min(zs), max(zs)
            if max(abs(l-cx),abs(r-cx))**2 + max(abs(t-cz),abs(b-cz))**2 >= radius**2:
                return True
            return any(w and l-rad-buffer <= x <= r+rad+buffer and b-rad-buffer <= z <= t+rad+buffer
                       for x,z,rad,w in zones[1:])
        network = [road for road in network if relevant(road)]
    edges, walks = crowd_network(network, width)
    if not walks:
        return
    standard = node.parm("traffic_mode").evalAsString()=="standard" and bool(city.GetCustomDataByKey("metropolaris:traffic"))
    parents = [t.GetChild("Dressing") for t in city.GetChild("Tiles").GetChildren()] if city.GetChild("Tiles") else []
    parents.append(city.GetChild("Merged"))
    people = [p.GetChild("People").GetPath() for p in parents if p and p.GetChild("People")]
    conflicts = {}
    if mode=="intelligent":
        cells = set()
        for group in edges.values():
            for edge in group:
                if edge.crossing:
                    for k in range(math.ceil(edge.length/.45)+1):
                        (x, _, z), _ = edge.pose(min(edge.length,k*.45))
                        cells.add((math.floor(x),math.floor(z)))
        conflicts = crowd_conflicts(city, frames, cells)
    key = hashlib.sha256(repr((6,files,zones,people,root,roads,width,mode,count,seed,speed,hour,stride,library,debug,frames,fps,phase,standard,
                              os.stat(library).st_mtime_ns if library else 0,conflicts)).encode()).hexdigest()
    filename = os.path.join(folder, "crowds_"+key+".usdc") if folder else None
    cached = node.cachedUserData("crowd_shot")
    if filename and os.path.isfile(filename):
        lop.addSubLayer(filename)
        return
    if not filename and cached and cached[0]==key:
        lop.addSubLayer(cached[1].identifier)
        return
    layer = loputils.createPythonLayer(lop)
    shot = Usd.Stage.Open(layer)
    shot.SetTimeCodesPerSecond(fps)
    for path in people:
        shot.OverridePrim(path).CreateAttribute("visibility",Sdf.ValueTypeNames.Token).Set("invisible")
    base = root+"/Crowds"
    pi = UsdGeom.PointInstancer.Define(shot, base+"/Pedestrians")
    pi.CreatePrototypesRel().SetTargets(crowd_shapes(shot,base+"/Pedestrians",library,frames,fps,files))
    state = pi.GetPrim().CreateAttribute("metropolaris:activity", Sdf.ValueTypeNames.IntArray)
    for frame, points, turns, poses, states in crowd_motion(walks,edges,count,seed,speed,hour,mode,frames,fps,max(5.,phase),standard,conflicts,width,zones):
        if frame==start:
            pi.CreateIdsAttr(list(range(len(points))))
            pi.CreateScalesAttr([(v,v,v) for v in [random.Random("%s:height:%s"%(seed,i)).uniform(.98,1.14) for i in range(len(points))]])
        pi.CreatePositionsAttr().Set(points,frame)
        pi.CreateOrientationsAttr().Set(turns,frame)
        if files:
            poses = [int(pose) + 5*(index % len(files)) for index,pose in enumerate(poses)]
        pi.CreateProtoIndicesAttr().Set(poses,frame)
        state.Set(states,frame)
        if not points:
            continue
        lo, hi = UsdGeom.PointBased.ComputeExtent(Vt.Vec3fArray(points))
        pi.CreateExtentAttr().Set([lo-Gf.Vec3f(1),hi+Gf.Vec3f(1,2,1)],frame)
    if debug:
        if zones:
            rings = UsdGeom.BasisCurves.Define(shot,base+"/Demand")
            rings.CreatePurposeAttr("guide")
            rings.CreateTypeAttr("linear")
            rings.CreateCurveVertexCountsAttr([49]*len(zones))
            rings.CreatePointsAttr([(x+r*math.cos(math.tau*k/48),.36,z+r*math.sin(math.tau*k/48))
                                    for x,z,r,w in zones for k in range(49)])
            rings.CreateWidthsAttr([.15])
            rings.SetWidthsInterpolation("constant")
            rings.CreateDisplayColorAttr([(.3,.8,1) if w else (1,.3,.25) for x,z,r,w in zones])
            rings.GetDisplayColorPrimvar().SetInterpolation("uniform")
        for cross, name, color in ((True,"Crossings",(1,.59,.12)),(False,"Sidewalks",(.1,.95,.72))):
            paths = [e.points for group in edges.values() for e in group if e.crossing==cross and e.end>_road_key(e.points[0])]
            lines = UsdGeom.BasisCurves.Define(shot,base+"/"+name)
            lines.CreatePurposeAttr("guide")
            lines.CreateTypeAttr("linear")
            lines.CreateCurveVertexCountsAttr([len(p) for p in paths])
            lines.CreatePointsAttr([(x,y+.08,z) for p in paths for x,y,z in p])
            lines.CreateWidthsAttr([.08])
            lines.SetWidthsInterpolation("constant")
            lines.CreateDisplayColorAttr([color])
    shot.OverridePrim(root).SetCustomDataByKey("metropolaris:crowds",dict(mode=mode, count=len(points), seed=seed, first=start,last=frames[-1]))
    if filename:
        os.makedirs(folder,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            tmpfile = os.path.join(tmp,"shot.usdc")
            if not layer.Export(tmpfile):
                raise hou.NodeError("Failed to write crowd cache.")
            os.replace(tmpfile,filename)
        lop.addSubLayer(filename)
    else:
        node.setCachedUserData("crowd_shot",(key,layer))
        lop.addSubLayer(layer.identifier)
