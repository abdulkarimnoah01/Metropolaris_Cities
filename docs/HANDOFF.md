# Metropolaris 1.60 · Houdini 22 · 18 December 2026

## Manhattan Aerial v012 · public daylight scene

Start with [Aerial v012](../h22/Manhattan/Aerial/metropolaris_manhattan_live_v012.hip).
Select **/stage/Metropolaris** and open **Lookdev & Atmosphere → Lookdev** or **F6 → L**.
This public daylight layout uses the 27 mm Midtown camera and the current parameter folders.
It keeps 46 library entries, 126 overrides, the 920-person target, proxy boxes for editing and
Fast Preview. Supply the licensed kits locally for render models. The dusk study remains in v009.

The public scene comes from v008 via tools/make_aerial_preview.py. Use a fresh target for future
versions. tests/validate_aerial.py checks v012 by default, including the street master cycle.
Pass --full for the older v008 lighting and crowds. Package checks cover v008, v009 and v012.

- **STATIC** All 53 demo paths, version checks and 78 Python files passed. No absolute paths in
  either new public HIP. Neither contains a local library root.
- **HYTHON** All 19 suites passed on H22.0.368. v012 cooked in 249 seconds with other tests
  running. Verified 23,143 buildings, 718 drivers, 920 pedestrians, 4,636 visible fixtures,
  eight preview lamps and four signal lights. Toggling the street master and checking frames
  1, 97 and 240 did not recook city generation or sidewalks.
- **GUI** Offscreen HUD tests passed. Live viewport testing is pending.
- **KARMA** Prior CPU lighting passes are documented below. No new render of the public layout.

## Lookdev lighting masters · 1.60 development

In **Lookdev & Atmosphere → Lookdev** or **F6 → L**, **Sun / Dome** controls just the built-in
environment. **Street Lights & Signals** mutes bulb glow, direct lights, lenses and spill without
changing lamp schedules, channel settings or traffic. **Windows & Signs** has its own switch.
It defaults on, so older scenes saved with City Lighting off may need this switched off too.

The Manhattan KitBash Root spare parameter preserved a stale parameter layout. The preview
builder now restores the current definition's folders and reinserts the root control. Existing
versioned HIPs are unchanged. Use the HUD for older layouts where new parameters appear at the
bottom. A new local study has the refreshed layout and keeps Fast Preview enabled.

- **STATIC** Parsed 78 Python files. Version, 51-scene demo layout and diff checks passed.
  Only the development City HDA changed among tracked HIPs and HDAs.
- **HYTHON** H22.0.368 lighting, signals, karma, plan and shortcuts suites passed. Reopened
  a temporary v008 conversion with both masters under Lookdev and the Karma controls under
  Render & Sample. A private v011 to v012 layout refresh preserved 623 parameter values.
  The v012 output retained 46 library entries. A street off/on cycle took preview lamps and
  signals from 8/4 to 0/0 and back to 8/4. Sun and sky stayed present and generate cooked once.
- **GUI** Offscreen Qt button clicks passed, including restoring mixed channel settings.
  Live Solaris viewport not tested.
- **KARMA** CPU, Render v001 at dusk, 320 × 180. Street only gave nonzero street and signal
  light groups and zero sun and sky. Environment only gave the reverse. XPU and full release
  validation were not run for this change.

## Manhattan · using a local asset library

The public Manhattan Aerial scenes intentionally ship with an empty **KitBash Root**. In a local
working copy, point this parameter on **/stage/Metropolaris** at the parent of the Manhattan,
Tokyo and london kitbash folders. Keep the saved Match selection. Deploy replaces those assignments.
The root enables both library models and landmarks. Use **Default + Proxy** for editing and
**Default + Render** with Karma CPU to view the actual building models. Keep any relinked scenes,
models, renders and caches outside the public checkout.

- **HYTHON** A local v009-based study resolved all 46 library entries and seven landmarks.
  The 23,143 massing instances used 39 distinct models, 2,506 original and 20,637 reduced render
  references. All referenced files existed. No generated fallbacks. The ten requested tower
  variants were present. No changes to the shared HDA or public HIPs.
- **KARMA** A 960 × 540 dusk CPU render showed 877 distinct nonzero building IDs in frame,
  including all ten requested tower variants. Karma flagged non-indexed string ID primvars
  as a performance concern. A daylight copy with a 27 mm aerial camera retained the same per-model
  counts and rendered a 1152 × 648 preview via the USD Render ROP with CPU and OIDN. Preview resolution
  and sampling changes were in memory only. **GUI** No interactive render-purpose test.
