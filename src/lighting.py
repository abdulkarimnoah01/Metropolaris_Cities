"""Street lamps and signal lighting. Embedded after signals.py. Lamp edits run
only the final lighting LOP. Signal look edits reuse the upstream signal geometry."""
import heapq

LAMP_BASE = 1500.0  # SphereLight intensity at Intensity 1: Karma 1.59 grid test at Night, lamp pool centre about 0.19 linear
LAMP_GLOW = 5.0  # bulb emission at Bulb Glow 1: the 1.58 night window value
LAMP_NAME = "mp_Lamp"  # namespaced: a kit lamp may have its own child named Lamp
_BULB_WORDS = ("lamp", "bulb", "glass")


def light_parms(node):
    """Avoid scanning the full library and multiparm lists on every lighting change."""
    keys = ("lamp_master", "lamp_on", "lamp_intensity", "lamp_exposure", "lamp_temp_on", "lamp_temp",
            "lamp_spread", "lamp_softness", "lamp_bulb", "lamp_view", "lamp_view_limit", "lamp_draft")
    P = {k: node.evalParm(k) for k in keys}
    P["lamp_when"] = node.parm("lamp_when").evalAsString()
    P["lamp_color"] = tuple(node.parmTuple("lamp_color").eval())
    if P["lamp_when"] == "auto":
        P["look"] = node.parm("look").evalAsString()
    for k in ("city_root", "cam_prim", "traffic_start"):
        P[k] = node.evalParm(k)
    return P


def lamp_lit(P):
    return bool(P["lamp_master"] and P["lamp_on"]) and (P["lamp_when"] == "always" or (
        P["lamp_when"] == "auto" and P["look"] in ("dusk", "night")))


def bulb_point(stage, proto):
    """Local position of the bulb: below the highest mesh named or shaded like a lamp, bulb or glass that is not a whole pole
    (at most half the model's height; proxy and guide meshes skipped); else under the top of the model, toward the end of an
    arm longer than 1 m (+X, the dressing's arm direction)."""
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    whole = cache.ComputeUntransformedBound(proto).ComputeAlignedRange()
    tall = 0. if whole.IsEmpty() else whole.GetMax()[1] - whole.GetMin()[1]
    best = None
    for prim in Usd.PrimRange(proto, Usd.TraverseInstanceProxies()):  # view_proxies makes render / proxy instanceable
        if not prim.IsA(UsdGeom.Mesh) or UsdGeom.Imageable(prim).ComputePurpose() in (UsdGeom.Tokens.proxy, UsdGeom.Tokens.guide):
            continue
        rel = prim.GetRelationship("material:binding")  # read directly: ComputeBoundMaterial warns when the API is not applied
        names = (prim.GetName().lower(), " ".join(t.name.lower() for t in rel.GetTargets()) if rel else "")
        if not any(w in name for w in _BULB_WORDS for name in names):
            continue
        r = cache.ComputeRelativeBound(prim, proto).ComputeAlignedRange()
        if r.IsEmpty() or (tall and r.GetMax()[1] - r.GetMin()[1] > tall * .5):
            continue  # a whole lamp post: the light would sit at its foot
        if best is None or r.GetMax()[1] > best.GetMax()[1]:
            best = r
    if best is not None:
        c = best.GetMidpoint()
        return Gf.Vec3d(c[0], best.GetMin()[1] - .05, c[2])
    if whole.IsEmpty():
        return Gf.Vec3d(0, 6, 0)
    lo, hi, c = whole.GetMin(), whole.GetMax(), whole.GetMidpoint()
    return Gf.Vec3d(hi[0] - .3 if hi[0] - lo[0] > 1 else c[0], hi[1] - .35, c[2])


def lamp_prototypes(stage, root):
    """The prototypes of every active StreetLights instancer: per tile, or merged."""
    city = stage.GetPrimAtPath(root)
    if not city:
        return []
    tiles = city.GetChild("Tiles")
    parents = [t.GetChild("Dressing") for t in tiles.GetChildren()] if tiles else []
    parents.append(city.GetChild("Merged"))
    out = []
    for parent in parents:
        p = parent.GetChild("StreetLights") if parent else None
        if p and p.IsA(UsdGeom.PointInstancer):
            out += [stage.GetPrimAtPath(t) for t in UsdGeom.PointInstancer(p).GetPrototypesRel().GetTargets()]
    return [p for p in out if p]


def _lamp_settings(light, P):
    light.GetPrim().CreateAttribute("inputs:karma:light:lpetag", Sdf.ValueTypeNames.String).Set("street")
    light.CreateIntensityAttr(LAMP_BASE * P["lamp_intensity"])
    light.CreateExposureAttr(P["lamp_exposure"])
    light.CreateColorAttr(Gf.Vec3f(*P["lamp_color"]))
    light.CreateEnableColorTemperatureAttr(bool(P["lamp_temp_on"]))
    light.CreateColorTemperatureAttr(P["lamp_temp"])
    shaping = UsdLux.ShapingAPI.Apply(light.GetPrim())
    shaping.CreateShapingConeAngleAttr(P["lamp_spread"] * .5)
    shaping.CreateShapingConeSoftnessAttr(P["lamp_softness"])


