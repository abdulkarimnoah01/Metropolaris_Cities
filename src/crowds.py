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


CROWD_CITY_MAX = 100000  # 1.51: pedestrians a Whole City population may reach


def crowd_hour_factor(hour):
    """1.51: how full the sidewalks are at an hour of the day (Whole City only)."""
    for end, f in ((5, .25), (7, .6), (10, 1.3), (16, 1.), (19, 1.3), (22, .8)):
        if hour % 24 < end:
            return f
    return .4


def crowd_city_count(walks, density, hour):
    """1.51: the Whole City population: density people per 100 m of sidewalk (one side of a street counts once)."""
    metres = sum(e.length for e in walks[::2])
    return int(round(metres/100.*density*crowd_hour_factor(hour)))


def crowd_demand(raw, slots):
    """1.51: relative demand of each slot from the generator's walkDemand field (40 m cells, 3 x 3 smoothed), mean 1."""
    if not raw or not raw.get("w"):
        return [1.]*len(slots)
    size = float(raw["cell"])
    cells = {(int(ix), int(iz)): float(w) for ix, iz, w in raw["w"]}
    smooth = {}
    for (ix, iz), w in cells.items():
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                smooth[ix+dx, iz+dz] = smooth.get((ix+dx, iz+dz), 0.) + w/9.
    values = []
    for e, d in slots:
        (x, _, z), _ = e.pose(d)
        values.append(smooth.get((math.floor(x/size), math.floor(z/size)), 0.))
    mean = sum(values)/max(1, len(values))
    return [max(.08, v/mean) if mean > 0 else 1. for v in values]


def crowd_pose_table(edges):
    """1.51: every edge of the walk graph as flat arrays, so all pedestrians are posed at once."""
    unique = {id(e): e for group in edges.values() for e in group}.values()
    pts, glob, first, last, length, crossing, base = [], [], {}, {}, {}, {}, 0.
    for e in unique:
        first[e], last[e] = len(pts), len(pts)+len(e.points)-2
        pts.extend(e.points)
        glob.extend(base+d for d in e.dist)
        length[e], crossing[e] = e.length, e.crossing
        e.table = dict(base=base, first=first[e], last=last[e])
        base += e.length+1.
    return dict(pts=np.array(pts, float), glob=np.array(glob, float))


def crowd_poses(table, agents):
    """1.51: positions (n, 3) and yaw (n,) of agents [(edge, distance)], the same as TrafficLane.pose."""
    base = np.fromiter((a["edge"].table["base"] for a in agents), float, len(agents))
    first = np.fromiter((a["edge"].table["first"] for a in agents), int, len(agents))
    last = np.fromiter((a["edge"].table["last"] for a in agents), int, len(agents))
    s = np.fromiter((a["s"] for a in agents), float, len(agents))
    glob, pts = table["glob"], table["pts"]
    i = np.clip(np.searchsorted(glob, base+s, side="right")-1, first, last)
    # distance within the segment: glob holds base + the edge's own cumulative lengths
    lo, hi = glob[i], glob[i+1]
    u = np.clip((base+s-lo)/np.maximum(.0001, hi-lo), 0., 1.)
    a, b = pts[i], pts[i+1]
    return a+(b-a)*u[:, None], np.arctan2(a[:, 2]-b[:, 2], b[:, 0]-a[:, 0])


def crowd_motion(walks, edges, count, seed, speed, hour, mode, frames, fps, phase, standard, conflicts, width, zones, demand=None):
    # Shuffle slots independently of all building and street random streams.
    slots = [(e, d) for e in walks[::2] for d in range(1, int(e.length), 2)]
    sampler = random.Random("%s:crowd" % seed)
    if zones or demand is not None:
        field = crowd_demand(demand, slots) if demand is not None else [1.]*len(slots)
        def weight(slot, k):
            if not zones:
                return field[k]
            (x, _, z), _ = slot[0].pose(slot[1])
            return field[k]*next((w for cx, cz, r, w in reversed(zones) if (x-cx)**2+(z-cz)**2 <= r*r), 1.)
        weighted = [(sampler.expovariate(w), i, slot) for i,slot in enumerate(slots) if (w := weight(slot, i)) > 0]
        slots = [slot for _,_,slot in sorted(weighted, key=lambda t: t[:2])]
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
    table, previous = crowd_pose_table(edges), None
    for i, frame in enumerate(frames):
        dt = (frame-frames[max(0,i-1)])/fps
        seconds = (frame-frames[0])/fps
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
        xyz, yaw = crowd_poses(table, agents)
        n = len(agents)
        s = np.fromiter((a["s"] for a in agents), float, n)
        span = np.fromiter((a["edge"].length for a in agents), float, n)
        offset = min(.35, width*.18)*np.minimum(1., np.minimum(s, span-s))
        xyz[:, 0] += np.sin(yaw)*offset
        xyz[:, 2] += np.cos(yaw)*offset
        if previous is not None:
            delta = yaw-previous
            delta -= np.round(delta/math.tau)*math.tau
            yaw = previous+np.clip(delta, -dt*5., dt*5.)
        previous = yaw
        h = (yaw+math.pi/2)*.5
        quats = np.zeros((n, 4), np.float16)
        quats[:, 1], quats[:, 3] = np.sin(h), np.cos(h)
        moving = np.fromiter((a["moving"] for a in agents), bool, n)
        phases = np.fromiter((1+a["phase"] for a in agents), np.int32, n)
        poses = np.where(moving, phases, 0).astype(np.int32)
        waiting = np.fromiter((a["waiting"] for a in agents), bool, n)
        cross = np.fromiter((a["edge"].crossing for a in agents), bool, n)
        states = np.where(waiting, 2, np.where(cross, 3, moving.astype(int))).astype(np.int32)
        positions, rotations = xyz.astype(np.float32), quats
        yield frame, positions, rotations, poses, states