- **STATIC** The relinked files and verification reports are outside Git. Leave KitBash Root empty
  in publicly distributed studies and document the required local step for artists.

## Manhattan Aerial v009 · viewport recovery

Start with [Manhattan Aerial v009](../h22/Manhattan/Aerial/metropolaris_manhattan_live_v009.hip)
for interactive editing. The v008 session showed command buffer failure -4, an NVIDIA driver
event and a Windows graphics timeout (141). Houdini was still running. The logs did not establish
whether direct lights, crowd load or another GPU issue triggered the timeout.

- v009 uses the existing City 1.60. Fast Preview removes direct lights from street fixtures and
  caps nearby direct lamps at eight and signal spill at four. Bulbs stay emissive. Pedestrian
  population uses a target of 920 with capsule guides. v008 retains full lighting and Whole City.
  Use a separate render copy for full direct lighting. Fast Preview changes Karma output too.
- Rebuild using tools/make_aerial_preview.py with an unused target. Validate with
  tests/validate_aerial.py for v009 or add --full for v008.
- **STATIC** Both Python files parsed. Version and 51 tracked demo paths passed. The additional
  local v009 archive passed portable HDA path, demo index and private-path checks.
- **HYTHON** H22.0.368 v009 reopened and cooked in 155 seconds. Counted 4,636 visible street
  fixtures with no instanced lamp lights, eight direct street lights, four signal lights,
  920 pedestrians, 718 drivers and 23,143 buildings. Cameras, IDs, library and 126 overrides
  were retained. Frames 1, 97 and 240 kept the generation and sidewalk cook counts stable.
- **GUI** No live viewport retest after the timeout. **KARMA** No v009 render.
  No changes to HDA files, installed preferences, drivers or the v008 scene.

## Manhattan Aerial v008 and independent lighting

Open [Manhattan Aerial v008](../h22/Manhattan/Aerial/metropolaris_manhattan_live_v008.hip) in H22.
Select `/stage/Metropolaris`. Under **F6 → L**, switch **Sun / Dome**, **Street Lights & Signals**
and **Windows & Signs** independently. Lamps default to Always. The optional Night and Dusk
schedule reads the selected mode even with Sun / Dome off. Signals still follow Standard traffic. Fast Preview bounds both direct light pools.

- v008 migrates the public v007 snapshot to the external City 1.60 HDA. It preserves the three cameras,
  46 library entries, 126 overrides and the KitBash Root control. Keep `midtown_public=v007` for the
  existing snapshot reader. The new scene starts at dusk with full lights and in-memory traffic and crowds.
  Display `/stage/Aerial_Layout`. It preserves the harbor and proxy purpose without the old daylight or
  render settings overrides. Render_Aerial uses the HDA's 1920 × 1080 settings and Midtown_Aerial camera.
  Connect local licensed kits for final buildings. They are excluded from this public project.
- **STATIC** New HDA and HIP paths checked. No embedded definition in v008, no private paths detected
  in the new scenes. Released scenes and HDAs were preserved. All 77 Python files parsed.
  Demo layout checked 51 scenes. The local H22 package check verified 347 project files and 409 ZIP entries.
- **HYTHON** H22.0.368 passed the lighting suite with all eight switch combinations, plus Karma,
  signals, Plan, shortcuts, Building, zoning, crowd agents, crowds, planting and traffic, Pull Assets,
  paving, road fit, roadways, industrial, OSM adaptation, Midtown v004 and Aerial v008. Aerial took
  162 s to evaluate here. It produced 23,143 buildings, 718 drivers, 38,085 Whole City pedestrians and
  36 signal lights. This differs from the historical v007 notes by 54 buildings. The public snapshot
  and authored parameters were retained. The city and sidewalk cook counts held across frames 1, 97 and 240.
- **GUI** Offscreen Qt HUD clicks passed. Live Solaris appearance and FPS still need artist review.
- **KARMA** Render v001 at 320 × 180, City Lighting off, street and signal lighting on. CPU and XPU
  produced zero sun and sky red channels, nonzero street and signal red channels, and whole building IDs.
  No full Manhattan beauty render or licensed library load. This is a main branch update. No new tag or installer release.

## Render & Sample in City 1.60 development