def _bulb_material(stage, root, P, lit):
    """<root>/Looks/lamp_bulb: the street-lamp heads only. The shared lamp material stays as generate made it, because the
    car lenses use it too."""
    path = root + "/Looks/lamp_bulb"
    mat = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/surface")
    sh.CreateIdAttr("ND_standard_surface_surfaceshader")
    sh.CreateInput("base", Sdf.ValueTypeNames.Float).Set(1.0)
    sh.CreateInput("base_color", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.9, .9, .85))
    sh.CreateInput("specular_roughness", Sdf.ValueTypeNames.Float).Set(.3)
    sh.CreateInput("metalness", Sdf.ValueTypeNames.Float).Set(0.)
    rgb = Gf.Vec3f(*P["lamp_color"])
    if P["lamp_temp_on"]:
        rgb = Gf.CompMult(rgb, Gf.Vec3f(UsdLux.BlackbodyTemperatureAsRgb(P["lamp_temp"])))
    sh.CreateInput("emission", Sdf.ValueTypeNames.Float).Set(LAMP_GLOW * P["lamp_bulb"] if lit else 0.)
    sh.CreateInput("emission_color", Sdf.ValueTypeNames.Color3f).Set(rgb)
    mat.CreateSurfaceOutput("mtlx").ConnectToSource(sh.ConnectableAPI(), "out")
    return mat


def _lamp_heads(stage, proto, lamp_mat):
    """The meshes of a prototype bound to the shared lamp material, made editable (instanceable ancestors inside the
    prototype are turned off) so they can take the bulb material."""
    heads = []
    for q in Usd.PrimRange(proto, Usd.TraverseInstanceProxies()):
        rel = q.GetRelationship("material:binding") if q.IsA(UsdGeom.Mesh) else None
        if rel and lamp_mat in rel.GetTargets():
            heads.append(q.GetPath())
    for h in heads:
        a = stage.GetPrimAtPath(h).GetParent()
        while a and a.GetPath() != proto.GetPath():
            if a.IsInstanceable():
                a.SetInstanceable(False)
            a = a.GetParent()
    return [stage.GetPrimAtPath(h) for h in heads]


def author_lamps(stage, root, P, bulbs=None):
    """A SphereLight aimed down in every street-lamp prototype (instanced with the lamps) and the bulb material on the
    lamp heads. Returns the number of prototypes lit."""
    lit = lamp_lit(P)
    protos = lamp_prototypes(stage, root)
    lamp_mat, bulb = Sdf.Path(root + "/Looks/lamp"), None
    for proto in protos:
        if proto.IsInstanceable():  # opinions under an instanceable prim are ignored
            proto.SetInstanceable(False)
        for head in _lamp_heads(stage, proto, lamp_mat):
            bulb = bulb or _bulb_material(stage, root, P, lit)
            UsdShade.MaterialBindingAPI.Apply(head).Bind(bulb)
        if P["lamp_draft"]:
            # No instanced light during the bounded preview. Emission stays on.
            if bulbs is not None and lit:
                bulbs[proto.GetPath()] = bulb_point(stage, proto)
            continue
        pt = bulb_point(stage, proto)
        if bulbs is not None:
            bulbs[proto.GetPath()] = pt
        light = UsdLux.SphereLight.Define(stage, proto.GetPath().AppendChild(LAMP_NAME))
        light.CreateRadiusAttr(.15)
        light.CreateNormalizeAttr(False)
        light.AddTranslateOp().Set(pt)
        light.AddRotateXOp().Set(-90.)  # UsdLux lights shine along -Z: aim at the street
        _lamp_settings(light, P)
        prim = light.GetPrim()
        prim.CreateAttribute("mp:role", Sdf.ValueTypeNames.Token).Set("street")
        prim.CreateAttribute("mp:fixture", Sdf.ValueTypeNames.String).Set(str(proto.GetPath()))
        prim.SetActive(lit)
    return len(protos)