_ELECTRA_CYCLES = {}
_AGENT_MODULE = None


def crowd_adapter(node):
    global _AGENT_MODULE
    if _AGENT_MODULE is None:
        import toolutils
        _AGENT_MODULE = toolutils.createModuleFromSection("crowd_agents", node.type(), "CrowdAgents.py")
    return _AGENT_MODULE


def crowd_choices(node, lib):
    import hou
    adapter = crowd_adapter(node)
    db = node.evalParm("crowd_catalog")
    gallery = (adapter.catalog_rows(db) if db else
               lib.gallery_assets(hou.ui.sharedAssetGalleryDataSource(None)) if hou.isUIAvailable() else [])
    return adapter.choices(lib, gallery, node.evalParm("crowd_exclude"))


def crowd_electra(mesh, source, phase, frames, fps):
    """Share two cycles across all cities. Author only the shot range in the crowd layer."""
    import toolutils
    walk = phase != 0
    static = not walk and len(frames) == 1
    key = (walk, static)
    if key not in _ELECTRA_CYCLES:
        module = toolutils.createModuleFromSection("electra", source.parent().parent().type(), "Electra.py")
        _ELECTRA_CYCLES[key] = (module.body, module.mesh_cycle(source, walk, static=static))
    body, (counts, indices, cycle) = _ELECTRA_CYCLES[key]
    points = body(mesh, counts, indices)
    # USD shares repeated Vt arrays. Each walk prototype starts a quarter-cycle later.
    offset = (phase-1)*len(cycle)//4 if walk else 0
    if len(frames) == 1:
        points.Set(cycle[offset])
        return
    step = fps*(1 if walk else 3)/len(cycle)
    for i in range(math.ceil((frames[-1]-frames[0])/step)+1):
        points.Set(cycle[(i+offset) % len(cycle)], frames[0]+i*step)


