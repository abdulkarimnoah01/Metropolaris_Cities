# Street and traffic lighting 1.59 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** City-wide street-lamp and traffic-signal light controls in Lookdev › Lighting and a Lookdev viewport HUD, with every street lamp lit by an instanced light.

**Architecture:** A new `lighting` Python LOP after `traffic_signals` runs `cook_lighting` from a new `src/lighting.py`, embedded in the PythonModule like `signals.py`. It reads only `lamp_*` / `sig_*` parameters, the Light menu and `look_on`; `cook()` skips those prefixes so generate never recooks. Lamp lights live inside the StreetLights prototypes; the bulb glow is the shared `<root>/Looks/lamp` material.

**Tech Stack:** Houdini 22.0.368 hython, pxr (UsdLux, UsdShade, UsdGeom), PySide (Section HUD), husk Karma CPU/XPU.

**Spec:** `docs/superpowers/specs/2026-12-17-street-signal-lighting-1.59-design.md`

## Global Constraints

- Houdini 22.0.368 only; hython `C:\Program Files\Side Effects Software\Houdini 22.0.368\bin\hython.exe` (or `$HYTHON`).
- Type name `metropolaris::city::1.59`, file `otls/metropolaris_city_1.59.hda`, built only by `hython tools/build_metropolaris.py` (and `tools/build_building.py` for the Building 1.59). Never touch `*_1.58.hda` or any `*_v###.hip`.
- No parameter is renamed or removed. `traffic_glow`, `traffic_spill`, `traffic_light_limit` keep their names, defaults (6, 1, 24) and ranges; only their folder changes.
- New parameter names start with `lamp_` or `sig_`; every one has a label, default, range and help.
- A lighting edit must not change `generate`, `sidewalks` or `optimize` cook counts.
- Menu tokens and `MODES` are append-only (`lookdev` goes last).
- Commits: the repo's configured identity, no trailers, local only (no push, tag or repo creation without the owner).
- Report STATIC / HYTHON / GUI / KARMA separately.

## Review Focus

- Kit street lights (Library assets): prototype roots that are instanceable references; the light must still render (root made non-instanceable) and sit near the head. Test in Task 2.
- Lookdev off, Clay or Zone Plan look: no lamp light or bulb glow unless Lit = Always. Test in Task 2.
- Merge on and off: lights end up in `Tiles/*/Dressing/StreetLights/Prototypes/*` or `Merged/StreetLights/Prototypes/*`, exactly one `Lamp` per prototype. Test in Task 2.
- Traffic Off or Lite (no `Traffic/Spill`, Off-state lamps only): the signal look must cook without errors. Test in Task 3.
- A 1.58 scene with a changed Lens Emission keeps the value on 1.59 (same parameter name, new folder). Test in Task 1.

---

### Task 1: Lighting parameters

**Files:**
- Modify: `tools/build_metropolaris.py` (Lookdev folder near line 987; Traffic group `g_signal_looks` near line 1296)
- Modify: `src/metropolaris.py:13148` (the prefix tuple in `cook()`)
- Create: `tests/validate_lighting.py`

**Interfaces:**
- Produces: parameters on the HDA, in folder Lookdev › Lighting (`FolderParmTemplate("f_lighting", "Lighting")` holding two groups `g_lamps` "Street Lamps" and `g_signal_light` "Traffic Signals"):
  `lamp_on` toggle 1; `lamp_when` menu tokens `auto`/`always`/`never` labels "Night and Dusk"/"Always"/"Never", default `auto`; `lamp_intensity` 1 (0–10); `lamp_exposure` 0 (−5–10); `lamp_color` colour (1,1,1); `lamp_temp_on` 1; `lamp_temp` 3200 (1500–10000); `lamp_spread` 110 (10–180); `lamp_softness` .4 (0–1); `lamp_bulb` 1 (0–10); `lamp_view` toggle 0 "Preview Lights in Viewport"; `lamp_view_limit` int 32 (0–256).
  `sig_on` 1; `traffic_glow`, `traffic_spill` (moved); `sig_exposure` 0 (−5–10); `sig_red`, `sig_amber`, `sig_green` 1 (0–5); `sig_spread` 106 (10–180); `sig_softness` .6 (0–1); `traffic_light_limit` (moved).
  Lamp controls are disabled when `lamp_on == 0`; signal controls when `sig_on == 0`.

