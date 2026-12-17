"""1.59. Street-lamp and signal lighting after traffic_signals. Reads only Lookdev > Lighting, the Light menu and look_on,
so a lighting edit recooks this node alone. Embedded after signals.py: Sdf, Gf, Usd, UsdGeom, UsdLux, UsdShade come
from metropolaris.py."""

LAMP_BASE = 1500.0  # SphereLight intensity at Intensity 1: Karma 1.59 grid test at Night, lamp pool centre about 0.19 linear
LAMP_GLOW = 5.0  # bulb emission at Bulb Glow 1: the 1.58 night window value
_BULB_WORDS = ("lamp", "bulb", "glass")


def light_parms(node):
    """Every lamp_ and sig_ value plus the parameters the stage needs; menus as tokens, lamp_color as a tuple."""
    import hou
    P = {}
    for p in node.parms():
        k = p.name()
        if k.startswith(("lamp_", "sig_")) and not k.startswith("lamp_color"):
            P[k] = p.evalAsString() if isinstance(p.parmTemplate(), hou.MenuParmTemplate) else p.eval()
    P["lamp_color"] = tuple(node.parmTuple("lamp_color").eval())
    P["look"] = node.parm("look").evalAsString()
    for k in ("look_on", "city_root", "cam_prim", "traffic_start"):
        P[k] = node.evalParm(k)
    return P


def lamp_lit(P):
    return bool(P["lamp_on"]) and (P["lamp_when"] == "always" or (
        P["lamp_when"] == "auto" and bool(P["look_on"]) and P["look"] in ("dusk", "night")))


def bulb_point(stage, proto):
    """Local position of the bulb: below a mesh named or shaded like a lamp, bulb or glass; else under the top of the model,
    toward the end of an arm longer than 1 m (+X, the dressing's arm direction)."""
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    for prim in Usd.PrimRange(proto):
        if not prim.IsA(UsdGeom.Mesh):
            continue
        rel = prim.GetRelationship("material:binding")  # read directly: ComputeBoundMaterial warns when the API is not applied
        names = (prim.GetName().lower(), " ".join(t.name.lower() for t in rel.GetTargets()) if rel else "")
        if any(w in name for w in _BULB_WORDS for name in names):
            r = cache.ComputeRelativeBound(prim, proto).ComputeAlignedRange()
            c = r.GetMidpoint()
            return Gf.Vec3d(c[0], r.GetMin()[1] - .05, c[2])
    r = cache.ComputeUntransformedBound(proto).ComputeAlignedRange()
    if r.IsEmpty():
        return Gf.Vec3d(0, 6, 0)
    lo, hi, c = r.GetMin(), r.GetMax(), r.GetMidpoint()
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
    light.CreateIntensityAttr(LAMP_BASE * P["lamp_intensity"])
    light.CreateExposureAttr(P["lamp_exposure"])
    light.CreateColorAttr(Gf.Vec3f(*P["lamp_color"]))
    light.CreateEnableColorTemperatureAttr(bool(P["lamp_temp_on"]))
    light.CreateColorTemperatureAttr(P["lamp_temp"])
    shaping = UsdLux.ShapingAPI.Apply(light.GetPrim())
    shaping.CreateShapingConeAngleAttr(P["lamp_spread"] * .5)
    shaping.CreateShapingConeSoftnessAttr(P["lamp_softness"])


def author_lamps(stage, root, P):
    """A SphereLight aimed down in every street-lamp prototype (instanced with the lamps) and the bulb glow on the shared
    lamp material. Returns the number of prototypes lit."""
    lit = lamp_lit(P)
    protos = lamp_prototypes(stage, root)
    for proto in protos:
        if proto.IsInstanceable():  # opinions under an instanceable prim are ignored
            proto.SetInstanceable(False)
        pt = bulb_point(stage, proto)
        light = UsdLux.SphereLight.Define(stage, proto.GetPath().AppendChild("Lamp"))
        light.CreateRadiusAttr(.15)
        light.CreateNormalizeAttr(False)
        light.AddTranslateOp().Set(pt)
        light.AddRotateXOp().Set(-90.)  # UsdLux lights shine along -Z: aim at the street
        _lamp_settings(light, P)
        prim = light.GetPrim()
        prim.CreateAttribute("mp:role", Sdf.ValueTypeNames.Token).Set("street")
        prim.CreateAttribute("mp:fixture", Sdf.ValueTypeNames.String).Set(str(proto.GetPath()))
        prim.SetActive(lit)
    sh = UsdShade.Shader(stage.GetPrimAtPath(root + "/Looks/lamp/surface"))
    if sh:
        rgb = Gf.Vec3f(*P["lamp_color"])
        if P["lamp_temp_on"]:
            rgb = Gf.CompMult(rgb, Gf.Vec3f(UsdLux.BlackbodyTemperatureAsRgb(P["lamp_temp"])))
        sh.CreateInput("emission", Sdf.ValueTypeNames.Float).Set(LAMP_GLOW * P["lamp_bulb"] if lit else 0.)
        sh.CreateInput("emission_color", Sdf.ValueTypeNames.Color3f).Set(rgb)
    return len(protos)


