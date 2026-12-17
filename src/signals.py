"""1.58. Signal lookdev runs after traffic and crowds. No animated SOPs, per-car lights or frame cooks."""
import functools
from pathlib import Path
from pxr import UsdLux

_SIGNAL_COLORS = ((1., .014, .005), (1., .34, .009), (.012, .94, .11))
_SIGNAL_STATES = ("Red", "Amber", "Green", "Off")


def signal_approaches(graph):
    """Stable span ID -> phase, travel yaw, junction and cross street, including incoming one-way legs."""
    incoming = collections.defaultdict(list)
    for (_, _, number), lanes in graph.items():
        if number == 0:
            for lane in lanes:
                incoming[lane.end].append(lane)
    result = {}
    for junction, lanes in incoming.items():
        for lane in lanes:
            if lane.signal is None or lane.span is None:
                continue
            yaw = lane.pose(lane.length)[1]
            cross = [(abs(math.cos(yaw - other.pose(other.length if other.end == junction else 0)[1])), other.road)
                     for other in lanes + lane.next if other.road != lane.road]
            if not cross:
                continue
            name = "%s_%d_sig%d" % (lane.road, lane.span, lane.direction)
            result[name] = [lane.signal, yaw, min(cross)[1]]
    return result


def signal_street_names(roads, info, seed):
    """Keep source names. Unnamed procedural pieces of a single street share one name across cuts."""
    stems = ("Alder Aspen Beech Birch Briar Cedar Cherry Cypress Elm Fern Flint Hazel Holly Ivy Laurel Lime "
             "Linden Maple Oak Olive Palm Pearl Pine Reed Rose Rowan Silver Spruce Stone Walnut Willow York").split()
    tails = "bank brook burn dale field ford gate glen hill hurst land mill mont ridge side ton view well wick wood".split()
    avenues = random.Random("avenues:%s" % seed).sample(stems, len(stems))
    result = {}
    for rid, width, layout, points in roads:
        given, seam, _ = info.get(rid, ("", "", False))
        if given.strip():
            result[rid] = " ".join(given.split())
            continue
        key = seam or re.sub(r"(_p\d+|_t\d+)+$", "", rid)
        rng = random.Random("%s:street-name:%s" % (seed, key))
        base = rng.choice(stems)
        grid = re.match(r"grid_(ew|ns)_(\d+)", key)
        if grid:
            number = int(grid[2]) + 1
            if grid[1] == "ew":
                suffix = "th" if 11 <= number % 100 <= 13 else {1:"st",2:"nd",3:"rd"}.get(number%10,"th")
                result[rid] = "%d%s St" % (number, suffix)
            else:
                result[rid] = "%s Ave" % avenues[(number-1)%len(stems)]
                if number > len(stems):
                    result[rid] = "%s%s Ave" % (base, rng.choice(tails))
        else:
            kind = "Loop" if key.startswith("ring_") else rng.choice(("Ave","Blvd","Way") if width>=12 else ("St","Rd","Ln","Dr"))
            result[rid] = "%s%s %s" % (base, rng.choice(tails), kind)
    return result


def _signal_material(stage, path, rgb, emission=0.):
    mat = UsdShade.Material.Define(stage,path)
    for context, shader_id, base, glow, output in (
            ("mtlx","ND_standard_surface_surfaceshader","base_color","emission_color","out"),
            ("","UsdPreviewSurface","diffuseColor","emissiveColor","surface")):
        sh = UsdShade.Shader.Define(stage,path+"/"+(context or "preview"))
        sh.CreateIdAttr(shader_id)
        sh.CreateInput(base,Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
        if context:
            sh.CreateInput("emission",Sdf.ValueTypeNames.Float).Set(float(emission))
        sh.CreateInput(glow,Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb)*(1 if context else emission))
        mat.CreateSurfaceOutput(context).ConnectToSource(sh.ConnectableAPI(),output)
    return mat