- [ ] **Step 1: Write the failing test** (`tests/validate_lighting.py`, H22 hython, header like `validate_signals.py`: install `otls/metropolaris_city_{version}.hda` with `change_oplibraries_file=False`, version from `METROPOLARIS_CITY_VERSION`, default `1.59`; grid city `plan_source="grid", street_pattern="grid", grid_sizex=240, grid_sizey=240, grid_blockx=80, grid_blocky=80, lay_people=0, lay_trees=0, look="night"`)

```python
def folder_of(name):
    ptg, out, t = n.parmTemplateGroup(), [], name
    while True:
        try:
            f = ptg.containingFolder(t)
        except hou.OperationFailed:
            return out
        out.append(f.label())
        t = f
NEW = ["lamp_on","lamp_when","lamp_intensity","lamp_exposure","lamp_color","lamp_temp_on","lamp_temp","lamp_spread",
       "lamp_softness","lamp_bulb","lamp_view","lamp_view_limit","sig_on","sig_exposure","sig_red","sig_amber","sig_green",
       "sig_spread","sig_softness"]
for k in NEW + ["traffic_glow","traffic_spill","traffic_light_limit"]:
    assert n.parm(k) or n.parmTuple(k), k
    assert "Lighting" in folder_of(k) and "Lookdev" in folder_of(k), (k, folder_of(k))
assert n.evalParm("traffic_glow") == 6 and n.evalParm("traffic_spill") == 1 and n.evalParm("traffic_light_limit") == 24
assert n.parm("lamp_when").evalAsString() == "auto" and n.evalParm("lamp_temp") == 3200 and n.evalParm("lamp_spread") == 110
n.stage()
counts = lambda: [n.node(k).cookCount() for k in ("generate","sidewalks","optimize")]
before = counts()
for k, v in (("lamp_intensity", 2.), ("sig_red", 2.), ("traffic_glow", 3.)):
    n.parm(k).set(v); n.stage()
assert counts() == before, (counts(), before)
print("OK lighting parameters in Lookdev > Lighting, lighting edits never recook the city")
```
Check `hcheck api hou.ParmTemplateGroup.containingFolder` before running.

- [ ] **Step 2: Build the current tree and run it**
Run: `& $HYTHON tools/build_metropolaris.py; & $HYTHON tests/validate_lighting.py`
Expected: FAIL `AssertionError: lamp_on`

- [ ] **Step 3: Add the parameters** in the builder with the existing `flt`/`num`/`menu`/`group`/`folder`/`off_unless` helpers; take the three `traffic_*` templates out of `g_signal_looks` unchanged and into `g_signal_light`. `lamp_color` is a `hou.FloatParmTemplate(..., 3, look=hou.parmLook.ColorSquare, naming_scheme=hou.parmNamingScheme.RGBA)`. Add `"lamp_", "sig_"` to the `startswith((...))` tuple at `src/metropolaris.py:13148`.

- [ ] **Step 4: Rebuild and run**
Run: `& $HYTHON tools/build_metropolaris.py; & $HYTHON tests/validate_lighting.py`
Expected: `OK lighting parameters ...`

- [ ] **Step 5: Run the signal suite** `& $HYTHON tests/validate_signals.py` → its OK line (moved parameters still read).

- [ ] **Step 6: Commit** `tools/build_metropolaris.py src/metropolaris.py tests/validate_lighting.py` — "1.59: Lookdev > Lighting parameters for lamps and signals".

### Task 2: The lighting stage and lamp lights

