# Metropolaris 1.58 · Signals · Houdini 22 · 16 December 2026

Open **Open Signals 1.58.cmd** from the folder containing otls. The launcher sets the Houdini search path for this process only. [Signals v002](../h22/metropolaris_signals_v002.hip) includes 86 drivers, 80 pedestrians and 36 heads. Display Review_Cameras and choose /World/Cameras/Sign or /World/Cameras/Head. Frames 1, 73, 121 and 289 show green, amber, red and green again. See the [controls and Plan changes](REFERENCE.md#signals-and-street-names).

- The 1.58 release includes City and Building, the Signals demo, the launcher and the complete runtime signal asset. Building generation is unchanged. The original working file and its geometry layer are unnecessary at runtime.
- `tools/prepare_signals.py` takes the original asset folder in hython. It builds four reusable parts, a look layer and 16 maps in assets/traffic. Keep these with the HDAs. Build the City from tools/build_metropolaris.py and use tools/make_signal_demo.py with an unused HIP path and the checkout on HOUDINI_PATH. Manual library installs can record an absolute path in the HIP.
- `src/traffic.py` maps the painted span to the lane, reserves a crossing and uses the shared phase clock. `src/signals.py` is embedded in City and runs after crowd_preview. The older signal instances are masked. Built-in signal hardware follows the visible approach list. Street name and light changes leave the traffic cache intact.
- **STATIC** Use git diff --check, compile src, tests and tools, then run tests/validate_release.py with the path to the prepared archive folder.
- **HYTHON** Run `hython tests/validate_signals.py` and the 13 H22 regression scripts with METROPOLARIS_CITY_VERSION=1.58. The signal test covers queues, amber decisions, 25 fps timing from frame 1001, direct light colors, naming, merge modes and Plan tabs. The rebuilt Midtown v004 test passed with 19,121 buildings, 718 drivers, 920 pedestrians, 202 heads and 57 sidewalk modules. Generator and sidewalks cooked once across six scrub frames. The portable v002 demo opened directly in fresh hython. Both USD layers and all 16 referenced maps resolved locally.
- **KARMA CPU** Rendered green with Reed Ave lettering and checked amber and red close-ups. **GUI** Houdini 22.0.368 opened the v001 study with the Sign camera showing the green lens at frame 1. No stage node errors or warnings. XPU was not tested.

## Release 1.57 · Roads and infrastructure · Houdini 22 only · 16 December 2026

City 1.57 embeds the roadway generator and HUD.
Building 1.57 follows the City version with unchanged building logic. Existing releases and scenes are preserved.
Start with [the demo](../h22/metropolaris_roadways_v001.hip) and the [Roads guide](REFERENCE.md#roads-and-infrastructure-in-city-157-houdini-22).
Select `/stage/Roadways`, press Enter over Solaris and choose Plan / Layout → Roads → Infrastructure.
Display Review_Cameras for the Interchange, Merge, River and Overview views. Play frames 1–120.
Use `tools/make_roadway_demo.py` in a fresh H22 hython session with an unused output path to build another demo.

- `src/roadway_hud.py` provides Plan, 2.5D and 3D drafts, snapping, handles and warnings. Apply writes
  an undoable edit in the existing authored roads array. A converted generated road shadows its source until removed.
- `src/roadways.py` resolves editable spines, directional ramps, six interchange presets and custom turns,
  banked decks, five bridge structures and finishes. Attached endpoints follow host stations.
  The City authors per-road USD under `Tiles/<tile>/Transport/Roadways` with render and proxy geometry
  and instanced supports. Terrain, unprotected sites, vegetation, streetscape and both sidewalk paths
  account for roadway footprints. Explicit connections in the traffic data distinguish merges from overpasses.
- The per-road USD cache is independent of the city tile cache. A lighting edit rebuilt one roadway,
  reused 14 and rebuilt zero city tiles. Alignment changes can invalidate other roads, sites, terrain or traffic.
  This cache operates on whole alignments, not individual spans within one curve.

### Verification

- **STATIC** Compiled all 58 Python files and verified 289 project files and 343 ZIP entries.
  Checked whitespace, compared the
  installed HDAs against the staged build and verified both 1.56 files against the release tag.
- **HYTHON** Houdini 22.0.368 passed `hython tests/validate_roadways.py` on the installed 1.57.
  Covered all seven junction configurations, two existing hosts, bridge styles, profiles, terrain, proxies,
  routing, traffic animation, cache isolation and offscreen controls. A fresh process reopened the saved HIP
  with 67 roads including 11 new alignments, 1,434 buildings, four cameras, detailed stonework,
  all eight ramp routes and 41 vehicle samples. All 13 release suites passed, including road fit, Plan, shortcuts, zoning,
  paving, OSM adaptation, industrial, planting/traffic, pull assets, crowds, crowd agents and Midtown.
  Midtown v004 opened in 116.5 s with 19,121 buildings, 718 drivers and 920 pedestrians.
  Scrubbing kept the generator and sidewalk cook counts at one. Historical full City and Building suites
  are unavailable in this checkout. The portable demo reopened against the isolated public HDA.
  Paving initially failed in the isolated staging folder without textures and passed with the installed layout.
  The existing transient Building export_file construction warning remains. For regression runs set
  `$env:METROPOLARIS_CITY_VERSION = '1.57'` and use the checkout otls folder with its adjacent textures.
- **GUI** Inspected the offscreen 2.5D Qt capture and exercised preview geometry in hython.
  Live Solaris mouse handling, 3D handles, camera framing and Karma appearance still need interactive review.

### Remaining checks

Clearance warnings sample centerlines and approximate building envelopes. Check deck edges, supports,
imported one-way roads and protected lots in 3D. Cloverleaf, Partial Cloverleaf and Trumpet report tight
bends at default settings. Check grade on short approaches. Host pairs work best near perpendicular crossings.
After Apply each junction part is editable independently. Undo and place again for a different whole preset.

## Release 1.56 · 15 December 2026 · Houdini 22 only

City and Building 1.56 are 1.55 plus three changes in `src/metropolaris.py`. Building generation is unchanged.

- **Buildings stay on their lots.** A deployed Library asset was fitted with the Plinth Margin (4 m), so it overhung
  its lot by about a fifth. A deployed asset is now limited to its lot's width and depth. Footprint Cover can still
  stretch it to the lot. Its height scale is unchanged. Any lot a ground road runs into shrinks about its centre until
  it clears the carriageway, down to half size (`lots_off_roads`). A lot still on the road after that is left out.
  Pinned lots and shaped lots are not changed.
- **A partial KitBash Root works.** The portable v007 scene resolves the kit layouts `<root>/Manhattan/Manhattan`,
  `<root>/Manhattan`, `<root>` and every `<root>/<kit>` folder (`kit_file`). A row whose model is missing draws the
  local model of the same type closest in size and keeps the missing model's stem (`asset_stem`), so overrides and
  palettes that name it still draw a model instead of a procedural box. Without this, 1.55 stopped with
  "Missing 29 models" when only the Manhattan kit was present.
- **HYTHON** `tests/validate_road_fit.py` (new) failed on 1.55 and passes on 1.56. On the development workspace the
  Manhattan Live scene with the Manhattan kit cooked without errors under 1.56: buildings crossing street meshes went
  from 3,220 (503 over 50 m²) to 6 (393 m² in all), at 23,143 buildings instead of 23,197 (9 lots trimmed,
  54 left out). With the Manhattan, NeoShanghai and NeoTokyo gallery models added it drew 0 procedural boxes.
  All twelve Houdini 22.0.368 suites listed in section 2 passed on the public checkout with 1.56 (Midtown 202 s).
- **GUI** Not checked in the viewport or Karma. The 6 remaining overlaps sit on street meshes that are not in the
  ground-road list.

## Release 1.55 · 15 December 2026 · Houdini 22 only

City and Building ship together at 1.55. Building generation is unchanged.
[Plan / Layout](REFERENCE.md#plan-155) groups selection, zoning, roads, buildings,
placement, demolition and railways under Q through U in F6 Edit Mode. The older
tools remain available for existing workflows. Select multiple buildings, edit or
copy properties, replace models, lock selections and transfer eligible parcels to
Zoning. Develop sets occupancy, footprint coverage, subdivisions and floors
independently of the selected zone. Randomize uses a seed and respects protected lots.
The standalone City includes the multi-tile palette fix and public v007 library handling.

- **STATIC** The package requires Plan source and validation, both 1.55 HDAs and
  the public Manhattan v007 project. Only the public HIP and its guide belong in
  the Manhattan demo directory in the archive. All 53 Python files compiled.
  Verified the 279 project files and 332 ZIP entries. The isolated installer
  targeted 22.0 only. The updater accepted 1.54, treated 1.55 as current and
  rejected unsupported Houdini versions and a bad checksum.
- **HYTHON** Houdini 22.0.368 passed all eleven suites listed below, including
  Plan selection, dialogs, parcel reset and tile reuse. Verified the built definitions.
  The Building builder warned about export_file during construction. The completed
  Export USD button wrote a Y-up /Building with ten meshes and eleven materials.
  Midtown v004 passed. The public v007 HIP can warn about a newer City definition
  on load. The installed 1.55 cooked Midtown Aerial with 23,197 building sites
  and 38,085 pedestrians without cook errors or warnings.
- **GUI** No fresh interactive viewport or Karma review for this release. Plan
  dialogs were exercised offscreen. Check F6 selection and the aerial shot in a
  copy of the scene when reviewing the update.

## Manhattan Live v007 · public project · 15 December 2026

Open [the project guide](../demos/Manhattan_Project/Public/README.md) for
Midtown Aerial in Houdini 22. At initial publication the standalone
release was 1.54. The public HIP embeds a scene-specific
City 1.55 development definition, including the multi-tile palette fix.
Both the embedded and released 1.55 support this project. The public scene uses the tracked map, daylight
and Electra. Without a KitBash Root it shows the editable layout with proxy
buildings. With the three local USD galleries, the snapshot resolves 46
models and seven landmark placements. Keep local saves outside Public.

- STATIC — Checked the six-file change, HIP metadata, Git exclusions and
  package contents. Only the project README and portable HIP are eligible
  from this demo folder. The package check covered 275 files and 328 ZIP
  entries. No production HIP, licensed geometry, cast, caches or renders
  are distributed.
- HYTHON — H22.0.368 passed the Plan, zoning, paving, OSM adaptation,
  industrial, planting and traffic, asset pull, shortcut, crowd, agent and
  Midtown checks using the development build. Reopened the public HIP in
  layout mode and with a local kit root. All 23,197 building IDs, prototype
  names, positions and scales matched the working scene when linked.
  Both modes had 38,085 pedestrians. The historical full City and Building
  suites are absent from this checkout.
- GUI — No live viewport or final Karma comparison for the portable scene.
  The private atmosphere, HDRI and cast are intentionally omitted.

## Release 1.54 · 14 December 2026

**Houdini 22 only until further notice.** Develop, build, test and release with H22.
City and Building 1.54 are the matching release pair. Building generation is unchanged.
The 1.52 and 1.53 milestones below are included in this release. Keep intermediate builds
and private test scenes local. Preserve all published HDAs and versioned HIPs.
The legacy h20.5 tree remains in Git and is excluded from the installer ZIP.
The updater accepts only 22.x. See [Crowds](CROWDS.md) for artist controls.

- **STATIC** Verified the 27-file change list, Python compilation, HDA hashes and
  private identifier checks. The candidate passed validate_release with 273 packaged
  project files and 326 ZIP entries. An isolated installer check with 20.5, 21.0, 22.0
  and 23.0 directories registered only 22.0. No user installation or preference changes.
- **HYTHON** Houdini 22.0.368 passed all ten checks in Setup and validation, including
  the new synthetic rig and preview tests. Midtown opened in 210.8 s during concurrent
  tests with 19,165 buildings, 718 drivers and 920 pedestrians. Scrubbing six frames
  kept generation and sidewalks at one cook each. Historical full City and Building
  suites are absent from this checkout.
- **HYTHON** Verified the installed HDA sections against the sources. The updater
  recognized the upgrade from 1.51, reported 1.54 as current, and rejected a
  mismatched checksum and non-H22 host versions. The Building builder still warns about
  export_file before its interface is attached. The installed Building export button
  produced a readable USD with ten meshes, material binding and no export warnings.
- **GUI** The live Houdini VK preview and Karma XPU character checks below used the
  development scenes. The release rerun exercised Qt controls offscreen.

## 1.54 · Lightweight character proxies

City 1.54 adds **Crowds → Lightweight Character Proxies** (`crowd_lite`)
and **Lite Proxy** on the Crowds HUD. Off by default. See [Crowds](CROWDS.md).

- A separate Python LOP, `crowd_preview`, sits between Crowds and Overrides. It reads the
  composed skin samples and adds a cached USD layer only when requested. One PolyReduce
  result per character maps original point IDs onto each pose. Proxy meshes use vertex
  colors from diffuse textures or authored colors. Full Render prototypes remain unchanged.
- **STATIC** Source and original private HIP backed up outside Git. Verified Python compilation,
  whitespace, tested HDA copy hashes and original scene hash. No release or packaging changes.
- **HYTHON** 22.0.368 passed validate_crowd_agents, validate_crowds, validate_shortcuts and
  validate_pull_assets with METROPOLARIS_CITY_VERSION=1.54. On an eight-character test grid,
  proxy creation took 0.53 s and cached switches about 0.003 s. The 30-frame preview layer
  exported to 2.23 MB. Switching twice and scrubbing four frames kept generation, traffic
  and crowd simulation at one cook each. These measurements cover cooking, not drawing.
  A separate H22 process reopened the new HIP and verified the embedded networks, scripts,
  eight character assignments and enabled preview.
- **GUI** A 384-face trial lost a thin limb. The final 650-face target retained the silhouettes.
  Checked all 40 animated proxy meshes and their Render counterparts in the live private
  scene. Houdini VK showed colored characters at street level. For 20,512 pedestrians,
  the instanced triangle total at frame 1002 dropped from 195,902,420 at Render purpose to
  13,322,544 at Proxy purpose. A transient legend message cleared after embedding. New HIP
  saved separately with the toggle enabled. The previous HIP and separate City are unchanged.
- **Limits** Fine facial and fabric detail is approximate. The full shot stays available in
  memory. No claim about viewport FPS or savings relative to generic capsules. Keep all derived
  character meshes, scenes and preview images outside public work.

## 1.53 development · Pull Agents

City 1.53 added the Crowds adapter and embedded src/crowd_agents.py as CrowdAgents.py.
See [Crowds](CROWDS.md) for the supported skeletons and picker.

- Crowds → Pull Agents reads the Asset Library, the active Solaris gallery or a
  specified read-only catalog. The HUD triggers the same picker. The selected paths
  live in `crowd_rigs`, separate from deployment. Static pulls and Electra are retained.
- The adapter samples bound USD skins and preserves shading with material references.
  Idle and four walk phases per character share geometry across the population. The
  adapter tracks source layer modification times. The shot cache distinguishes cast,
  source versions and arm settings. Proxy purpose still uses lightweight guides.
- **STATIC** Backups outside Git, Python compilation, whitespace and tested HDA copy
  hashes passed. Previous City 1.52 and the original private HIP retained their hashes.
  Keep private galleries, derived meshes, renders and scenes outside public work.
- **HYTHON** 22.0.368 passed validate_crowd_agents, validate_crowds, validate_pull_assets
  and validate_shortcuts with METROPOLARIS_CITY_VERSION=1.53. Synthetic clip-free test
  verifies named joints. Offscreen gallery selection verified eight characters, stable
  identity, animation, textures and clearing to Electra without recooking generation.
  Reopened a new private HIP and verified embedded networks and code against the build.
- **GUI** Active City migrated from 1.52 with all previous values intact. The separate
  unused City remains 1.52. A transient legend message during embedding cleared. Live
  Whole City retained 20,512 agents over 30 frames, 5,479 buildings and 8,411 drivers.
  Checked all 40 animated Render prototypes and confirmed textured pedestrians in Karma XPU.
  The initial Karma lineup showed raised forearms. Relaxed Street Arms now follows the
  stride on compatible rigs and can be disabled to keep the native clips.
- **Limits** One skeleton per character, weighted render meshes, referenceable materials,
  no automatic skinning of static assets or per-foot contact solve. Validate new poses and
  character scale before a final shot. Intermediate USD layers can contain licensed geometry.

## 1.52 development · Default Electra agent

The first local development build after v1.51 (f67eeaf) introduced the Electra default.

- **Crowds → Default Agent** (`crowd_agent`) selects Test Geometry Electra by default or
  articulated proxies. Simulation still starts Off. Pulled USD assets win over a custom
  pose library, which overrides the default. The Crowds HUD shows the configured source.
  See [Crowds](CROWDS.md) for the Render and Proxy purpose controls.
- The City builder includes the `crowd_agents/electra` SOP and the source of
  `tools/build_electra.py` as Electra.py. The SOP verb poses the installed character
  without changing the scene or FPS. No character geometry is shipped. The first populated
  cook prepares shared poses in memory. Static uses a single mesh. Animated shots store
  idle and four offset walks on the instancer prototypes. The shot cache key includes the
  agent choice. Local USDC caches now contain geometry for the default agent. Keep them private.
- **STATIC** Backed up edited files outside the checkout. Python compilation and whitespace
  checks passed. Tested and copied City HDAs have matching SHA-256 hashes.
- **HYTHON** 22.0.368 passed validate_crowds, validate_pull_assets and validate_shortcuts
  with METROPOLARIS_CITY_VERSION=1.52 and Building 1.51. Verified static and animated poses,
  Proxy and Render purposes, disk cache reopen and separation, and 19,747 Whole City agents
  in 11.6 s. A separate procedural library bake and override/reset passed at 30 fps from
  frame 1001. First animated switch to built-in Electra took 3.56 s on the test grid.
- **GUI** Offscreen Qt verified the four Motion labels and shortcut controls. Migrated
  a private 1.50 scene in live H22 to a new HIP outside Git. No existing parameter values
  changed. The City cook reported no errors or warnings, with 5,479 buildings, 8,411 drivers
  and 1,200 Intelligent agents over 30 frames. All five Render meshes animated. A transient
  legend message during definition loading cleared and the new viewer state entered successfully.
  Proxy remained enabled. Karma appearance is unreviewed. Electra uses a simple display color.
- **HYTHON** Reopened the new HIP separately and verified the embedded City and Atmosphere
  networks and code against the tested 1.52 HDA. **STATIC** Original HIP hash unchanged.

## Release 1.51 · Whole City crowds

Houdini 22 only. City and Building 1.51 are new files in `otls/`; 1.50 is untouched. See [Crowds](CROWDS.md#populate-the-whole-city-151).

- **Crowds → Population → Whole City** (`crowd_fill`, `crowd_density`; HUD buttons Target / Populate City, `crowd_populate`)
  fills all sidewalks by density, weighted by the generator's `metropolaris:walkDemand` field (`walk_demand`,
  `PEDESTRIAN_DEMAND`) and the hour (`crowd_hour_factor`). `crowd_city_count`, `crowd_demand`, `crowd_pose_table` and
  `crowd_poses` are in `src/crowds.py`; `crowd_motion` yields numpy arrays.
- **HYTHON** H22 passed validate_crowds (new Whole City checks) with METROPOLARIS_CITY_VERSION=1.51.
- **GUI** The HUD buttons are checked offscreen only. No 20.5 build of 1.51.

## Release 1.50 · 14 December 2026

City and Building 1.50 ship in otls and h20.5/otls. Building keeps its 1.49 behavior.
The City builder embeds src/zoning_hud.py in ViewerStateModule. The installer includes
the workspace source and regression test. See [Zoning Mode](REFERENCE.md#zoning-mode-in-150).

- Enter the City state, click Zoning or use F6 then W. The two drafting views use a
  cached Qt map of generated parcels and simplified massing. 3D uses the Solaris viewer
  and temporary geometry drawables. Selection, polygon edits, palette changes and ratio
  previews stay local until Apply. Leaving the tool discards uncommitted work.
- Keep parcel_zones and zone_types in Authored City Data. Use the same parcel ID for a
  frontage lot and its smaller infill lots. Keep legacy cell and district inputs underneath.
  Locked or individually edited lots protect the whole parcel. The original families still
  drive Match and materials. Custom types select a subset of available City building models.
  The tile Massing instancer also carries planningZones for artist labels on edited tiles.
- Cache pristine massing before per-building edits. On a planner-only cook, reuse unchanged
  lot results and copy unaffected USD tile specs with their pick records, counts and
  atmosphere inputs. Account for grass pads, vegetation and Key Zone scatter across tile
  boundaries. Tile-local instancers are batched, so changed tiles still assemble their
  other instances. Global indexing, downstream optimization and composition still run.
  Other layout changes invalidate this fast path. Cache scope remains the most recent cook.
- **STATIC** Backed up sources and private inputs outside Git. Verified source compilation,
  whitespace and build copy hashes. Private scene, embedded build, gallery, logs and images
  are excluded from public work. No change to released HDAs or example HIPs.
- **STATIC** The release candidate passed validate_release with 295 tracked project files
  and 349 ZIP entries. The Windows installer registered both builds under isolated temporary
  roots. The public package requires the zoning HUD and regression test alongside both HDA pairs.
- **HYTHON** Verified the installed definitions and embedded code against the candidate on
  both hosts. The updater recognized 1.50 from 1.49 and reported 1.50 as current. H22 accepted
  a matching archive and rejected a deliberately mismatched checksum. Both Building cooks
  passed despite the builder's known temporary export_file reference warning.
- **HYTHON** Houdini 22.0.368 and 20.5.445 passed validate_zoning, validate_shortcuts,
  validate_paving, validate_industrial, validate_osm_adapt, validate_planting_traffic,
  validate_pull_assets and validate_crowds. Use METROPOLARIS_CITY_VERSION=1.50 and
  METROPOLARIS_OTLS_DIR set to each build directory with Building 1.50. H22 Midtown v004
  passed in memory in 111.6 s with 19,165 buildings, 718 drivers and 920 pedestrians.
  Scrubbing left generator and paving at one cook each. The separate historical full suites
  are absent from this checkout.
- **HYTHON** Private H22 OSM benchmark copy had 5,305 indexed parcels, 5,487 picks and
  26 tiles. Preview of 425 parcels with 609 buildings kept the generator cook count unchanged.
  One park change touched one lot and two tiles in 4.60 s, clearing it restored all picks in
  4.26 s. These are generator timings. The final stage cooked without errors or warnings and
  scrubbing caused no additional generation or paving cooks. A separate three-lot custom
  assignment picked the requested model throughout and changed one tile. Recoloring alone
  regenerated zero lots and zero tiles. Timings depend on machine load.
- **GUI** Offscreen Qt tests passed on both builds. In the H22 GUI process, checked a hidden
  widget with the benchmark layout, a 31-parcel brush preview and construction of native 3D
  drawables. Live viewport depth, user input, undo, DPI scaling and FPS need artist review.
  Connected selection follows neighboring parcels inside a road block. Open layouts fall back
  to road side and row. Source footprints, hand stamps and grass without a buildable parcel
  are outside this editor. Verify IDs after topology changes. Existing asset fit rules may
  stretch models when a restricted library has no proportional fit.

## Release 1.49 · 14 December 2026

City and Building 1.49 ship for Houdini 22.0.368 and 20.5.445. Released definitions and
versioned examples remain unchanged. Use a new City or upgrade a copy of an older node.
See [Advanced City Plan](REFERENCE.md#advanced-city-plan-in-149) and
[Street trees and lawns](REFERENCE.md#street-trees-and-lawns-in-149).

- Pulled street tree models use the deployed uniform scale before Variation. Remove any
  temporary inverse scale in an upgraded scene. Preserve intentional art direction.
- Generated park pads and terrain subsets share the drawn lawn shader. The Zone Plan
  binding stays separate. Embedded definitions look for the scene's texture folders and
  installed textures. Four generated grass RAT caches were removed from the public index.
  The PNG sources remain. Private scenes, catalogs and embedded builds stay outside Git.

- **Plan → OSM Adaptation → Advanced City Plan** adds local street subdivision after Full's
  repairs. The isolated worker splits at junctions and tests local block cuts against boundaries,
  obstacles and nearby junctions. It reserves tagged roundabout islands. Existing crop links can
  follow the map edge. The generator uses arterial proximity, district parameters, a primary center,
  an optional secondary hub and an industrial fringe. Narrow tower plots can take shops. Large Lot
  Blocks varies frontage and depth independently of the gallery. Original remains the default.
- **STATIC** Backups outside the checkout. Source compilation, git diff --check, private identifier
  checks and both City build copy hashes passed. The original and reference HIPs and original map
  retained their hashes. In the private test, generated lot rectangles showed no overlaps above
  0.08 square metres, intersections with water polygons or crossings of road centerlines.
  These checks do not test detailed model overhangs or sidewalk clearance.
- **HYTHON** 22.0.368 and 20.5.445 passed validate_osm_adapt, validate_industrial,
  validate_planting_traffic, validate_pull_assets and validate_paving with METROPOLARIS_CITY_VERSION
  set to 1.49 and METROPOLARIS_OTLS_DIR pointing at each build. The extended GIS test covers
  automatic zoning, roads, reserved water, roundabout interiors, changing parcel sizes and cache reuse.
  The roundabout test permits frontage outside the ring on an uncropped map.
- **HYTHON** A private H22 copy migrated from 1.33 used the original GIS, no painted edit payload,
  a refreshed project catalog, Match and three Master Park layers. 14 ground components became
  one, 231 loose ends became zero, 98 repairs and 270 secondary streets yielded 3,211 sections.
  The result had 5,487 buildings versus 5,456 in the art-directed reference. 4,882 used regular
  fitting and 605 the stretch fallback. All 309 deployed files resolved. The restored Key Zone
  categories are in a separate project catalog. Smaller models still dominate dense lots.
- **HYTHON** Reopening reproduced the identical lot and road data. The first staged save needed
  the complete Atmosphere definition copied back to Embedded. Sync delayed SOP definitions before
  inspecting their children. Final H22 cook took about 121 seconds including checks, without node
  errors or warnings. Render paving contained 13,181,914 vertices across 154 meshes, proxy 507,961.
  The vehicle and pedestrian populations had 30 moving samples at 25 fps. Four frame changes
  left both generate and sidewalks at one cook each.
- **STATIC** Release candidate verified 289 project files and 343 ZIP entries. A first check
  found the Windows packager rewrote the handoff line endings. Preserve bytes when rewriting
  the archive link. Both installers passed in isolated folders with no user preference edits.
  Package validation now rejects RAT and bytecode files. Staged path and private identifier
  checks passed. Rebuild and validate the committed archive before pushing the tag.
- **HYTHON** Both versions passed the seven shared suites in Setup and validation, including
  shortcuts, Building cook and crowds. The Building builder logged the known temporary export_file
  reference warning. The first tree reset test omitted the library facing offset. Including that
  expected rotation verified position, ID, yaw, model scale and cone reset. The park test checks
  four textures, flat green, Zone Plan and return to Day. A Karma CPU swatch rendered the material
  from a generated park. The historical full development suites are absent from this checkout.
- **HYTHON** H22 Midtown v004 in memory took 290.9 s under concurrent load, with 19,165 buildings,
  718 drivers and 920 pedestrians. Timeline jumps kept both cook counts at one. The final private
  OSM copy reopened with 7,480 street trees across five prototypes, uniform multipliers 0.714–1.286,
  unchanged street and three planting layer position hashes and 18 park meshes bound to the lawn
  with all four textures resolved. No node errors or warnings. The full check took 227 s under
  concurrent load. Scrubbing kept generate and sidewalks at one cook each.
- **GUI** Offscreen picker tests passed. Live UI, viewport FPS, model repetition, inferred
  connections, close-up Karma paving and other imported cities still need artist review.
  Keep inferred road and zoning settings editable. Do not claim geographic reconstruction or
  guaranteed two-way traffic routing. Test a copy before changing topology on an edited node.

## Release 1.48 · 13 December 2026

City and Building 1.48 ship for Houdini 22.0.368 and 20.5.445. This release includes the local
1.47 development work. The versioned HIPs remain on their original definitions. Create a new City
or change a copy of an existing node to 1.48. Keep private benchmarks and galleries off GitHub.

- **Automatic sidewalks** now cover the full level GIS network, including distant batched roads.
  Stonework uses render purpose and splits into 200 m meshes on large maps. The viewport keeps
  a single proxy. Focus Area still permits explicit limits. Terrain relief and sloping layouts use
  basic ribbons. Large maps can take longer on first cook.
- **Pull Assets** works independently on Key Zone model layers, Vegetation, Master Park, all 14
  model groups under Dressing → Scatter Layer Assets, and Crowds. Traffic uses the Vehicles choice.
  The existing Key Zone gallery import remains separate. Clear the selection and apply to restore
  the previous query. Decals use textures. Static crowd models follow paths without skeletal motion.
- **STATIC** Source and scene backups were kept outside the checkout. The original private scene
  hash was unchanged. Both public HDA pairs match their tested builds. Only release files belong
  in the package. The staged candidate passed git diff --cached --check and package verification
  for 289 tracked files and 343 ZIP entries. The installer placed both HDA pairs under isolated
  temporary roots. No change to user preferences. Rebuild and check the committed ZIP before upload.
- **HYTHON** Both Houdini builds passed paving, OSM adaptation, industrial Match, planting/traffic,
  Pull Assets, shortcuts and crowds. Offscreen Qt checked both Key Zone HUD rows, per-layer model
  selection, resets, crowd prototypes and catalog isolation. The Building builder emitted its known
  temporary export_file reference warning. Both Building cooks passed. Separate historical full
  City and Building suites were unavailable in this checkout.
- **HYTHON** H22 Manhattan Live v004 switched to 1.48 in memory. The first cook took 195.4 s
  under concurrent load with 19,165 buildings, 2,026 vehicles, 718 drivers and 920 pedestrians.
  Six timeline jumps kept generator and sidewalk cook counts at one. On the two private OSM
  branches, 154 render meshes covered each map. Dense stonework had 12,370,408 vertices versus
  514,990 for the proxy. Both stages cooked cleanly and retained animation through scrubbing.
- **GUI** Live picking, viewport FPS, close-up Karma appearance and very large tiled imports
  still need review. See [the new controls](REFERENCE.md#map-and-scatter-controls-in-148).

## 1.48 · OSM adaptation and connected sidewalks

- **Plan → OSM Adaptation** defaults to Original. Clean + Connect inserts crossing vertices, removes
  duplicate segments and repairs gaps while keeping buildings and paths. Full City Plan also retires
  ground footpaths, enables parcel infill and switches zoning from Off to Automatic for that cook.
  Keep Source Buildings preserves footprint buildings. Use Original to compare the unmodified source.
  Changing topology can change lot IDs. Make a copy before adapting a scene with existing lot edits.
- Connect Gaps Up To defaults to 150 m. Zero disables automatic gap links. Link Crop Exits is a
  separate Full option for georeferenced rectangular downloads with coverage and origin metadata.
  It can add a conceptual perimeter street. Disable both controls to retain intentional dead ends.
  Ground repairs exclude tagged grade separations, avoid water, reserved land, rail and retained
  building buffers and can leave ends open. One connected ground graph does not guarantee every
  one-way driving route. Only loaded detail tiles are adapted. Frozen Blueprint plans bypass import.
- **Plan → Connect Roads** or **Road → Draw → Connect Roads** selects a two-click tool.
  In Edit Mode (F6), snap to two ground streets. Red points show open ends. The second click
  commits through Road Draw as one undo step. Esc cancels. Choose Bridge for water crossings.
- The adapter runs src/osm_adapt.py via the same isolated, checksum-pinned GEOS runtime as
  paving. The generate LOP caches normalized results by source content and options. The adapted
  features feed PLAN, parcels, editing, traffic and paving. Inspect metropolaris:adaptation on
  the city root for the import statistics before interactive edits.
- **STATIC** Backed up source and the private scene. Verified the original HIP hash and both
  local 1.48 City binaries against their tested builds. git diff --check passed.
- **HYTHON** H22.0.368 and H20.5.445 passed tests/validate_osm_adapt.py (including simulated
  viewer picks, obstacles, closed loops, mode changes and distant paving), validate_industrial.py,
  validate_planting_traffic.py, validate_paving.py and validate_shortcuts.py.
  Set METROPOLARIS_OTLS_DIR to the intended build folder
  and METROPOLARIS_CITY_VERSION to 1.48 for the version-aware tests.
  The private H22 raw benchmark went from 14 ground components and 231 loose ends to one
  component and zero loose ends with 98 links and a perimeter. The already connected map kept
  5,456 placements and needed no repairs. Both stages reopened cleanly, with animated vehicles
  and crowds and no generate or sidewalk recook during the frame jumps.
- **GUI** Offscreen Qt shortcut tests passed. Live picking, artist review of inferred links,
  close-up Karma shading, and performance on larger tiled maps remain unverified.

## 1.47 development · Vegetation layer assets and traffic timing

- In Vegetation, **Pull Assets** opens the library for one scatter layer. Filter, check models and
  choose **Apply to layer**. Clear the selection and apply to restore automatic Park type matching.
  The HUD, Plantings and Master Park parameters use the same picker. Layers store independent USD
  paths and reuse deployed models where available. A choice does not retag the library or redeploy
  the city. Keep referenced files accessible on both PCs. Missing files are skipped during cooking.
- Traffic now authors the scene time code rate like Crowds. With the USD default of 24 fps, samples
  authored at 1001 in a 25 fps scene first appeared at 1042.71. Bumped the traffic cache key to 6.
- **STATIC** Rebuilt only the two development City HDAs and compared their hashes to the tested builds.
  Released files remain unchanged. Keep the private map, preview, catalog and embedded scene off GitHub.
- **HYTHON** H22.0.368 and H20.5.445 passed tests/validate_planting_traffic.py and
  tests/validate_industrial.py with the corresponding 1.47 builds. An H22 offscreen Qt test exercised
  search, multi-selection, a second independent tree layer, Master Park and both HUD buttons.
  A private H22 map cook resolved 5,456 buildings and three vegetation prototype sets. At 25 fps
  both vehicle and pedestrian positions had 30 samples on frames 1001–1030. Four frame jumps
  left the generate and sidewalks cook counts unchanged.
- **GUI** Live interaction, viewport quality and final rendering still need artist review.
  No release or push. Run full release checks before publishing.

## 1.47 development · Industrial deployment on imported maps

- Match now falls back to the closest deployed asset of the same district when uniform fitting fails.
  The generic library flag previously blocked this for industrial, suburban and farm districts.
  Refill, Blocking, manual overrides and the generic library retain their existing rules.
  Match can distort a large asset to fill a narrow lot. A single model gives no visual variety.
- **STATIC** Built new City and Building files for H22 and H20.5 without replacing released files.
  The H20.5 installation here uses Python 3.11. Added the checksum-pinned Shapely 2.1.2 cp311
  Windows wheel from PyPI alongside cp310 and cp313 for the isolated paving worker.
  No package was installed. The original private HIP retained its SHA-256. Keep both HIPs,
  the imported map and licensed models outside the public repository.
- **HYTHON** The H22 private OSM benchmark went from 279 industrial placeholders to 279 deployed
  instances. The other 1,098 lot IDs, picks and dimensions matched. Reopened the separate embedded
  test HIP and counted all 279 on both generate and the final City stage. No City errors or warnings.
  Both builds passed tests/validate_industrial.py (89 industrial lots, other districts, missing files,
  empty snapshot, repeat deployment and Blocking) and the paving and shortcut tests retargeted to 1.47,
  including offscreen Qt checks and the Building cook.
  Building creation logged a temporary export_file parameter reference warning on both versions.
- **GUI** Visual review of the fitted models is pending. No commit or release. Rerun the full handoff
  checks before publishing.

## 1.46 · Amber HUDs, Edit Mode and built-in sidewalks

City and Building 1.46 combine the 1.44 shortcuts from b11bb16 with the 1.45 paving work.
1.45 was an integration build. Start new work on a later version and keep existing scenes intact.

Select the City in Solaris and press Enter in the viewport. F6 or the Edit Mode button enables
the single keys. Use Q for Inspect, K for Key Zones, G for Vegetation, D for Atmosphere, J for
Traffic and C for Crowds. X removes the selected emitter in Edit Mode. Esc cancels a draft first,
then exits Edit Mode. Shift+F9 toggles the HUD. A narrower viewer uses icons with tooltips.
The HUD lives in the embedded ViewerStateModule. Keep the common palette and HudFrame in
src/hud_overlay.py, the section controls in src/section_hud_overlay.py and the shortcuts in
src/city_state.py. Changing the HUD requires rebuilding City on both supported Houdini versions.

City now contains the internal chain `generate → sidewalks → optimize`. The internal Python LOP uses
`src/city_paving.py` and the embedded `src/city_paving_plan.py` planner. It calls Houdini's own
Windows Python in isolation with the matching Shapely 2.1.2 wheel from the HDA. No downloads or user Python
setup are required. Keep the wheel licenses and textures in the package. The generated concrete and
hardware use portable procedural materials. Licensed scans and external character libraries stay local.

Use **Plan & Layout → Roads / Streets → Sidewalk Detail**. Automatic covers level plans up to 1050 m,
then centers a 600 m square on larger plans. Full City removes the limit. Focus Area sets a rectangle in
world X/Z. Basic preserves legacy ribbons. Terrain relief and sloping road layouts retain basic sidewalks.
Proxy purpose shows the rounded silhouette. Render purpose adds stonework and hardware. Road Details
controls tactile panels, grates and covers. Disable Sidewalks & Markings to remove the walks.
When upgrading older scenes with a separate paving node, bypass that old pass to avoid double paving.
Use Basic if retaining a custom external paving pass.

Open `h22/metropolaris_manhattan_live_v004.hip` in the public checkout or installed package.
Use Fifth_34th at frame 97. Test the City in isolation with `hython tests/validate_paving.py`.
The default grid should keep 501 buildings and the scene should retain 718 drivers and 920 pedestrians.

Updated 13 December 2026. For historical context see [Manhattan Live 1.43](handoff/Manhattan_Live_143.md).
For the previous release open `h22/metropolaris_manhattan_live_v002.hip` at frame 97 in Houdini 22.0.368.
The earlier development benchmark still needs GUI profiling.

## Moving between PCs

For development, clone the public repository into a separate folder on each PC.

```powershell
git clone https://github.com/abdulkarimnoah01/metropolaris-city.git
cd metropolaris-city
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
Public scenes use sibling folders through `$HIP/../`. For additional scenes using `$HIP/<folder>`,
run `powershell -File tools/link_h22.ps1` once in the checkout. Keep generated caches local.
Use Houdini 22.0.368 for the checks below. Open the Manhattan Live scene in H22.

```powershell
hython tests/validate_roadways.py
hython tests/validate_road_fit.py
hython tests/validate_plan.py
hython tests/validate_zoning.py
hython tests/validate_paving.py
hython tests/validate_osm_adapt.py
hython tests/validate_industrial.py
hython tests/validate_planting_traffic.py
hython tests/validate_pull_assets.py
hython tests/validate_shortcuts.py
hython tests/validate_crowds.py
hython tests/validate_crowd_agents.py
hython tests/validate_midtown.py
# From a clean Git checkout
python tools/make_release.py
python tests/validate_release.py
```

The full City and Building suites and historical demos referenced below belong to the development
workspace. Run both full suites there before commits when available. Record any unavailable checks.

### 1.46 validation · 13 December 2026

- **HYTHON** The installed Houdini 22.0.368 and 20.5.445 builds passed the shortcut, paving and crowd tests. The full H22 City suite passed with the existing busy-machine timing multiplier set to 3. The Building suite passed asset generation, package installation, update and checksum rejection.
- **HYTHON** Manhattan Live v004 loaded from the extracted Windows package in Houdini 22. The first cook took about 181 seconds during concurrent testing. The stage held 19,165 buildings, 2,026 vehicles including 718 drivers, and 920 pedestrians. Six timeline jumps kept both the generator and sidewalk cook counts at one. These checks measure stage evaluation, not viewport frame rate.
- **GUI** A separate Houdini 22 instance loaded the packaged Crowds demo. The Edit Mode button and simulated E, R, T, S, J, C and Esc events worked on the actual Solaris drawable. The hidden window required a simulated pointer target. Physical keyboard navigation and a 20.5 GUI session remain untested. Karma CPU rendered the rounded curb with tactile paving, covers and worn road paint.
- **Package** Use the release ZIP for installation. It contains a top-level HANDOFF.md and the source copy in payload/docs. The procedural paving needs no local Quixel folder. Keep the matching Windows wheels and licenses under vendor when rebuilding.

### Public baseline at `91af209` · 13 December 2026

- **HYTHON, 22.0.368 and 20.5.445.** Crowds passed using each build's own 1.43 HDA.
- **HYTHON, 22.0.368.** Manhattan Live v002 passed. The first stage cook took 106.3 s after loading
  the HIP. The stage contained 19,165 buildings, 2,026 vehicles including 718 drivers, and 920
  pedestrians. Vehicles and pedestrians each had 81 position samples. Six frame changes kept
  both the city generator and Midtown paving at one cook each. The two largest reported cook
  phases were setup (35.5 s) and camera plus LOD (32.1 s).
- **STATIC.** The 1.43 ZIP built from a clean temporary checkout and passed package validation
  for 250 tracked files and 296 archive entries, including the legacy `demos/` aliases.
- **GUI pending.** Measure first viewport draw, peak memory and playback FPS on the public HIP.
  Compare its editable network with a USD Sublayer from the render branch at frame 97. The
  first-draw stall in the private v008 scene remains unresolved. See the Manhattan Live handoff.

### 1.44 Interactive shortcuts · 13 December 2026

- The owner confirmed the v005 sequences worked but found them cumbersome. Option E replaces those sequences.
  Enter the City viewer state. Press F6 or click Edit Mode once for [single-key tools](REFERENCE.md#interactive-shortcuts-in-144).
  Esc cancels a draft, stroke or picker before leaving Edit Mode. F6 toggles directly. Shift+F9 toggles the HUD.
  Editing starts off, pauses on viewer interruption and resets on state exit. The existing Qt filter handles plain
  edit keys on this viewer's drawable. No persistent assignments or preference changes.
- Ship City and Building 1.44 for both Houdini versions. Preserve 1.43 and the Manhattan Live HIP.
  The benchmark uses 1.43 by default. Tests switch the City to 1.44 in memory.
- **GUI** The owner reported E, R, T and S failing in the local v006 preview. These correspond to Scale, Rotate,
  Move and temporary selection. The approved v007 change handles window events over the active drawable
  and resolves those viewer commands when the device reports an empty key string in Edit Mode.
  The owner approved publication. Independent physical keyboard and navigation testing is still outstanding.
  The preview HIPs stay local. In the public build, create a 1.44 City and press Enter over the viewport.
- **HYTHON** H22 reopened and cooked the embedded v007 demo. The H22 build logged ExtraFileOptions load
  warnings. The release candidate passed validate_shortcuts.py and validate_crowds.py on 22.0.368 and
  20.5.445 with the matching METROPOLARIS_OTLS_DIR. Tests cover the four command symbols, offscreen
  window events with simulated cursor targets, viewport isolation, modified keys, Esc and a Building cook.
  No separate full City or Building suite is present in the public repository.
- **HYTHON** validate_midtown.py passed on H22 with the final 1.44 build. First stage cook took 72.0 s.
  Counts matched 1.43 with 19,165 buildings, 2,026 vehicles and 920 pedestrians. No generator or paving
  recooks over six scrubs.
- **STATIC** Reviewed the 17 changed paths against public main and checked whitespace. The clean checkout passed
  tests/validate_release.py with 255 tracked files and 301 ZIP entries. The extracted installer set up
  both builds in isolated folders. H22 passed validate_midtown.py on the installed scene with the same
  counts and zero additional cooks. First stage cook took 99.4 s in that run.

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
`https://github.com/abdulkarimnoah01/metropolaris-city/releases/latest/download/` (`version.json` + zip, checksum checked);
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
9. **Run both suites before every commit**, docs-only included, and for a version also the 20.5 build and suites.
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

Bump both HDA names and types in tools/build_metropolaris.py and tools/build_building.py together.
Review version references in tools, tests and docs. Build into new filenames for both Houdini versions.
Use METROPOLARIS_OTLS_DIR for the 20.5 build. Validate both builds before release.
Package from clean public main and test the extracted installer in a sandbox. Publish the ZIP and version.json
together after approval. Verify the public download against the manifest and open the packaged scene.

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