def cook_signal_look(lop):
    """Scale the unit-emission lenses and build only the requested direct lights."""
    node = lop.parent()
    root = node.evalParm("city_root").rstrip("/")
    base = root + "/Traffic"
    stage = lop.editableStage()
    lit = node.evalParm("lamp_master") and node.evalParm("sig_on")
    # The fallback pole material can be visible even without animated traffic.
    if not lit:
        fallback = stage.GetAttributeAtPath(root + "/Looks/signal/surface.inputs:emission")
        if fallback:
            fallback.Set(0.)
    sources = stage.GetAttributeAtPath(base + "/Lamps.metropolaris:signalLighting")
    if not sources:
        return  # no animated signals
    keys = ("sig_red", "sig_amber", "sig_green", "sig_exposure", "sig_spread",
            "sig_softness", "traffic_glow", "traffic_spill", "traffic_light_limit", "lamp_draft")
    P = {k: node.evalParm(k) for k in keys}
    on = max(0., float(P["traffic_glow"])) if lit else 0.
    gains = {"Red": P["sig_red"], "Amber": P["sig_amber"], "Green": P["sig_green"]}
    for state, gain in gains.items():
        g = gain * on
        pp = "%s/Lamps/Prototypes/%s" % (base, state)
        emit = stage.GetAttributeAtPath(pp + "/Model/_materials/%s/Karma.inputs:emission" % state)
        if emit and emit.Get() is not None:
            emit.Set(float(emit.Get()) * g)
            scale = stage.GetAttributeAtPath(pp + "/Model/_materials/%s/Emission.inputs:scale" % state)
            if scale and scale.Get() is not None:
                v = scale.Get()
                scale.Set(Gf.Vec4f(v[0] * g, v[1] * g, v[2] * g, v[3]))
        for attr in ("mtlx.inputs:emission", "preview.inputs:emissiveColor"):
            a = stage.GetAttributeAtPath("%s/Guide/Looks/%s/%s" % (pp, state, attr))
            if a and a.Get() is not None:
                a.Set(a.Get() * g)
    if not lit:
        UsdGeom.Scope.Define(stage, base + "/Spill").GetPrim().SetActive(False)
        return
    limit = min(4 if P["lamp_draft"] else 128, max(0, P["traffic_light_limit"]))
    strength = max(0., P["traffic_spill"]) * on * 4.
    if not limit or not strength:
        return
    rows, events = json.loads(sources.Get())
    colors = [Gf.Vec3f(*color) * gains[state] for color, state in zip(_SIGNAL_COLORS, _SIGNAL_STATES)]
    for tag, pos, yaw, reach, group in rows[:limit]:
        _signal_spill(stage, base + "/Spill/" + _legal(tag), _signal_offset(pos, yaw, -reach, 6.1, 0),
                      yaw, group, events, strength, colors, P)


def author_lamp_preview(stage, root, P, node, bulbs=None):
    """One transform pass per instancer, including hidden IDs and mixed prototypes."""
    limit = max(0, min(8 if P["lamp_draft"] else 256, P["lamp_view_limit"]))
    if not (limit and (P["lamp_draft"] or P["lamp_view"]) and lamp_lit(P)):
        return 0
    city = stage.GetPrimAtPath(root)
    t = Usd.TimeCode(P["traffic_start"])
    if bulbs is None:
        bulbs = {p.GetPath(): bulb_point(stage, p) for p in lamp_prototypes(stage, root)}
    points = []
    for path in sorted({p.GetParentPath().GetParentPath() for p in bulbs}):
        pi = UsdGeom.PointInstancer.Get(stage, path)
        if not pi:
            continue
        offsets = [bulbs.get(p) for p in pi.GetPrototypesRel().GetTargets()]
        world = pi.ComputeLocalToWorldTransform(t)
        mask = pi.ComputeMaskAtTime(t)
        ids = pi.GetProtoIndicesAttr().Get(t) or []
        for i, xf in enumerate(pi.ComputeInstanceTransformsAtTime(
                t, t, UsdGeom.PointInstancer.IncludeProtoXform, UsdGeom.PointInstancer.IgnoreMask)):
            if (not mask or mask[i]) and 0 <= ids[i] < len(offsets):
                bulb = offsets[ids[i]]
                if bulb is not None:
                    points.append(tuple((xf * world).Transform(bulb)))
    if not points:
        return 0
    eye = shot_eye(stage, node, root, t, points)
    near = heapq.nsmallest(limit, points, key=lambda q: (math.dist(eye, q), q))
    to_city = UsdGeom.Xformable(city).ComputeLocalToWorldTransform(t).GetInverse()
    UsdGeom.Scope.Define(stage, root + "/Lighting")
    UsdGeom.Scope.Define(stage, root + "/Lighting/ViewLamps")
    for i, q in enumerate(near):
        light = UsdLux.SphereLight.Define(stage, "%s/Lighting/ViewLamps/L%d" % (root, i))
        light.CreateRadiusAttr(.15)
        light.CreateNormalizeAttr(False)
        if not P["lamp_draft"]:
            light.CreatePurposeAttr(UsdGeom.Tokens.proxy)
        light.AddTranslateOp().Set(to_city.Transform(Gf.Vec3d(*q)))
        light.AddRotateXOp().Set(-90.)
        _lamp_settings(light, P)
    return len(near)


def cook_lighting(lop):
    P = light_parms(lop.parent())
    stage = lop.editableStage()
    root = P["city_root"].rstrip("/")
    if not stage.GetPrimAtPath(root):
        return
    bulbs = {}
    author_lamps(stage, root, P, bulbs)
    author_lamp_preview(stage, root, P, lop.parent(), bulbs)