**Files:**
- Create: `src/lighting.py`
- Modify: `tools/build_metropolaris.py:1458-1461` (new node), `:1478` (append `src/lighting.py` to the PythonModule after `signals.py`)
- Modify: `src/metropolaris.py:14072` (dev exec of `lighting.py` after `signals.py`)
- Test: `tests/validate_lighting.py`

**Interfaces:**
- Produces in `src/lighting.py` (module scope shares `metropolaris.py` globals: `Sdf`, `Gf`, `UsdGeom`, `UsdLux`, `UsdShade`, `LOOKS`):
  - `LAMP_BASE = 1000.0` (SphereLight intensity at Intensity 1; Task 6 calibrates it), `LAMP_GLOW = 5.0` (bulb emission at Bulb Glow 1, the 1.58 night window value).
  - `light_parms(node) -> dict`: every `lamp_*` / `sig_*` value plus `look`, `look_on`, `city_root`, `cam_prim`, `traffic_start`; `lamp_color` as a 3-tuple, menus as tokens.
  - `lamp_lit(P) -> bool`: `lamp_on` and (`lamp_when == "always"` or (`lamp_when == "auto"` and `look_on` and `look in ("dusk", "night")`)).
  - `bulb_point(stage, proto) -> Gf.Vec3d`: local position. A descendant Mesh whose name or bound material name contains `lamp`, `bulb` or `glass` wins: centre x/z of its bound, min y − 0.05. Else the prototype bound: x = max x − 0.3 when the x extent exceeds 1 m, else centre x; y = max y − 0.35; z = centre z.
  - `lamp_prototypes(stage, root) -> list[Usd.Prim]`: prototype prims of every active `StreetLights` PointInstancer under `root/Tiles/*/Dressing` and `root/Merged`.
  - `author_lamps(stage, root, P) -> int`: per prototype, set instanceable False if set, define `<proto>/Lamp` SphereLight (radius .15, `normalize` False, translate `bulb_point`, rotateX −90, ShapingAPI cone angle `lamp_spread / 2`, softness `lamp_softness`), intensity `LAMP_BASE * lamp_intensity`, exposure, color, enableColorTemperature, colorTemperature, attributes `mp:role` = `street`, `mp:fixture` = prototype path; `SetActive(lamp_lit(P))`. Then `<root>/Looks/lamp/surface`: `inputs:emission` = `LAMP_GLOW * lamp_bulb` if lit else 0, `inputs:emission_color` = `lamp_color × UsdLux.BlackbodyTemperatureAsRgb(lamp_temp)` (temperature on) or `lamp_color`. Returns the prototype count.
  - `cook_lighting(lop)`: `P = light_parms(lop.parent())`, `stage = lop.editableStage()`, returns early without a city prim; calls `author_lamps`, then (Task 3) `author_signal_look`, then (Task 4) `author_lamp_preview`.

- [ ] **Step 1: Write the failing tests** (append to `validate_lighting.py`)