def crowd_shapes(stage, base, library, frames, fps, files=(), electra=None, static=False, rigs=(), speed=1.38):
    paths = []
    prototypes = 1 if electra and static else 5 * max(1, len(files), len(rigs))
    for i in range(prototypes):
        shape, phase = divmod(i, 5)
        path = base + "/Shapes/P%d" % i
        paths.append(path)
        UsdGeom.Xform.Define(stage, path)
        proxy = UsdGeom.Xform.Define(stage, path+"/Guide")
        if rigs:
            proxy.CreatePurposeAttr("proxy")
            _AGENT_MODULE.author(stage, path+"/Agent", rigs[shape][1], phase, frames, fps, speed)
        elif files:
            proxy.CreatePurposeAttr("proxy")
            render = UsdGeom.Xform.Define(stage, path+"/Asset")
            render.CreatePurposeAttr("render")
            ref = stage.OverridePrim(path+"/Asset/Model")
            ref.GetReferences().AddReference(files[shape])
            ref.SetInstanceable(True)
        elif library or electra:
            proxy.CreatePurposeAttr("proxy")
            render = UsdGeom.Mesh.Define(stage, path+"/Body")
            render.CreatePurposeAttr("render")
            if electra:
                crowd_electra(render, electra, phase, frames, fps)
            else:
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
    city_wide = node.parm("crowd_fill").evalAsString() == "city"  # 1.51: density per 100 m of sidewalk instead of a count
    density = node.evalParm("crowd_density")
    if not (0 <= end-start <= 2400 and 0 <= count <= 5000 and speed > 0 and 1 <= stride <= 12):
        raise hou.NodeError("Check crowd count, speed, sample spacing and traffic frame range.")
    if width < .7:
        return
    fps = hou.fps()
    frames = [start] if mode=="static" else list(range(start,end,stride))+[end]
    paths = json.loads(node.evalParm("crowd_rigs") or "[]")
    files = [] if paths else [f for f in json.loads(node.evalParm("crowd_files") or "[]") if os.path.isfile(f)]
    if files or paths:
        library = ""
    if library:
        library = os.path.abspath(library).replace(chr(92), "/")
        lib = Usd.Stage.Open(library) if os.path.isfile(library) else None
        if not lib or not all(lib.GetPrimAtPath(p) for p in ("/Idle","/Walk")):
            raise hou.NodeError("Select a prepared Electra library or clear the library path to use Default Agent.")
    builtin = not (paths or files or library) and node.parm("crowd_agent").evalAsString() == "electra"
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
    demand = None
    if city_wide:
        raw = city.GetAttribute("metropolaris:walkDemand").Get() if city.GetAttribute("metropolaris:walkDemand") else None
        demand = json.loads(raw) if raw else dict(cell=40., w=[])
        wanted = crowd_city_count(walks, density, hour)
        count = min(wanted, CROWD_CITY_MAX)
        if wanted > count:
            lop.addWarning("Whole City population limited to %d of %d pedestrians. Lower Crowd Density." % (count, wanted))
        node.setCachedUserData("crowd_info", dict(count=count, km=sum(e.length for e in walks[::2])/1000.))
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
    rigs = []
    relax = node.evalParm("crowd_relax") if paths else False
    for path in paths if count else ():
        try:
            rigs.append(crowd_adapter(node).prepare(path, relax))
        except Exception as exc:
            raise hou.NodeError("Crowds / Pull Agents: %s — %s" % (os.path.basename(path), exc)) from exc
    rig_key = [(p, relax, data[0]) for p, data in zip(paths, rigs)]
    key = hashlib.sha256(repr((9,rig_key,builtin,files,zones,people,root,roads,demand,width,mode,count,seed,speed,hour,stride,library,debug,frames,fps,phase,standard,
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
    state = pi.GetPrim().CreateAttribute("metropolaris:activity", Sdf.ValueTypeNames.IntArray)
    for frame, points, turns, poses, states in crowd_motion(walks,edges,count,seed,speed,hour,mode,frames,fps,max(5.,phase),standard,conflicts,width,zones,demand):
        if frame==start:
            source = node.node("crowd_agents/electra") if builtin and len(points) else None
            pi.CreatePrototypesRel().SetTargets(crowd_shapes(shot,base+"/Pedestrians",library,frames,fps,files,source,mode=="static",rigs,speed))
            pi.CreateIdsAttr(list(range(len(points))))
            pi.CreateScalesAttr([(v,v,v) for v in [random.Random("%s:height:%s"%(seed,i)).uniform(.98,1.14) for i in range(len(points))]])
        pi.CreatePositionsAttr().Set(Vt.Vec3fArray.FromNumpy(points),frame)
        pi.CreateOrientationsAttr().Set(Vt.QuathArray.FromNumpy(turns),frame)
        if files or rigs:
            poses = poses + 5*(np.arange(len(poses)) % len(rigs or files)).astype(np.int32)
        pi.CreateProtoIndicesAttr().Set(Vt.IntArray.FromNumpy(poses),frame)
        state.Set(Vt.IntArray.FromNumpy(states),frame)
        if not len(points):
            continue
        lo, hi = points.min(0), points.max(0)
        pi.CreateExtentAttr().Set([Gf.Vec3f(*map(float,lo))-Gf.Vec3f(1),Gf.Vec3f(*map(float,hi))+Gf.Vec3f(1,2.5 if rigs else 2,1)],frame)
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
    shot.OverridePrim(root).SetCustomDataByKey("metropolaris:crowds",dict(mode=mode, count=len(points), seed=seed, first=start,last=frames[-1], fill="city" if city_wide else "target", density=density if city_wide else 0.))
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


def cook_crowd_preview(lop):
    """A separate opinion on proxy purpose only. The simulation stays upstream."""
    import loputils
    node = lop.parent()
    if not node.evalParm("crowd_lite") or node.parm("crowd_mode").evalAsString() == "off":
        return
    stage = lop.editableStage()
    root = node.evalParm("city_root").rstrip("/")
    pi = UsdGeom.PointInstancer.Get(stage, root+"/Crowds/Pedestrians")
    if not pi:
        return
    targets = pi.GetPrototypesRel().GetTargets()
    if not targets or not any(stage.GetPrimAtPath(targets[0].AppendChild(k)) for k in ("Agent", "Body")):
        return
    # Reuse the preview while the exact simulation layer is still composed.
    source = pi.GetPositionsAttr().GetPropertyStack()[0].layer
    cached = node.cachedUserData("crowd_preview")
    if cached and cached[0] == source.identifier:
        lop.addSubLayer(cached[1].identifier)
        return
    layer = loputils.createPythonLayer(lop)
    preview = Usd.Stage.Open(layer)
    preview.SetTimeCodesPerSecond(stage.GetTimeCodesPerSecond())
    try:
        crowd_adapter(node).preview_layer(stage, preview, targets)
    except Exception as exc:
        lop.addWarning("Character proxies unavailable. Keeping generic proxies. %s" % exc)
        return
    node.setCachedUserData("crowd_preview", (source.identifier, layer))
    lop.addSubLayer(layer.identifier)