Open [Render v001](../h22/Look_Publish/metropolaris_render_v001.hip) in a fresh Houdini 22 session.
Select `/stage/City` → **Render & Sample**, then use **Render to Disk** on `/stage/Render_City`.
The demo saves Street at 1280 × 720 with full lighting. [Controls and pass names](REFERENCE.md#render--sample-in-city-160).
Use `tools/make_render_demo.py` in fresh hython to create another demo at an unused path.

- City 1.60 embeds `src/karma.py`. The switch after overrides bypasses both the editable native
  `karma_settings` LOP and `city_aovs`. When enabled, use `/Render/Metropolaris`. The native product
  carries the selected additional passes and retains per-frame paths. Rendering changes do not
  require rebuilding city geometry. Camera-driven LOD and ID primvar tagging can update Optimize.
- The master switch defaults on. Disable it for a studio setup. Only one active City should own
  the shared path on a stage. Existing ID and lighting toggles moved to this section. The ID toggle
  still supplies primvars for external renderers. Building numbers follow lot order. Use named
  Cryptomattes or the published legend for identification.
- **STATIC** Version check, 75 Python parses, whitespace and 48 tracked demo paths passed. Also
  checked both new HIP archives separately for relative HDA paths, index entries and private paths.
  Staged and local City HDA hashes matched. Released HDAs and HIPs are unchanged.
- **HYTHON** H22.0.368 passed validate_karma, validate_lighting, validate_signals, validate_plan and
  validate_midtown. The new suite covers CPU and XPU settings, AOV combinations, recovery while
  typing a camera path, external settings bypass, USD publish and cook counts. Advanced edits
  persisted after save and reopen. Render v001 reopened with its ROP connected and full lighting.
  Midtown took 265 s for the first stage evaluation on this machine. Six frame changes kept
  generator and sidewalk cook counts at one each.
- **KARMA** The demo ROP rendered frame 1 at 320 × 180 in memory on CPU (2 primary samples)
  and XPU (8 path traced samples). OpenImageIO found 38,597 and 38,067 nonzero building pixels
  respectively, no fractional values in any of the four ID passes, four Cryptomatte manifest
  names and nonzero sun, sky, lamp and signal groups. These were smoke renders. Atmosphere
  layers, denoising, animation and final-resolution image quality were not render-tested.
- **GUI** Live testing of the floating native parameter pane and viewport FPS remains open.
  No release build or publication. The version stays at 1.60 for review.

## Lookdev in City 1.60 development

Open [Lighting v002](../h22/Look_Publish/metropolaris_lighting_v002.hip) via **launchers/Open Lighting Demo.cmd**.
Select **/stage/Lighting**, press Enter over Solaris, then **F6** and **L**. Toggle **Fast Preview** in
the HUD or under Lookdev → Lighting → Street Lamps. The demo starts in preview. New nodes default to full lighting.
Preview keeps emissive bulbs and lenses with up to eight street lights and four signal lights.
Lower limits still apply. Distance uses the shot camera, the Street camera or the mean fixture position.
**Turn off Fast Preview and Viewport Lights before final renders.** Both affect the USD stage seen by Karma.

For a 1.59 scene with a numeric cell error such as Lookdev 32,-16, save a working copy and restart H22
with 1.60 installed. Use **Metropolaris → Move Scene Nodes to the Newest Version** and review the
list, since this can upgrade other nodes too. The loader keeps valid lot and district settings.

- A 1.59 Lookdev click fell through to Density Paint. The numeric cell broke the next authored_load.
  Lookdev and Traffic now pass pointer events back to Solaris before terrain, picking and paint.
  Only Height and Density can write numeric factors. The loader skips legacy numeric grid factors
  on read and the next authored edit serializes clean data. Other malformed overrides still fail validation.
- Traffic signals store the shared phase clock and up to 128 nearby fixtures. The signal_look node
  applies emission and spill without rebuilding meshes or labels. Lamp edits reuse the signal stage.
  Preview reuses bulb coordinates and computes transforms once per instancer. Lighting edits refresh
  the section HUD without rebuilding Plan overlays.
- **STATIC** Version checks, 72 Python files, whitespace, portable demo references, 49 scene paths
  and installed HDA hashes passed. Released HDAs and HIPs remain unchanged.
- **HYTHON** H22.0.368 passed lighting, signals, shortcuts, Plan, roadways, zoning and Building.
  Building reported the known export_file construction warning. The export test passed.
  Reproduced the 32,-16 error on 1.59 and recovered it in memory via the menu migration code with
  lamp, density, lot and district values intact. Reopened v002. Switching between preview and full
  changed 8 street lights and 4 signals to 74 and 36. During 32 preview edits, generation, paving,
  optimization, traffic, crowds and signal geometry cook counts stayed at one.
  Median edit times in ms for 1.59 / 1.60 full / 1.60 preview were 31.8 / 5.3 / 11.1 for lamp intensity,
  126.5 / 36.5 / 15.3 for spill and 132.9 / 38.3 / 15.7 for lens emission. Red gain measured
  30.5 / 38.7 / 15.6. These short stage evaluation samples include machine load.
- **GUI** Offscreen Qt control clicks and simulated viewport events passed. Live FPS unmeasured.
- **KARMA** The later Render & Sample pass above tested full lighting with both preview options off.
  Full release validation and packaging remain pending.

## Metropolaris 1.59 · Street and traffic lighting · Houdini 22 · 17 December 2026

[Lighting v001](../h22/Look_Publish/metropolaris_lighting_v001.hip) is the grid city at Night with Standard traffic; render the Street camera with Karma. See the [controls](REFERENCE.md#street-and-traffic-lighting-159).

- `src/lighting.py` is embedded in City after `signals.py` and runs in the `lighting` node after `traffic_signals`. It reads only `lamp_*`, `sig_*`, the Light menu and `look_on`; `cook()` skips those prefixes. One SphereLight per StreetLights prototype lights every lamp of that model (Karma CPU and XPU, docs/DECISIONS.md); the bulb glow is `<root>/Looks/lamp_bulb`, bound only to the lamp heads (the car lenses keep `<root>/Looks/lamp`). The light is named `mp_Lamp` so a kit child named Lamp survives. `cook_signals` still reads Lens Emission and Light Spill; `lighting` applies the colour gains and the spill cone on top.
- The Lookdev Section HUD (`lookdev_hud_state`, `lookdev_do` in `src/section_huds.py`, `_build_lookdev` in `src/section_hud_overlay.py`) writes only Lookdev > Lighting and the Light menu.
- Build the demo with `tools/make_lighting_demo.py` in fresh hython with the checkout on HOUDINI_PATH and an unused HIP path. `tests/validate_lighting.py` covers parameters, lamps, signals, the viewport preview and the HUD.

## 1.58 · Signals


Open **launchers/Open Signals Demo.cmd** (it opens the demo from the folder above it). The launcher sets the Houdini search path for this process only. [Signals v002](../h22/Traffic_Crowds/metropolaris_signals_v002.hip) includes 86 drivers, 80 pedestrians and 36 heads. Display Review_Cameras and choose /World/Cameras/Sign or /World/Cameras/Head. Frames 1, 73, 121 and 289 show green, amber, red and green again. See the [controls and Plan changes](REFERENCE.md#signals-and-street-names).

- The 1.58 release includes City and Building, the Signals demo, the launcher and the complete runtime signal asset. Building generation is unchanged. The original working file and its geometry layer are unnecessary at runtime.
- `tools/prepare_signals.py` takes the original asset folder in hython. It builds four reusable parts, a look layer and 16 maps in assets/traffic. Keep these with the HDAs. Build the City from tools/build_metropolaris.py and use tools/make_signal_demo.py with an unused HIP path and the checkout on HOUDINI_PATH. Manual library installs can record an absolute path in the HIP.
- `src/traffic.py` maps the painted span to the lane, reserves a crossing and uses the shared phase clock. `src/signals.py` is embedded in City and runs after crowd_preview. The older signal instances are masked. Built-in signal hardware follows the visible approach list. Street name and light changes leave the traffic cache intact.
- **STATIC** Use git diff --check, compile src, tests and tools, then run tests/validate_release.py with the path to the prepared archive folder.
- **HYTHON** Run `hython tests/validate_signals.py` and the 13 H22 regression scripts with METROPOLARIS_CITY_VERSION=1.58. The signal test covers queues, amber decisions, 25 fps timing from frame 1001, direct light colors, naming, merge modes and Plan tabs. The rebuilt Midtown v004 test passed with 19,121 buildings, 718 drivers, 920 pedestrians, 202 heads and 57 sidewalk modules. Generator and sidewalks cooked once across six scrub frames. The portable v002 demo opened directly in fresh hython. Both USD layers and all 16 referenced maps resolved locally.
- **KARMA CPU** Rendered green with Reed Ave lettering and checked amber and red close-ups. **GUI** Houdini 22.0.368 opened the v001 study with the Sign camera showing the green lens at frame 1. No stage node errors or warnings. XPU was not tested.

Older release and development notes: [RELEASES.md](RELEASES.md).

## Moving between PCs

For development, clone the public repository into a separate folder on each PC.

```powershell
git clone https://github.com/abdulkarimnoah01/Metropolaris_Cities.git
cd Metropolaris_Cities
git remote -v
git status --short
git pull --ff-only origin main
```

Before switching PCs, update this handoff, run the checks below, review the diff and stage only intended
public files. Commit and push to public main when authorized. On the other PC pull from a clean checkout
and compare `git rev-parse HEAD`. Resolve divergent work before continuing. Never force a sync.
The release ZIP is a snapshot. Its project root is `payload/`. Installed copies have no Git history.
For this snapshot use tag v1.46. Public main may have newer changes.
Read AGENTS.md, README.md and docs/DECISIONS.md in the project root before editing.

## 1. What Metropolaris is

Procedural cities for Houdini Solaris, shipped as two digital assets that share one version number:

| Asset | Type name | Context | What it does |
|---|---|---|---|
| City | `metropolaris::city::1.46` | LOP | Builds a whole city as USD: plan (grid patterns, drawn curves, GeoJSON, Blueprint), terrain, roads, blocks, lots, buildings, street dressing, lookdev, atmosphere, camera culling / LOD, publish. |
| Building | `metropolaris::building::1.46` | SOP | One detailed building from native SOP nodes and one VEX layout wrangle; exports one USD per building for the city's Asset Library. |
| Atmosphere layer | `metropolaris::atmolayer::1.46` | SOP | Internal to the city (one instance per atmosphere layer and LOD tier), stored in the city's HDA file. A copy of the NIMBUS volume chain, built by `tools/build_atmosphere.py`. |

Files: `otls/metropolaris_city_1.46.hda`, `otls/metropolaris_building_1.46.hda` (Houdini 22.0.368) and the same names
in `h20.5/otls/` (built with Houdini 20.5.445). Older public builds stay in `otls/` for the older scenes; never
rebuild them. Houdini 21.0 is untested.

### Traffic 1.40

The Traffic LOP sits after atmosphere and before overrides. `src/traffic.py` is appended to the city PythonModule. The generator publishes the final road geometry and lane profiles in `metropolaris:trafficRoads`; it skips all `traffic_*` controls. `road_lanes` supplies offsets to the vehicle scatter, street paint and directed graph. Traffic authors stronger shot samples on the existing Vehicles instancers and phase-colored lamps under `Traffic/Lamps`. `traffic_pick_positions` keeps viewport hit tests at the displayed frame and edits at the source placements. A content-keyed shot layer stays in memory or in `traffic_cache`. See sections 110 to 113 and `tools/build_traffic_demo.py`.

### Where the project stands

- **1.46** includes the integrated planner and the Edit Mode shortcuts in all four new H22 demos. Run the validation commands below against the matching build.
- **1.44** introduced viewport-local Edit Mode. The detailed notes below refer to that release.

- **1.43** shipped Manhattan Live and a shared style across all six viewport HUDs. See `tools/build_midtown.py` and `tests/validate_midtown.py`. The public demo has its own cached paving layout. The full local editable HIP still needs GUI startup profiling.
- **1.42** shipped Crowds (C). `src/crowds.py` handles sidewalk routes, signal and vehicle checks, demand zones and shot caches. See `docs/CROWDS.md` and `tests/validate_crowds.py`.
- **1.41** shipped road wear, wetness, tracks, parking paint and optional detailed sidewalks. Detailed paving uses a downstream LOP.
- **1.40** shipped Traffic (J) with Off, Lite and Standard. Advanced and Hero remain deferred.


## 2. Setup and validation

Use the H22 installer or point HOUDINI_PATH at this checkout for the current process. Use one copy at a time.
Public scenes sit in topic folders of `h22/` and reach the sibling folders through `$HIP/../../` (`$HIP/../../../` in case-study
folders such as `h22/Manhattan/Live`); `tools/move_scene.py` moves a scene and shifts those paths. For additional scenes using
`$HIP/<folder>`, run `powershell -File tools/link_h22.ps1` once in the checkout. Keep generated caches local.
Use Houdini 22.0.368 for the checks below. Open the Manhattan Live scene in H22.

```powershell
python tools/run_suites.py                  # every tests/validate_*.py with H22 hython; logs in cache/suites/
python tools/run_suites.py road_fit plan    # only the suites a change touches
python tools/bump_version.py --check        # builders and suite defaults agree with VERSION
```

The full City suite (`validate_metropolaris.py`, 11k lines) is still in the private master at 1.46 and is being
brought up to date separately; `validate_building.py` is here and passes on 1.58.

## 3. How the city HDA works

### The network inside the HDA

```
generate (Python LOP: cook)  ->  sidewalks  ->  optimize (Python LOP: cook_optimize)  ->  atmo_merge  ->  atmosphere (Python LOP: cook_atmosphere)  ->  traffic  ->  crowds  ->  crowd_preview  ->  traffic_signals  ->  overrides  ->  output0
                                                                          ^         ^
                                         atmo_import (SOP Import, no input)         atmo_looks (Material Library: Pyro shaders)
                                                 ^
                                         atmo_net (SOP network): IMPORT (lopimport of generate, static) -> UNPACK, FIELD, POOL,
                                         per layer and tier SRC_<l>[_mid|_far] -> L_<l> (atmolayer asset) -> PATH_ -> ON_ -> MERGE -> OUT
```

Each node reads only its own class of parameters, so an edit re-cooks the least it can:

- `generate` calls `cook(lop)`: reads every parameter except `OPTIMIZE_ONLY`, `UI_ONLY`, `atmo_only()`, `traffic_*` and `crowd_*` names into a
  dict `P`, loads libraries / Deploy snapshot / plan features, then `build(stage, feats, P)`.
- `optimize` calls `cook_optimize(lop)`: only `OPTIMIZE_ONLY` (camera culling, LOD, proxy Display, viewport proxy,
  instancer merge). The frame is read only while the camera matters.
- `atmosphere` calls `cook_atmosphere(lop)`: only the Atmosphere tab (`atmo_only()`); binds looks, loads caches,
  Global Atmosphere, Display modes, LPE tags and AOVs.

### The module

`src/metropolaris.py` (about 9,000 lines, 326 functions) is embedded as the HDA's PythonModule. Everything except the
`cook*` functions, publish helpers and UI callbacks is pure `pxr` + numpy, so tests call `build()` directly and compare
with the HDA's output. Main entry points (line numbers drift, grep for `^def name`):

| Function | Role |
|---|---|
| `DEFAULTS` | The pure-API defaults. New features are off here; the HDA's parameter defaults turn them on. |
| `build(stage, feats, P)` | The generator: plan -> blocks -> lots -> buildings -> tiles under `/World/City/Tiles/T_xxx_zzz/`, tile and street caches. |
| `cook`, `cook_optimize`, `cook_atmosphere` | The three Python LOPs (above). |
| `optimize`, `view_proxies`, `merge_instancers` | Camera culling, LOD (`LOD_DIST`, `LOD_VERSION`), proxy displays. |
| `authored_*` | Pure edits of the `authored` JSON parameter (everything the artist draws: cells, districts, roads, stamps, overrides, edits, site, dress, palettes, lookdev). `authored_load` / `authored_dump` read and write it canonically. |
| `blueprint_commit`, `blueprint_*` | Blueprint panel actions: every edit goes through `blueprint_commit()` (Live Edits, or proposals in the `blueprint` parm). |
| `lot_index`, `explain_lot`, `accepted_index`, `locate` | The record of what was built (kept with the tile cache), for picking, explaining and change impact. |
| `publish_stage`, `publish_version`, `blueprint_publish` | Classic publish and the versioned Blueprint publish (`<dir>/<name>/v###/` + manifest.json, checked by `publish_verify`). |
| `deploy_press`, `deploy_models` | 1.27 Deploy: a snapshot of the Asset Library in the node. |
| `atmo_*` | 1.28 atmosphere: recipes, sources, field, shot LOD tiers, caches, presets, emitters, publish. |
| `install_parm_panel`, `install_legend`, `install_blueprint_panel` | UI installers called from OnCreated / OnLoaded (no-ops without UI). |

Other source files and the HDA section each becomes:

| File | Section | Role |
|---|---|---|
| `src/city_state.py` | `ViewerStateModule` | Interactive Mode viewer state (one state name per version). Modes in `MODES`, retired ones in `RETIRED`. |
| `src/library_panel.py` + `src/metropolaris_library.py` | `LibraryPanel.py` | Asset Library Python panel above the parameters, plus `LegendLabel`. `metropolaris_library` holds `CATEGORIES`, `TYPES`, `asset_placement`; the city runs it through `library_module()`. |
| `src/blueprint_panel.py` | `BlueprintPanel.py` | The floating Blueprint window (steps Boundary ... Publish). |
| `src/legend_overlay.py` | `LegendOverlay.py` | The colour legend drawn in the Scene Viewer. |
| `src/hda_update.py` | `update.py` (both HDAs) | The Update button and the Metropolaris menu. |
| `src/building_layout.vex` | inside the building SOP | The building's layout wrangle. |
| `tools/build_metropolaris.py` | everything else | Builds the HDA: parameter interface (helpers `flt`, `menu`, `folder`, `group`, `layer`, `hide_unless`...), the internal network, callbacks, sections, the demo plan. |

### Parameter classes (the most important rule set)

| Class | Where | Read by | Use it for |
|---|---|---|---|
| (default) | `DEFAULTS` + `build_metropolaris.py` | `generate` | Anything that changes the city. |
| `OPTIMIZE_ONLY` | set in `metropolaris.py` | `optimize` | Applied after the tile caches: camera, LOD, display. Changing the LOD generator bumps `LOD_VERSION`. |
| `atmo_only(name)` | predicate (`atmo_*` names, fog names) | `atmosphere` | Atmosphere tab. Never read by `generate`. |
| `UI_ONLY` | set in `metropolaris.py` | no node | Brush sizes, tool fields, panel state: changing them never cooks. |
| `RULE_PARMS` | tuple | rule presets | Parameters saved / loaded by the Rules tab. |

Interactive Mode groups tools into Plan / Layout, Key Zones, Vegetation, Atmosphere, Traffic and Crowds.
See `src/section_huds.py` and `src/section_hud_overlay.py` for the section controls.
Keep `traffic_*` and `crowd_*` edits downstream in `cook_traffic` and `cook_crowds`.
The sidewalks LOP caches the layout and render mesh by road geometry, focus area and width.

### Stage layout and conventions

- Y-up, metres, east = +X, north = -Z. Library models: base centred on the origin, street front faces +Z.
- `/World/City/Tiles/T_xxx_zzz/{Terrain,Water,Transport,Blocks,Structures,Dressing}`; unit-cube PointInstancers per
  material; materials in `/World/City/Looks`, bound on tile scopes; proxy guides in `/World/City/View`.
- `/World/Atmosphere/{Sources,Field,<Layer>[Mid|Far],Looks,Fog,FogVolume,View}`; `/World/Cameras/Shot_<name>`.
- Building SOP output: primitive `name` = material (`wall trim glass frame metal shop door sign awning roof wood`).

### Update and releases

`src/hda_update.py`: an installed copy (VERSION.json) updates from
`https://github.com/abdulkarimnoah01/Metropolaris_Cities/releases/latest/download/` (1.58 and older: the archived `metropolaris-city`) (`version.json` + zip, checksum checked);
a git checkout pulls fast-forward only, reloads and installs new HDA files. Then it moves scene nodes to the newest
version. `installer/install.ps1` installs to `%LOCALAPPDATA%\Metropolaris\versions\<ver>` and writes
`packages/metropolaris.json` for each Houdini 22 / 20.5 prefs folder.

## 4. Rules every agent follows

These come from `AGENTS.md` and the owner; the reason is given where it is not obvious.

1. **Edit `src/` or `tools/build_*.py`, then rebuild. Never hand-edit an HDA.** The build scripts are the source.
2. **A released version is frozen.** Version 1.46 is frozen. Never
   rebuild a released `.hda`; never overwrite a `*_v###.hip`, save the next version.
3. **New features are off in `DEFAULTS`.** Tests compare HDA output with direct `build()` calls; the HDA turns the
   feature on through its parameter default.
4. **Put each parameter in the right class** (table above). A brush setting that is not in `UI_ONLY` makes every
   stroke re-cook the city.
5. **Every new layer gets** its own random stream `random.Random("%s:<tag>:%s" % (seed, id))` (so it never shifts
   another layer's choices), an entry in `LOD_DIST`, a key in the street cache `skey` if it is street-level, and
   `STATIC_DRESSING` if it lives under `Dressing/` and does not depend on massing.
6. **One way per task.** Grep for an existing helper before writing one; fold overlapping features instead of adding
   a second path (the owner removed duplicates in 1.26 / 1.27).
7. **Never invent `hou`, `pxr`, VEX or Qt APIs.** Check with a short hython snippet. Many node methods are on
   `hou.OpNode`, not `hou.Node`.
8. **Report validation at its real level:** STATIC (parsed / compiled), HYTHON (headless run), GUI (seen in the
   interactive app). Say "not run" when nothing ran.
9. **Run the suites the change touches before every commit** (`python tools/run_suites.py <names>`), docs-only
   included, and all of them for a release. Houdini 22 only.
   The suites have wall-clock asserts (`cold < 6` ...): rerun on an idle machine, or set `METROPOLARIS_TEST_SLOW=2`,
   before calling a timing failure a regression.
10. **Commit locally. Push, tag, merge to `main` or release only when the owner asks.** Commit messages are plain
    prose, one subject line, without automated co-author trailers.
11. **Never commit** generated output (`usd/`, `renders/`, `cache/`, `geo/`, `publish/`, `release/`), reference images
    (`images/`), backups, or the owner's untracked scenes and folders.
12. **Record each non-obvious finding as one line in `docs/DECISIONS.md`** (dated, with the version).
13. **Ask before** installing packages, changing Houdini prefs or global settings.
14. **Back up a HIP or HDA once before modifying it** (not a numbered series).
15. Parameters, menus and tokens are saved in scenes: never rename or renumber them. Add instead; hide retired ones
    (1.27 kept `library_csv`, `bank`, `tags_*` hidden and read only while Deploy is off).

## 5. Adding a feature: the recipe

1. Agree on the design with the owner for changes larger than a fix.
2. Start the next version if the current one is released (section 6).
3. Write a focused test under `tests/` and reproduce the issue. Prefer pure calls when possible.
4. **Implement in `src/metropolaris.py`.** Pure code with a `DEFAULTS` entry (off); an `authored_*` function if the
   artist draws it; the class (`UI_ONLY`, `OPTIMIZE_ONLY`, `atmo_only`) for every new parameter; the rule-5 items for a
   new layer.
5. **Add the interface in `tools/build_metropolaris.py`**: the parameter with label, default (the "on" value), range
   and help, in the right tab and folder; callbacks call `hou.phm()` / `node.hdaModule()` functions and fail safely
   (raise `hou.NodeWarning` / `hou.NodeError` from cook code, never let a callback traceback reach the artist).
   Viewer-state tools go in `src/city_state.py`, Blueprint steps in `src/blueprint_panel.py`.
6. **Rebuild and run both suites** on H22, then the 20.5 build and suites. Fix the root cause of any failure.
7. **Check what only the GUI can show** (layouts, viewer states, panels, the viewport) if the owner wants it, in a
   scene that is not a versioned demo, and say what was and was not seen. The viewport renderer may be Karma XPU,
   which never draws guide prims: switch to Houdini GL / VK to see guides.
8. **Demo**: a new `tools/build_<name>_demo.py` writing `metropolaris_<name>_v001.hip` (refuses if it exists).
9. **Docs**: `README.md` (user-facing section and status), `AGENTS.md` (the feature's function and parameter names,
   the test section, the demo command), `docs/DECISIONS.md` (findings), and this file's "where the project stands".
10. **Commit locally**, one commit per reviewable step. Release only when the owner asks (section 6).


## 6. Starting a version and releasing it

1. `python tools/bump_version.py <next>` right after a release: VERSION, both builders and the suite defaults.
   Rebuild both HDAs into the new file names with `tools/build_metropolaris.py` and `tools/build_building.py`.
2. Work, commit, `python tools/run_suites.py` (all suites) before the release commit.
3. `python tools/release.py build` from a clean tree: zip from a detached worktree, `validate_release.py`.
4. Show the owner the version, tag and notes. Only after their go: `python tools/release.py publish` (tag, push,
   GitHub release as Latest, published zip checksum, `install.ps1 -Quiet` here, smoke cook in a fresh hython).
5. Update docs/STATUS.md, CHANGELOG and docs/RELEASES.md.

## 7. Gotchas that cost time before

The full list is `docs/DECISIONS.md`; these bite most often:

- A `Usd.Stage` made in a temporary expression dies at once and can crash hython: keep it in a variable.
- Publish with `UsdUtils.FlattenLayerStack`, not `stage.Flatten()` (inflates references into meshes).
- Houdini ignores per-instance displayColor under a bound material: colour variation is per prototype or material.
- Karma: `DistantLight` needs `inputs:normalize = 1`; `KarmaSkyDomeLight` needs `renderlightgeo = 1`.
- HDA icons: the section must be `Icon.png`, referenced as `opdef:/<type>?Icon.png`.
- Changing a menu parameter's default flips every open node still at the default; saved HIPs keep their value.
- `metropolaris:camera` is nested customData (a `:` nests): write it after the city's `metropolaris` dict.
- A playbar range change dirties no node; the atmosphere sources record their frame range and are re-cooked on Save /
  Regenerate All (and by a playbar callback in the GUI).
- `hou.playbar.addEventCallback`, Qt panels, viewer states and the legend overlay exist only with a UI: guard them
  (`hou.isUIAvailable()`, `METROPOLARIS_NO_PARM_PANEL`) so hython tests run.
- The legend overlay and the panels are installed once per session; a session that loaded an older version first
  keeps the older code unless the installer replaces it (`install_legend` does since 1.28).
- The Houdini GL / VK viewport draws volumes at raw VDB density and ignores the Pyro material; judge the atmosphere
  in Karma.
- Git Bash rewrites `/World/...` arguments: set `MSYS_NO_PATHCONV=1` for husk, and give husk Windows-style paths.
- A modal dialog in a live Houdini session (the Update button's confirmation, for example) blocks any remote bridge
  until someone answers it.