```python
s = n.stage()
root = "/World/City"
for merge in (0, 1):
    n.parm("merge_on").set(merge); s = n.stage()
    protos = m.lamp_prototypes(s, root)
    assert protos and all(str(p.GetPath()).startswith(root + ("/Merged/" if merge else "/Tiles/")) for p in protos)
    lamps = [p.GetChild("Lamp") for p in protos]
    assert all(l and l.IsA(UsdLux.SphereLight) and l.IsActive() for l in lamps)
    assert len({str(p.GetPath()) for p in protos}) == len(protos)
lamp = UsdLux.SphereLight(lamps[0])
assert abs(lamp.GetIntensityAttr().Get() - m.LAMP_BASE * 2.) < 1e-3      # lamp_intensity 2 from Task 1
pt = m.bulb_point(s, protos[0])
assert abs(pt[0]-1.625) < .01 and abs(pt[1]-7.57) < .01 and abs(pt[2]) < .01   # built-in head: x 1.3-1.95, y 7.62
n.setParms(dict(lamp_temp=2850, lamp_spread=80, lamp_softness=.35, lamp_exposure=1.5)); s = n.stage()
L = s.GetPrimAtPath(lamps[0].GetPath())
assert L.GetAttribute("inputs:colorTemperature").Get() == 2850 and L.GetAttribute("inputs:exposure").Get() == 1.5
assert abs(L.GetAttribute("inputs:shaping:cone:angle").Get() - 40) < 1e-4 and abs(L.GetAttribute("inputs:shaping:cone:softness").Get() - .35) < 1e-4
glow = lambda: s.GetAttributeAtPath(root + "/Looks/lamp/surface.inputs:emission").Get()
assert glow() == m.LAMP_GLOW
for look, when, lit in (("day","auto",False), ("dusk","auto",True), ("clay","auto",False), ("day","always",True), ("night","never",False)):
    n.setParms(dict(look=look, lamp_when=when)); s = n.stage()
    assert s.GetPrimAtPath(lamps[0].GetPath()).IsActive() == lit and (glow() > 0) == lit, (look, when)
n.setParms(dict(look="night", lamp_when="auto", look_on=0)); s = n.stage()
assert not s.GetPrimAtPath(lamps[0].GetPath()).IsActive()
n.parm("look_on").set(1)
# kit lamp: an instanceable referenced prototype still gets a rendered light
from pxr import Usd
k = Usd.Stage.CreateInMemory()
pi = UsdGeom.PointInstancer.Define(k, "/World/City/Tiles/T/Dressing/StreetLights")
proto = k.DefinePrim("/World/City/Tiles/T/Dressing/StreetLights/Prototypes/kit")
UsdGeom.Cube.Define(k, "/Src/pole").CreateSizeAttr(1.)
proto.GetReferences().AddInternalReference("/Src"); proto.SetInstanceable(True)
pi.CreatePrototypesRel().SetTargets([proto.GetPath()])
assert m.author_lamps(k, "/World/City", m.light_parms(n)) == 1
assert not proto.IsInstanceable() and proto.GetChild("Lamp").IsA(UsdLux.SphereLight)
print("OK lamp lights in every StreetLights prototype, Lit follows the Light menu, kit prototypes lit")
```

- [ ] **Step 2: Run** `& $HYTHON tests/validate_lighting.py` → FAIL `AttributeError: ... lamp_prototypes`
- [ ] **Step 3: Implement** the Interfaces above in `src/lighting.py`; builder: `lighting = sub.createNode("pythonscript", "lighting")`, input `signals`, python `hou.pwd().parent().hdaModule().cook_lighting(hou.pwd())`, `over.setInput(0, lighting)`.
- [ ] **Step 4: Rebuild and run** → both OK lines.
- [ ] **Step 5: Commit** "1.59: lighting stage, an instanced light in every street lamp".

### Task 3: Signal look on top of cook_signals

**Files:** Modify `src/lighting.py`; Test `tests/validate_lighting.py`

**Interfaces:**
- Produces: `author_signal_look(stage, root, P) -> None`. Gains by state `{"Red": sig_red, "Amber": sig_amber, "Green": sig_green}`; `on = sig_on`.
  - Lens (render): for each state under `<root>/Traffic/Lamps/Prototypes/<State>/Model/_materials/<State>`, multiply the authored `Karma.inputs:emission` by gain×on and set `Emission.inputs:scale` to match (keep alpha 1).
  - Lens (guide): `<root>/Traffic/Lamps/Prototypes/<State>/Guide/Looks/<State>/mtlx.inputs:emission` × gain×on; `preview.inputs:emissiveColor` × gain×on.
  - Spill: every DiskLight under `<root>/Traffic/Spill`: `inputs:exposure` = `sig_exposure`, cone angle `sig_spread / 2`, softness `sig_softness`, every `inputs:color` time sample multiplied by the gain of the state whose `_SIGNAL_COLORS` entry it matches (nearest), `mp:role` = `signal`, `mp:fixture` = prim name; `<root>/Traffic/Spill` inactive when `sig_on` is 0.
  - Missing prims are skipped (Traffic Off or Lite).

- [ ] **Step 1: Failing test**

