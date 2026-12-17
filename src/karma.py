"""H22 City render branch. No cook dependencies on the viewer or its selected camera."""


def karma_camera(hda):
    shot = hda.evalParm("kr_shot")
    if shot == "custom":
        path = hda.evalParm("kr_camera").strip()
        if path.startswith("/") and Sdf.Path.IsValidPathString(path) and Sdf.Path(path).IsPrimPath():
            return path
        shot = "Skyline"  # Karma rejects incomplete paths while editing the field
    return atmo_top(hda) + "/Cameras/" + shot


def open_karma(hda):
    import hou
    pane = hou.ui.curDesktop().createFloatingPaneTab(hou.paneTabType.Parm)
    pane.setCurrentNode(hda.node("karma_settings"))
    pane.setPin(True)


def cook_render(lop):
    """Extend the native beauty product. Preserve extra AOVs added on Karma, including denoiser inputs."""
    import hou
    node = lop.parent()
    enabled = node.evalParm
    top = Sdf.Path(enabled("city_root").rstrip("/")).GetParentPath()
    stage = lop.editableStage()
    path = Sdf.Path("/Render/Metropolaris")
    settings = UsdRender.Settings.Get(stage, path)
    products = settings.GetProductsRel().GetTargets() if settings else []
    if not products:
        raise hou.NodeWarning("No Karma product. Check the native settings and /Render/Metropolaris path.")
    product = UsdRender.Product.Get(stage, products[0])
    # Native Karma samples the output path over the shot. Do not re-evaluate $F on each viewport frame.
    picture = product.GetProductNameAttr()
    if not picture.Get() and picture.GetNumTimeSamples():
        picture.Set(picture.Get(Usd.TimeCode.EarliestTime()))
    base = path.AppendChild("CityVars")
    groups = enabled("kr_groups")
    extra = _city_vars(stage, top, base, enabled("aov_ids"), enabled("aov_light"),
                       data=enabled("kr_data"), crypto=enabled("kr_crypto"), groups=groups)
    if groups:
        for tag in ("street", "signals"):
            name = "light_" + tag
            extra.append(_render_var(stage, base.AppendChild(name), name, "C.*<L.'%s'>" % tag))
    if enabled("kr_atmosphere"):
        air = stage.GetPrimAtPath(top.AppendChild("Atmosphere"))
        tags = set()
        for prim in air.GetChildren() if air else ():
            tag = prim.GetAttribute("primvars:karma:object:lpetag").Get()
            if tag and tag.startswith("atmo_"):
                tags.add(tag)
        if tags:
            extra.append(_render_var(stage, base.AppendChild("atmosphere"), "atmosphere", "CV.*L"))
            for tag in sorted(tags):
                extra.append(_render_var(stage, base.AppendChild(tag), tag, "C<V.'%s'>.*L" % tag))

    def channel(p):
        return stage.GetPrimAtPath(p).GetAttribute("driver:parameters:aov:husk:name").Get() or p.name

    rel = product.GetOrderedVarsRel()
    targets = rel.GetTargets()
    native = {channel(p) for p in targets}
    rel.SetTargets(targets + [p for p in extra if channel(p) not in native])
    camera = karma_camera(node)
    if enabled("kr_shot") == "custom" and camera != enabled("kr_camera").strip():
        raise hou.NodeWarning("Invalid Camera Prim. Using Skyline until an absolute USD prim path is entered.")
    if not UsdGeom.Camera.Get(stage, camera):
        raise hou.NodeWarning("Render & Sample needs a USD camera. Check Camera Prim or choose Skyline.")