def author_signal_look(stage, root, P):
    """The sig_ controls over what cook_signals authored: per-colour gains on the lens emission (render and guide) and the
    spill colour, spill exposure, cone and softness, Enabled. Missing prims (Traffic Off or Lite) are skipped."""
    base = root + "/Traffic"
    on = 1. if P["sig_on"] else 0.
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
    spill = stage.GetPrimAtPath(base + "/Spill")
    if not spill:
        return
    if not on:
        spill.SetActive(False)
        return
    states = list(gains.values())
    for prim in spill.GetChildren():
        if not prim.IsA(UsdLux.DiskLight):
            continue
        light = UsdLux.DiskLight(prim)
        light.CreateExposureAttr(P["sig_exposure"])
        shaping = UsdLux.ShapingAPI.Apply(prim)
        shaping.CreateShapingConeAngleAttr(P["sig_spread"] * .5)
        shaping.CreateShapingConeSoftnessAttr(P["sig_softness"])
        color = light.GetColorAttr()
        for t in color.GetTimeSamples():
            v = color.Get(t)
            i = min(range(3), key=lambda k: sum((a - b) ** 2 for a, b in zip(v, _SIGNAL_COLORS[k])))
            color.Set(v * states[i], t)
        prim.CreateAttribute("mp:role", Sdf.ValueTypeNames.Token).Set("signal")
        prim.CreateAttribute("mp:fixture", Sdf.ValueTypeNames.String).Set(prim.GetName())


def author_lamp_preview(stage, root, P, node):
    """Viewport preview: plain copies of the lamp lights nearest the shot camera for the GL and VK viewport. Karma renders
    proxy-purpose lights too (husk test, 1.59), so the help says to turn it off before rendering. Returns the number authored."""
    if not (P["lamp_view"] and P["lamp_view_limit"] and lamp_lit(P)):
        return 0
    city = stage.GetPrimAtPath(root)
    t = Usd.TimeCode(P["traffic_start"])
    points = []
    for proto in lamp_prototypes(stage, root):
        pi = UsdGeom.PointInstancer(proto.GetParent().GetParent())
        index = list(pi.GetPrototypesRel().GetTargets()).index(proto.GetPath())
        bulb = bulb_point(stage, proto)
        world = pi.ComputeLocalToWorldTransform(t)
        mask = pi.ComputeMaskAtTime(t)
        ids = pi.GetProtoIndicesAttr().Get(t) or []
        for i, xf in enumerate(pi.ComputeInstanceTransformsAtTime(t, t)):
            if ids[i] == index and (not mask or mask[i]):
                points.append(tuple((xf * world).Transform(bulb)))
    if not points:
        return 0
    eye = shot_eye(stage, node, root, t, points)
    near = sorted(points, key=lambda q: (math.dist(eye, q), q))[:P["lamp_view_limit"]]
    to_city = UsdGeom.Xformable(city).ComputeLocalToWorldTransform(t).GetInverse()
    UsdGeom.Scope.Define(stage, root + "/Lighting")
    UsdGeom.Scope.Define(stage, root + "/Lighting/ViewLamps")
    for i, q in enumerate(near):
        light = UsdLux.SphereLight.Define(stage, "%s/Lighting/ViewLamps/L%d" % (root, i))
        light.CreateRadiusAttr(.15)
        light.CreateNormalizeAttr(False)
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
    author_lamps(stage, root, P)
    author_signal_look(stage, root, P)
    author_lamp_preview(stage, root, P, lop.parent())