```python
n.setParms(dict(traffic_mode="standard", traffic_start=1001, traffic_end=1100, traffic_light_limit=4, sig_red=2., traffic_glow=6.))
s = n.stage(); T = root + "/Traffic"
red = s.GetAttributeAtPath(T + "/Lamps/Prototypes/Red/Model/_materials/Red/Karma.inputs:emission")
assert red and abs(red.Get() - 12.) < 1e-4
spill = [p for p in s.GetPrimAtPath(T + "/Spill").GetChildren() if p.IsA(UsdLux.DiskLight)]
assert spill and all(p.GetAttribute("mp:role").Get() == "signal" for p in spill)
n.setParms(dict(sig_exposure=2., sig_spread=90., sig_softness=.2)); s = n.stage()
d = s.GetPrimAtPath(spill[0].GetPath())
assert d.GetAttribute("inputs:exposure").Get() == 2. and abs(d.GetAttribute("inputs:shaping:cone:angle").Get() - 45.) < 1e-4
c = d.GetAttribute("inputs:color"); t = c.GetTimeSamples()
reds = [c.Get(f) for f in t if c.Get(f)[1] < .1 and c.Get(f)[0] > .5]
assert reds and all(abs(v[0] - 2.) < 1e-3 for v in reds)
n.parm("sig_on").set(0); s = n.stage()
assert not s.GetPrimAtPath(T + "/Spill").IsActive() and s.GetAttributeAtPath(red.GetPath()).Get() == 0
for mode in ("off", "lite"):
    n.setParms(dict(traffic_mode=mode, sig_on=1)); s = n.stage(); assert not n.node("lighting").errors(), mode
print("OK signal gains, exposure, cone and Enabled over the 1.58 signal look; Off and Lite cook")
```
- [ ] **Step 2: Run** → FAIL on `abs(red.Get() - 12.)` (6 ≠ 12).
- [ ] **Step 3: Implement** `author_signal_look`; call it from `cook_lighting`.
- [ ] **Step 4: Rebuild, run** `validate_lighting.py` and `validate_signals.py` → OK lines.
- [ ] **Step 5: Commit** "1.59: signal colour gains, spill exposure and cone in the lighting stage".

### Task 4: Viewport light preview

**Files:** Modify `src/lighting.py`, `src/signals.py:339-345`; Test `tests/validate_lighting.py`; scratch husk check.

**Interfaces:**
- Produces in `signals.py`: `shot_eye(stage, node, root, time, fallback_points) -> Gf.Vec3d` — the camera logic now inline at `signals.py:339-345` (cam_prim, else `<parent>/Cameras/Street`, else the mean of `fallback_points`); `cook_signals` calls it.
- Produces in `lighting.py`: `author_lamp_preview(stage, root, P, node) -> int`. When `lamp_view` and `lamp_lit(P)`: world positions of all visible StreetLights instances (instancer xform × `positions` + rotated `bulb_point` of its prototype), the `lamp_view_limit` nearest to `shot_eye(...)` get plain SphereLights `<root>/Lighting/ViewLamps/L<i>` with the lamp settings and `purpose` = `proxy`. Returns the count; 0 and no prim otherwise.

- [ ] **Step 1: Failing test**

```python
n.setParms(dict(traffic_mode="off", lamp_view=1, lamp_view_limit=5)); s = n.stage()
v = s.GetPrimAtPath(root + "/Lighting/ViewLamps")
assert v and len(v.GetChildren()) == 5 and all(UsdGeom.Imageable(p).GetPurposeAttr().Get() == "proxy" for p in v.GetChildren())
n.parm("lamp_view").set(0); s = n.stage(); assert not s.GetPrimAtPath(root + "/Lighting/ViewLamps")
print("OK viewport preview lamps: nearest N, proxy purpose")
```
- [ ] **Step 2: Run** → FAIL `assert v and ...`.
- [ ] **Step 3: Implement**; move the camera block into `shot_eye`.
- [ ] **Step 4: Rebuild, run** `validate_lighting.py`, `validate_signals.py` → OK.
- [ ] **Step 5: KARMA check** (scratch, reuse `scratchpad/instlight/make.py` + `mean.py`): a ground plane with 9 instanced lamps and the same 9 as `purpose = proxy` plain lights; husk CPU render mean must equal the instanced-only render within 1 %. If Karma renders proxy lights, Ruling: keep the preview and make the `lamp_view` help say "viewport only: turn off before rendering". Record the outcome in `docs/DECISIONS.md`.
- [ ] **Step 6: Commit** "1.59: preview the nearest lamp lights in the viewport".