def _signal_bind(prim, mat, rgb):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)
    UsdGeom.Gprim(prim).CreateDisplayColorAttr([rgb])


@functools.lru_cache(maxsize=384)
def _signal_glyph(char):
    """One triangulated SOP glyph per character, shared by every sign, no file or font install."""
    import hou
    font = hou.sopNodeTypeCategory().nodeVerb("font")
    font.setParms(dict(file=hou.text.expandString("$HFS/houdini/fonts/DejaVuSans-Bold.ttf"),
                       text=char, type=2, lod=.10, hole=1))
    raw, geo = hou.Geometry(), hou.Geometry()
    font.execute(raw, [])
    hou.sopNodeTypeCategory().nodeVerb("divide").execute(geo, [raw])
    pts = np.asarray(geo.pointFloatAttribValues("P")).reshape(-1,3)
    if not len(pts):
        return None
    # The centered font baseline is fixed. Preserve ascenders and descenders.
    pts[:,0] -= pts[:,0].min()
    faces = [pt.number() for poly in geo.prims() for pt in reversed(poly.points())]
    return (pts, [3]*(len(faces)//3), faces, float(pts[:,0].max()))


def _signal_labels(stage, base, labels):
    ink = (.91,.91,.81)
    mat = _signal_material(stage, base+"/Looks/Lettering",ink)
    path = base+"/Letters"
    prototypes, rows = {}, []
    for name, pos, yaw, label in labels:
        text = re.sub(r"\b(Street|Avenue|Boulevard|Road|Drive|Lane|Parkway|Highway|Place)\b",
                      lambda m: dict(Street="St",Avenue="Ave",Boulevard="Blvd",Road="Rd",Drive="Dr",
                                     Lane="Ln",Parkway="Pkwy",Highway="Hwy",Place="Pl")[m[0]], label)
        glyphs, length = [], 0.
        for ch in text[:48]:
            g = None if ch.isspace() else _signal_glyph(ch)
            if not g:
                length += .34
                continue
            if ch not in prototypes:
                pp = path + "/Prototypes/U%04x" % ord(ch)
                _signal_bind(_mesh(stage,pp,*g[:3]),mat,ink)
                prototypes[ch] = (len(prototypes),pp)
            glyphs.append((prototypes[ch][0],length))
            length += g[3] + .087
        sx = min(.28,1.42/max(.1,length-.087))
        sy = min(.28,sx*1.5)
        for i,(k,x) in enumerate(glyphs):
            point = _signal_offset(pos,yaw,-1.28+sx*(x-(length-.087)*.5),6.11,.181)
            rows.append((name+"_"+str(i),k,point,yaw,(sx,sy,1.)))
    if rows:
        _instancer(stage,path,[p for _,p in prototypes.values()],rows,pad=1.)


def _signal_offset(pos,yaw,x,y,z):
    return (pos[0]+x*math.cos(yaw)+z*math.sin(yaw),pos[1]+y,pos[2]-x*math.sin(yaw)+z*math.cos(yaw))


def _signal_events(start,end,fps,phase):
    """USD holds integer indices. Never quantize signal changes to the transform stride."""
    previous = None
    for f in range(start,end+1):
        pair = tuple(traffic_light(g,(f-start)/fps,phase) for g in (0,1))
        if pair != previous:
            yield f,pair
            previous = pair


def _signal_spill(stage, path, pos, yaw, group, events, strength, colors, settings):
    """One shaded disk per nearby head, stepping between lens centers without interpolation."""
    light = UsdLux.DiskLight.Define(stage,path)
    light.GetPrim().CreateAttribute("inputs:karma:light:lpetag", Sdf.ValueTypeNames.String).Set("signals")
    light.CreateRadiusAttr(.125)
    light.CreateNormalizeAttr(False)
    light.CreateIntensityAttr(float(strength))
    light.CreatePurposeAttr("render")
    light.GetPrim().CreateAttribute("inputs:karma:light:renderlightgeo",Sdf.ValueTypeNames.Bool,custom=False).Set(False)
    shaping = UsdLux.ShapingAPI.Apply(light.GetPrim())
    shaping.CreateShapingConeAngleAttr(settings["sig_spread"] * .5)
    shaping.CreateShapingConeSoftnessAttr(settings["sig_softness"])
    light.CreateExposureAttr(settings["sig_exposure"])
    light.GetPrim().CreateAttribute("mp:role", Sdf.ValueTypeNames.Token).Set("signal")
    light.GetPrim().CreateAttribute("mp:fixture", Sdf.ValueTypeNames.String).Set(light.GetPrim().GetName())
    move = light.AddTranslateOp()
    light.AddRotateYOp().Set(math.degrees(yaw)+180.)
    light.AddRotateXOp().Set(-12.)
    hue = light.CreateColorAttr()
    last = None
    for frame,pair in events:
        index = pair[group]
        if last == index:
            continue
        if last is not None:
            move.Set(point,frame-.001)
            hue.Set(color,frame-.001)
        point = Gf.Vec3d(*_signal_offset(pos,yaw,(index-1)*.367,0,.465))
        color = colors[index]
        move.Set(point,frame)
        hue.Set(color,frame)
        last = index


def _signal_prototypes(stage, base, file, glow, animated):
    """Use the supplied textured parts for Render and simple purpose proxies for Solaris."""
    colors = dict(Zinc=(.34,.36,.37), Case=(.032,.028,.026), Sign=(.006,.095,.054), Trim=(.86,.86,.78))
    mats = {k:_signal_material(stage,base+"/Looks/"+k,v) for k,v in colors.items()}

    def part(name, key, state=None):
        pp = base+"/"+name+"/Prototypes/"+(state or key)
        UsdGeom.Xform.Define(stage,pp)
        render = UsdGeom.Xform.Define(stage, pp+"/Model")
        render.GetPrim().GetReferences().AddReference(file)
        render.CreatePurposeAttr("render")
        render.GetPrim().GetVariantSet("signalState").SetVariantSelection(state or "Off")
        for other in ("Mast","Head","Arm","End"):
            if other != key:
                stage.OverridePrim(pp+"/Model/"+other).SetActive(False)
        if state and state != "Off":
            shader = pp+"/Model/_materials/"+state
            stage.GetAttributeAtPath(shader+"/Karma.inputs:emission").Set(glow)
            stage.GetAttributeAtPath(shader+"/Emission.inputs:scale").Set(Gf.Vec4f(glow,glow,glow,1))
        proxy = UsdGeom.Xform.Define(stage,pp+"/Guide")
        proxy.CreatePurposeAttr("proxy")
        return pp

    def boxes(pp, key, boxes, purpose=True):
        mesh = _mesh(stage,pp+("/Guide/" if purpose else "/")+key,*_prism(boxes))
        _signal_bind(mesh,mats[key],colors[key])

    mast = part("Masts","Mast")
    boxes(mast,"Zinc",[(-.10,.10,0,6.5,-.1,.1),(-.19,.19,0,.18,-.19,.19)])
    boxes(mast,"Sign",[(-2.08,-.48,5.9,6.3,.15,.178)])
    boxes(mast,"Trim",[(-2.09,-.47,5.89,6.31,.14,.16)])
    # The green enamel replaces the original fixed street texture. Both purposes share the inset border.
    boxes(mast,"Trim", [(-2.06,-.50,y,y+.011,.1784,.179) for y in (5.916,6.273)] +
          [(x,x+.011,5.92,6.28,.1784,.179) for x in (-2.061,-.51)],False)
    arm = part("Arms","Arm")
    boxes(arm,"Zinc",[(-8.,0.,6.03,6.17,-.07,.07)])
    cap = part("Caps","End")
    boxes(cap,"Zinc",[(-.02,.02,6.035,6.165,-.065,.065)])
    heads = []
    for state in (_SIGNAL_STATES[:3] if animated else ("Off",)):
        pp = part("Lamps","Head",state)
        heads.append(pp)
        boxes(pp,"Case",[(-.55,.55,-.19,.19,.17,.405)])
        for i,rgb in enumerate(_SIGNAL_COLORS):
            active = state == _SIGNAL_STATES[i]
            color = rgb if active else tuple(c*.033 for c in rgb)
            disc = UsdGeom.Cylinder.Define(stage,pp+"/Guide/"+_SIGNAL_STATES[i])
            disc.CreateRadiusAttr(.15)
            disc.CreateHeightAttr(.03)
            disc.CreateAxisAttr("Z")
            disc.AddTranslateOp().Set(Gf.Vec3d((i-1)*.367,0,.423))
            mat = _signal_material(stage,pp+"/Guide/Looks/"+_SIGNAL_STATES[i],color,glow if active else 0.)
            _signal_bind(disc.GetPrim(),mat,color)
    return mast,arm,cap,heads


def shot_eye(stage, node, root, time, fallback_points):
    """The shot camera position: Camera Prim, else the city's Street camera, else the mean of fallback_points."""
    cam = node.evalParm("cam_prim").strip()
    fallback = root.rsplit("/",1)[0]+"/Cameras/Street"
    camera = stage.GetPrimAtPath(cam) if cam.startswith("/") else None
    if not camera or not camera.IsA(UsdGeom.Camera):
        camera = stage.GetPrimAtPath(fallback)
    return (UsdGeom.Xformable(camera).ComputeLocalToWorldTransform(time).ExtractTranslation() if camera
            else np.mean(fallback_points,axis=0))


def cook_signals(lop):
    """Replace only visible built-in signals, respecting swaps, culling, demolition and custom layers."""
    import hou
    node = lop.parent()
    root = node.evalParm("city_root").rstrip("/")
    mode = node.parm("traffic_mode").evalAsString()
    standard = mode == "standard"
    stage = lop.editableStage()
    city = stage.GetPrimAtPath(root)
    if not city:
        return
    data = city.GetAttribute("metropolaris:trafficRoads").Get()
    if not data:
        return
    roads = json.loads(data)
    info = json.loads(city.GetAttribute("metropolaris:streetInfo").Get() or "{}")
    names = signal_street_names(roads,info,node.evalParm("traffic_name_seed"))
    city.CreateAttribute("metropolaris:streetNames",Sdf.ValueTypeNames.String).Set(json.dumps(names,ensure_ascii=False))
    tiles = city.GetChild("Tiles")
    parents = [t.GetChild("Dressing") for t in tiles.GetChildren()] if tiles else []
    parents.append(city.GetChild("Merged"))
    sources = []
    for parent in parents:
        p = parent.GetChild("Signals") if parent and parent.IsActive() else None
        if not p or not p.IsActive() or not p.IsA(UsdGeom.PointInstancer):
            continue
        pi = UsdGeom.PointInstancer(p)
        if pi.ComputeVisibility() == "invisible":
            continue
        builtin = {i for i,v in enumerate(pi.GetPrototypesRel().GetTargets()) if v.name == "signal"}
        if builtin:
            sources.append((pi,builtin))
    if not sources:
        return
    # A checkout and an installed package use the same relative directory structure.
    library = node.type().definition().libraryFilePath()
    candidates = [Path(library).resolve().parent.parent,Path(hou.getenv("HIP") or ".").parent,
                  Path(hou.getenv("METROPOLARIS") or ".")]
    file = next((d/"assets/traffic/Traffic.usdc" for d in candidates if (d/"assets/traffic/Traffic.usdc").is_file()),None)
    if not file:
        raise hou.NodeWarning("Missing assets/traffic/Traffic.usdc beside otls. Keeping basic poles.")
    if standard:
        approaches = json.loads(city.GetAttribute("metropolaris:approaches").Get() or "{}")
    else:
        sidewalk = node.evalParm("sidewalk")
        cache = node.cachedUserData("signal_layout")
        key = (hashlib.sha256(data.encode()).digest(),sidewalk,
               tuple(sorted((k,seam,elev) for k,(_,seam,elev) in info.items() if seam or elev)))
        if not cache or cache[0] != key:
            cache = (key,signal_approaches(traffic_graph(roads,sidewalk,info)))
            node.setCachedUserData("signal_layout",cache)
        approaches = cache[1]
    profiles = {r:(w,layout) for r,w,layout,_ in roads}
    rows, labels = [], []
    for pi,builtin in sources:
        transform = pi.ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        hidden = set(pi.GetInvisibleIdsAttr().Get() or ())
        remove = []
        for ident,tag,pt,index in zip(pi.GetIdsAttr().Get(),pi.GetPrim().GetAttribute("metropolaris:instanceIds").Get(),
                                      pi.GetPositionsAttr().Get(),pi.GetProtoIndicesAttr().Get()):
            if ident in hidden or index not in builtin:
                continue
            remove.append(ident)
            if tag not in approaches:
                continue  # bends, dead ends, wrong-way entries and flyovers have no controlled approach
            group,heading,cross = approaches[tag]
            stem,side = tag.rsplit("_sig",1)
            rid = stem.rsplit("_",1)[0]
            width, layout = profiles[rid]
            direction = int(side)
            back,forward,pitch,split,parking = layout[:5]
            lanes = forward if direction==1 else back
            reach = max(2.85,width*.5+.5-direction*split-lanes*pitch*.5)
            yaw = heading-math.pi/2
            pos = tuple(transform.Transform(Gf.Vec3d(pt)))
            rows.append((tag,pos,yaw,reach,group))
            labels.append((tag,pos,yaw,names[cross]))
        if remove:
            pi.CreateInvisibleIdsAttr().Set(sorted(hidden.union(remove)))
    if not rows:
        return
    base = root+"/Traffic"
    # Unit emission. The downstream signal_look node owns intensity and spill.
    mast,arm,cap,heads = _signal_prototypes(stage,base,file.as_posix(),1.,standard)
    unit = (1.,1.,1.)
    for name,proto in (("Masts",mast),("Arms",arm),("Caps",cap),("Lamps",None)):
        inst = []
        for tag,pos,yaw,reach,group in rows:
            length = reach+1.79
            x,y = {"Masts":(0,0),"Arms":(-.08,0),"Caps":(-length-.08,0),"Lamps":(-reach,6.1)}[name]
            inst.append((tag,0,_signal_offset(pos,yaw,x,y,0),yaw,(length/8,1.,1.) if name=="Arms" else unit))
        prim = _instancer(stage,base+"/"+name,[proto] if proto else heads,inst,pad=11.)
    prim.CreateAttribute("metropolaris:instanceStreetNames",Sdf.ValueTypeNames.StringArray).Set([item[3] for item in labels])
    prim.CreateAttribute("metropolaris:phaseGroups",Sdf.ValueTypeNames.IntArray).Set([r[4] for r in rows])
    _signal_labels(stage,base,labels)
    if not standard:
        return
    start,end = (node.evalParm(k) for k in ("traffic_start","traffic_end"))
    events = list(_signal_events(start,end,hou.fps(),max(5.,node.evalParm("traffic_phase"))))
    indices = prim.GetAttribute("protoIndices")
    indices.Set([events[0][1][r[4]] for r in rows])
    for f,pair in events:
        indices.Set([pair[r[4]] for r in rows],f)
    # Keep the ordered fixtures and shared clock on the stage. No per-edit
    # graph pass, sign construction or second read/write of every colour sample.
    eye = shot_eye(stage,node,root,start,[r[1] for r in rows])
    closest = sorted(rows,key=lambda r:(math.dist(eye,r[1]),r[0]))[:128]
    prim.CreateAttribute("metropolaris:signalLighting", Sdf.ValueTypeNames.String).Set(
        json.dumps((closest, events), separators=(",",":")))