### Task 5: Lookdev Section HUD

**Files:**
- Modify: `src/section_huds.py:9-12` (`SECTIONS`, `SECTION_LABELS`, `SECTION_MODE`, `_SECTION_OF` gain `lookdev`; add `lookdev_hud_state(node) -> dict`)
- Modify: `src/city_state.py:27-58` (`MODES`, `LABELS`, `RAIL`, `RAIL_LABELS`, `KEYS` `lookdev="L"`, `SECTION_MODES`), `_shud_model` (lookdev branch), `_section_do` (lookdev branch)
- Modify: `src/section_hud_overlay.py` `_build_inspector` (lookdev branch), `src/hud_overlay.py` `hud_icon` (`lookdev`: a lamp post)
- Modify: `tools/build_metropolaris.py:353` and `:1089` (`m_IA_MODES` + label "Lookdev" last)
- Test: `tests/validate_shortcuts.py`, `tests/validate_lighting.py`

**Interfaces:**
- `lookdev_hud_state(node) -> {"bar": [{"tool": t, "label": l, "active": bool}] for the Light menu tokens day/dusk/night/haze/clay/plan, "lookdev": {"lamps": [(parm, label, value, lo, hi)], "lamp_on": bool, "lamp_when": str, "lamp_color": (r,g,b), "signals": [(parm, label, value, lo, hi)], "sig_on": bool, "lamp_view": bool}, "status": "LOOKDEV / <LIGHT> / lamps <Lit label>"}`. Lamp rows: intensity, exposure, temp, spread, softness, bulb. Signal rows: traffic_glow, traffic_spill, sig_exposure, sig_red, sig_amber, sig_green, sig_spread, sig_softness.
- HUD actions to `_section_do` (sec `lookdev`): `("tool", tool=<look token>)` sets `look`; `("set", key=<parm>, value=<number>)` sets that parameter after checking `key` is a `lamp_*`, `sig_*` or `traffic_glow/spill/light_limit` name (else `ValueError`); `("toggle", key=lamp_on|sig_on|lamp_view)`; `("when", value=auto|always|never)`; `("color", value=(r,g,b))`. Each inside `hou.undos.group("Metropolaris Lookdev")`.
- Overlay: one collapsible group per section; each row a label and a `QDoubleSpinBox` (`keyboardTracking(False)`, range from the row) that calls `on_action("set", key, value)` on `editingFinished`; a swatch button opening `QColorDialog` for `lamp_color`; three-way buttons for Lit.

- [ ] **Step 1: Failing tests.** `validate_shortcuts.py`: add `"l"` to the not-pressed loop string, then `assert press(keys["lookdev"]) and node.parm("ia_mode").evalAsString() == "lookdev"` after the Edit Mode presses. `validate_lighting.py`, under an offscreen `QApplication` like `validate_shortcuts.py` lines 120-126:

```python
n.parm("ia_mode").set("lookdev")
model = state._shud_model("lookdev")
assert [b["tool"] for b in model["bar"]][:3] == ["day","dusk","night"] and model["lookdev"]["lamps"][0][0] == "lamp_intensity"
state._section_do("set", key="lamp_intensity", value=3.); assert n.evalParm("lamp_intensity") == 3.
state._section_do("tool", tool="dusk"); assert n.parm("look").evalAsString() == "dusk"
try: state._section_do("set", key="seed", value=1); raise SystemExit("seed accepted")
except ValueError: pass
hud = module["SectionHud"](view, state._section_action); hud.update("lookdev", model)
boxes = hud.inspector.findChildren(widgets.QDoubleSpinBox); assert len(boxes) == 14
print("OK Lookdev HUD: model, actions, widgets")
```
(the harness copies the `state` setup of `validate_shortcuts.py` lines 18-55 and 118-126.)
- [ ] **Step 2: Run both** → FAIL (`KeyError: 'lookdev'`).
- [ ] **Step 3: Implement** the Interfaces.
- [ ] **Step 4: Rebuild, run** `validate_shortcuts.py`, `validate_lighting.py`, `validate_zoning.py`, `validate_pull_assets.py` (they build `SectionHud`) → OK lines.
- [ ] **Step 5: Commit** "1.59: Lookdev viewport HUD for lamps and signals". GUI look and feel stays unverified for the owner.

### Task 6: Karma calibration and the Manhattan check

**Files:** Modify `src/lighting.py` (`LAMP_BASE` only); private master `h22/Manhattan/Latest/metropolaris_manhattan_live_v010.hip` (new, from v009, never over it); `docs/DECISIONS.md`.

- [ ] **Step 1:** husk CPU and XPU render of the grid test city at Night, camera `/World/Cameras/Street`, lamps on vs `lamp_on` 0, 320×180, 16 samples. Expected: street mean brighter with lamps on; no husk errors. Pick `LAMP_BASE` so a lamp-lit pavement pixel is around 0.18 linear at Exposure 0 (one value; record it).
- [ ] **Step 2:** In hython, load v009 with City 1.59 (swap the node type via `changeNodeType` on a copy saved as v010), Night: time a `lamp_intensity` edit (Expected: under 2 s, generate cook count unchanged), render one Karma XPU frame to `renders/` (private, not committed).
- [ ] **Step 3:** Commit `src/lighting.py docs/DECISIONS.md` in the trunk ("1.59: lamp intensity calibrated in Karma"); v010 stays a private master file.

### Task 7: Docs, demo and release preparation

**Files:** `README.md` (What's new in 1.59), `docs/CHANGELOG.md`, `docs/STATUS.md` (claim line → this work; next steps), `docs/HANDOFF.md`, `docs/REFERENCE.md` (Lookdev › Lighting table), `tools/make_release.py` (`notes()` for 1.59, `UPDATE_SOURCE` → `https://github.com/abdulkarimnoah01/Metropolaris_Cities/releases/latest/download/`), `tools/release.py` (`REPO = "abdulkarimnoah01/Metropolaris_Cities"`), `tests/validate_release.py` (expect 1.59 HDAs and `launchers/Open Lighting Demo.cmd`), new `h22/metropolaris_lighting_v001.hip` from a script `tools/make_lighting_demo.py` (grid city at Night, Lookdev HUD tool, `$HIP/../otls/metropolaris_city_1.59.hda`), new `launchers/Open Lighting Demo.cmd` (copy of the signals launcher pointing at the new scene).

- [ ] **Step 1:** Write the demo script and launcher; run `& $HYTHON tools/make_lighting_demo.py` → the scene opens and cooks in a fresh hython without errors.
- [ ] **Step 2:** Docs and release tool edits; `python -I tools/bump_version.py --check` → all files follow 1.59.
- [ ] **Step 3:** `& $HYTHON tools/run_suites.py` → every suite passes (the owner said Codex runs suites for its own work only; this is Claude's release, so run it).
- [ ] **Step 4:** Commit locally ("1.59: docs, lighting demo, release tools point at Metropolaris_Cities").
- [ ] **Step 5 (owner's go required):** ask the owner, then create the public repo `abdulkarimnoah01/Metropolaris_Cities`, push `main` with full history, `tools/release.py build` and `publish`, install with `install.ps1` and validate in a fresh hython; add a final README note on `metropolaris-city` pointing to the new repo. Alternative to offer at that point: rename `metropolaris-city` on GitHub, which keeps history, stars and the 1.58 Update button working through GitHub's redirect.
