# Version history

What each release added. The current version is 1.60. Releases are tagged `v<version>`.

**Version 1.60** [Manhattan Aerial v012](../h22/Manhattan/Aerial/README.md) opens in daylight with a 27 mm aerial camera, a 920-person target, Fast Preview and independent Sun / Dome and Street Lights & Signals masters. Windows & Signs has its own switch. The default lamp schedule is Always. Demos are grouped by topic under `h22/` and the packaged `demos/` alias.

Render & Sample adds optional native Karma CPU and XPU settings, cameras, resolution, sampling, multilayer EXR output, city IDs, Cryptomatte and four light groups. See [Render v001](../h22/Look_Publish/metropolaris_render_v001.hip). Lookdev clicks no longer paint the city. The loader recovers accidental paint in older scenes. Lighting edits reuse signal geometry. Fast Preview limits direct lights for interactive work. Turn it off before final renders.

**Version 1.59** lights the streets. Every street lamp gets a light inside its instanced model and a glowing bulb, lit at Dusk and Night (or always, or never). [Lookdev → Lighting](REFERENCE.md#street-and-traffic-lighting-159) sets the lamps and the signals city-wide, and the new Lookdev viewport HUD (F6 → L) shows the same controls. Lens Emission, Light Spill and Max Direct Lights moved there from Traffic with their names unchanged. Includes [Lighting v001](../h22/Look_Publish/metropolaris_lighting_v001.hip) and its launcher. Releases now come from the Metropolaris_Cities repository. City and Building require Houdini 22.

**Version 1.58** adds [traffic signals and street names](REFERENCE.md#signals-and-street-names). Standard drivers queue at stop lines and respond to the same phase clock as the emissive lenses. The package includes the model, look layer, 16 maps and [Signals v002](../h22/Traffic_Crowds/metropolaris_signals_v002.hip). Plan now groups Blueprint, Ground & Water and Street Defaults & Paving. City and Building require Houdini 22.

**Version 1.57** adds [Roads and Infrastructure](REFERENCE.md#roads-and-infrastructure-in-city-157-houdini-22) for Houdini 22, including editable highways, ramps, interchanges, bridges and elevated decks.

**Version 1.56** keeps deployed buildings on their lots in Houdini 22. The Plinth Margin no longer widens a deployed Library asset past its lot; Footprint Cover can still stretch it to the lot. Lots that a ground road runs into shrink about their centre until they clear the carriageway, or are left out. The portable Manhattan Live scene accepts a KitBash Root with only some of the kits: a missing model draws the local model of the same type closest in size and keeps its name, so overrides no longer fall back to procedural boxes. Building 1.56 keeps the previous generation logic.

**Version 1.55** simplifies [Plan / Layout](REFERENCE.md#plan-155) to seven tools in Houdini 22. Select buildings as a group, transfer selections to Zoning, develop parcels, copy properties, replace assets and randomize eligible lots with a seed. The City HDA fixes asset palette indexing across tiles and supports the public Manhattan Live v007 scene. Building 1.55 keeps the previous generation logic.

**Version 1.54** brings the 1.52 and 1.53 development work into one Houdini 22 release. [Crowds](CROWDS.md) defaults to Electra when enabled. Pull Agents reads rigged USD characters from the Asset Library or Asset Gallery. Shared walk and idle poses support named clips and a procedural fallback for compatible humanoids. The optional Lite Proxy preview uses reduced animated meshes with sampled colors. Switching previews leaves simulation and render meshes unchanged. Building 1.54 keeps its existing generation logic.

**Version 1.51** adds a Whole City population to [Crowds](CROWDS.md#populate-the-whole-city-151): a density per 100 m of sidewalk, weighted by district, building height and time of day, with no brushing, and a Populate City button in the HUD. Pedestrian poses are computed in one batch, so large crowds cook about three times faster. From 1.51 City and Building ship for Houdini 22 only; the Houdini 20.5 builds up to 1.50 stay in `h20.5/otls`.

**Version 1.50** adds [Zoning Mode](REFERENCE.md#zoning-mode-in-150) to the Solaris viewport. Select parcels with a brush, freehand outline, editable polygon, block or connected zone. Preview assignments, percentage mixes and custom building palettes before applying one undoable edit. Switch between Blueprint, Planning and City views. Zoning edits reuse unchanged massing and USD tiles. The companion Building SOP follows the release version with unchanged generation logic.

**Version 1.49** adds [Advanced City Plan](REFERENCE.md#advanced-city-plan-in-149) for procedural street subdivision and district distribution on GIS imports. Street Trees chosen with Pull Assets use uniform USD model scale. Generated parks share the Vegetation lawn shader, including grass maps and optional scanned surfaces. Embedded cities can find textures beside the scene. City and Building ship for Houdini 22 and 20.5.

**Version 1.48** adds OSM adaptation, automatic street repairs, two-click Connect Roads and full-map detailed GIS paving with lightweight viewport proxies. Pull Assets supports individual Key Zone and Vegetation layers, Dressing and Crowds. Includes the 1.47 development fixes for industrial Match fallback and frame rates other than 24 fps. City and Building ship for Houdini 22 and 20.5. Existing versioned demos keep their saved definitions.

**Version 1.46** brings the amber HUD to all six sections, including the Edit Mode button, compact navigation and district legend. City includes the offline sidewalk planner and materials for Houdini 22 and 20.5. [Manhattan Live v004](MANHATTAN.md) and the Streets, Crowds and Traffic v003 demos use 1.46 directly. Version 1.45 was an integration build.

**Version 1.44** adds Edit Mode (F6 or the HUD button) for single-key tools and brush controls. See [shortcuts](REFERENCE.md#interactive-shortcuts-in-144). Shift+F9 toggles the HUD. Both toggles are free in the default Houdini 22 and 20.5 maps.

**Version 1.43** adds [Manhattan Live](MANHATTAN.md) for Houdini 22 and unifies all six HUDs. Signal detection now counts physical approaches at four-way junctions with one-way traffic. Zero-demand masks can skip distant pedestrian routes. Midtown uses detailed paving around the shot and keeps lightweight sidewalks outside it. City and Building ship for Houdini 22 and 20.5.

**Version 1.42** adds [Crowds](CROWDS.md), with a dedicated viewport HUD, demand zones, sidewalk and crossing guides, signal and vehicle checks, and reusable USD shot caches. The Houdini 22 demo uses animated proxies. A local Electra builder takes optional animation FBXs. Both HDAs ship for Houdini 22.0.368 and 20.5.445.

**Version 1.41** adds asphalt surface maps, cracked and stained roads, lane-following tyre marks, paint abrasion, parking bays and wetness with a water coat. The Houdini 22 streets demo includes an optional downstream sidewalk node with a cached layout, detailed paving and viewport proxies. Both HDAs ship for Houdini 22.0.368 and 20.5.445.

**Version 1.40** adds native Off, Lite and Standard traffic, a Traffic section and viewport HUD (J), queued junctions, merge reservations and sampled USD vehicle transforms. Traffic reuses existing scatter IDs and Library cars. Parked cars stay in place. Shot caches can be reused from disk and the traffic layer publishes with the city. Road width defaults accommodate the moving and parking lanes. The release includes a 12-second traffic demo and Houdini 22.0.368 and 20.5.445 builds.

**Version 1.39** (released, git tag `v1.39`): **Key Zones** and the **section HUDs**. A Key Zone is a place dressed at high detail: its boundary (polygon, freehand, holes), paint masks and layers of Library assets or ground decals on a target surface (sidewalk, road, curb, facade, rooftop, entrance, terrain, intersection, railway) in a mode (scatter, surface, brush, mask, line), overlapping the city by Add, Replace or Exclude with a Priority between zones. The Key Zones section (before Vegetation & Parks) lists the zones; Save Zone, templates and camera rules reuse a zone elsewhere; the Key Zone tool (key K) edits boundary, holes, masks and stamps. In the viewport every tool shows a section switch (Plan / Layout, Key Zones, Vegetation, Atmosphere); Key Zones and Vegetation have their own tool bar, inspector and asset picker (Library assets or the Solaris Asset Gallery, a gallery asset is added to the Library and deployed), Atmosphere shows the Emitter tool, and the Plan tool rail no longer lists Emitter, Vegetation and Key Zone (keys D, G, K still work). Built and tested with Houdini 22.0.368 only: the Houdini 20.5 build (`h20.5/otls`) stays at 1.36.
Files: `otls/metropolaris_city_1.39.hda`, `otls/metropolaris_building_1.39.hda`.

**Version 1.38** (released, git tag `v1.38`): the **Vegetation** workflow is streamlined. Select one or many parks (in the list, or Shift+click and drag in the viewport with the Vegetation tool), press **Scatter Selected**, and they form a named **Park Group** with its own scatter layers; only grouped parks scatter. **Remove Group** deletes one on its own, **Promote To Template** saves a group's layers and **Apply Template** gives an independent copy to the selected parks (or every other park), and **Master Park** scatters every park that is in no group with layers of its own. The presets, Solo Selected and the Default Planting are gone. The parameter pane is three collapsible sections (**Plan & Layout**, **Vegetation & Parks**, **Lookdev & Atmosphere**), and the lawn can be mixed from two scanned surface folders (Grass Surface, Moss Surface, Moss Amount). Built and tested with Houdini 22.0.368 only: the Houdini 20.5 build (`h20.5/otls`) stays at 1.36.
Files: `otls/metropolaris_city_1.38.hda`, `otls/metropolaris_building_1.38.hda`.

**Version 1.37** (released, git tag `v1.37`): **Inspect** shows the full card of any building, street asset or plant (district, Asset Library category and type, asset, AOV ids); **Deploy anything** (drag a Library asset onto a street item or a plant to swap that one; Library Park types tree, shrub, flower, grass, rock, hedge deploy by type); a **Vegetation tab** with named Plantings (layered scatter, presets City Park, Formal Garden, Meadow, Woodland, a Default Planting, a Planting per green area) and a **Vegetation tool** (key G) that plants parks or draws new green areas; a **realistic textured lawn** by default (Grass Texture, Grass Tile); and the **OSM Terminal** (Box, Polygon, Lasso, Brush, Paint, Erase, Districts, Admin Areas and Real City selections, layers, Selection Info, Saved Areas, downloads masked to the selection). Built and tested with Houdini 22.0.368 only: the Houdini 20.5 build (`h20.5/otls`) stays at 1.36.
Files: `otls/metropolaris_city_1.37.hda`, `otls/metropolaris_building_1.37.hda`, `textures/grass/`.

**Version 1.36** (released, git tag `v1.36`): **shores** (a hand-drawn coast by Points, Freehand or Bezier, optionally snapped to the grid, with a 30 m sand beach; Island rings the city with sea), **bridges** and **multi-level interchanges** (Cloverleaf, Stack) as new road types, drawn in the Blueprint and in the viewport, the viewport Road tool with Bezier, Freehand and Grid Snap, **Demolish** takes any street asset (viewport and the new Blueprint step 10) as well as buildings, the street paint is also drawn in the viewport (Houdini GL / Storm), a hand-drawn boundary gets its own ground, and the Rules tab is retired (hidden). New demo scene `metropolaris_shores.hip`. Also in 1.36: a **Railway tool** (key F) with buildings pushed clear of the track; a **proper USD publish** (models, proxies and textures copied beside the version, relative paths, viewport proxies and full-detail render purposes); **ID AOVs** (building, district, category, type), **Cryptomatte** layers and **Lighting AOVs** in `render/city.$F4.exr`, with `aov_legend.json`; the Blueprint map no longer drifts with the cursor. Demos: `metropolaris_rails.hip`, `metropolaris_publish.hip`, `metropolaris_aov.hip` (Karma Render Settings and a USD Render ROP).
Files: `otls/metropolaris_city_1.36.hda`, `otls/metropolaris_building_1.36.hda` (and `h20.5/otls/`).

**Version 1.35** (released, git tag `v1.35`): the Interactive Mode has one **HUD** (tool rail, settings card, edit counter, Shift+F1 hides it) and its keys run along the keyboard (Q W E R T Y U I O P A S D). The map window downloads **up to 25 km a side** in 2 km tiles with a progress bar, Cancel and resume, and a green **Detail Area** limits the fully built part (about 20 000 buildings); the rest is one proxy box per building with the streets lined up. **Textured streets**: no marking geometry any more, the MaterialX road material paints lane lines, stop lines, crosswalks and arrows over baked textures (`textures/street/`), with **Paint Wear**. New demo scene `metropolaris_markings.hip`.
Files: `otls/metropolaris_city_1.35.hda`, `otls/metropolaris_building_1.35.hda` (and `h20.5/otls/`), `textures/street/`.

**Version 1.34** (released, git tag `v1.34`): a converted city is a full Blueprint (Boundary and Fill stay open, new buildings beside
the frozen layout, **Cut** with Also Cut Streets), **Freehand and Bezier roads**, Asset Library menus that set every selected asset,
**Blueprint styles** (Classic, Blueprint Blue, Charcoal, Midnight, Neon), a steadier window (view kept on redraw and per node, no north
arrow or scale bar). New demo scene `metropolaris_blueprint_expanded.hip` (a converted grid with an added area, a cut and a Bezier highway).
Files: `otls/metropolaris_city_1.34.hda`, `otls/metropolaris_building_1.34.hda` (and `h20.5/otls/`).

**Version 1.27** (released, git tag `v1.27`): `otls/metropolaris_city_1.27.hda` and
`otls/metropolaris_building_1.27.hda`. One asset standard: an asset's **category is its district** (Skyscraper,
Commercial, Residential, Suburban, Industrial, Farm, Park) or Street Dressing / Other, its **type** comes from a fixed
menu per district (tower; office, block; house; factory; barn; tree) or a street kind, and free tags are labels only.
Block the city out with the procedural buildings, tag assets in the [Asset Library](REFERENCE.md#asset-library), then press
**Deploy**: *Match* gives every building the closest asset of its district and type (stretched to fit), *Refill*
re-cuts the street rows to the assets' own widths (Lots = Frontage Rows; blocks with edited buildings keep theirs).
The Library is snapshotted into the node, so a scene never changes until Deploy is pressed again; *Blocking* shows
the procedural city. A **colour legend** (district, buildings, Library assets ready) sits in the bottom-left corner of
the viewport with any tool, and under the parameters. Retired, still read in older scenes while Deploy is off: Model
Library CSV, Custom Models, Building Bank, Place Tagged Assets, Add to Bank, and the Blueprint steps 6 Buildings,
8 Assets, 9 Palettes and 10 Populate (the steps are now 1 Boundary to 9 Publish). Demo:
`h22/Library/metropolaris_deploy.hip`.
**Version 1.26** (released, git tag `v1.26`): `otls/metropolaris_city_1.26.hda` and
`otls/metropolaris_building_1.26.hda` (Houdini 20.5: `h20.5/otls/`). It cleans up the city node's interface. The tabs
are Blueprint, Plan, Assets, Terrain, Roads / Streets, Districts, Architecture, **Lookdev** (*Light*, *Window
Occupancy*), Rules, Dressing, Interactive, Performance, Publish. The Edits tab is gone: a new Interactive tool, **E Edit
Building**, moves, turns, scales, re-models, deletes or resets one building with a handle in the viewport, and old
*Hero Buildings* rows become Edit Building edits when a scene opens. *Architecture Paint* and *Terrain Sculpt* left
the tool list (painted styles and sculpted ground already in a scene keep building).
**Version 1.25** (untagged): `otls/metropolaris_city_1.25.hda` and
`otls/metropolaris_building_1.25.hda`. It adds the Publish stage of the Blueprint
(step *13 Publish*): versioned publishes of the city, a district or a shot with a manifest checked in a clean stage,
the change impact of pending proposals (hatched on the map, listed per district), pinned buildings a road runs over
resolved by *Move*, *Shrink* or *Release*, and districts an accepted change touches marked for review; *4 Roads* sets
a road's width (Shift-click, *Apply Width*). Demo: `h22/Look_Publish/metropolaris_waterfront.hip`, the master plan's waterfront
block with a pinned shop at dusk, ready to publish v001, widen the avenue and publish v002. **Version
1.24** (untagged) added the Lookdev & Finish stage of the Blueprint: a *Light* menu with a new *Dusk* look, window occupancy and wear per district or building, and *Locate*,
which finds a viewport or Karma render pick on the Blueprint map (step *12 Lookdev*). **Version 1.23** (untagged)
added the Build stage of the Blueprint (assets, palettes, populate with explanations, art direction with pins,
dressing with the promenade). Demo: `h22/Plan/metropolaris_build.hip`. **Version 1.22** (untagged) added four Blueprint steps. *Roads*:
Highways and Roads drawn on the map cut the buildings and re-lay the blocks they close into rows facing their streets.
*Lakes & Parks*: lakes with a smooth shore and a green band, walled parks with lawn and trees that two rows of
buildings face, bridges where roads cross water. *Buildings*: per-building height, type and style, demolish and lock on
the map. *Cameras*: shot cameras dragged on the map. Demo: `h22/Plan/metropolaris_blueprint.hip`. **Version 1.21** (tag `v1.21`, released) added the [Blueprint](REFERENCE.md#blueprint), a guided
way to plan a city on a paper map, buildings first: a new first tab, Plan = *Blueprint*, and a Blueprint window with
three steps. *Boundary*: draw the city outline from cells or drawn areas; *Fill*: it fills at once with plain
buildings (sizes, gap, density, seed, custom footprints); *Districts*: colour buildings by district, with the full
zone rules. Live Edits or proposals that wait for Accept, and a selection shared with the viewport. Roads, lakes and
parks, overrides and cameras come in later pieces. Demo: `h22/Plan/metropolaris_blueprint.hip`
.
**Version 1.20** (tag `v1.20`): `otls/metropolaris_city_1.20.hda` and
`otls/metropolaris_building_1.20.hda`. It reorganises the city node's parameters: the
tabs follow the build order (Plan, Terrain, Roads / Streets, Districts, Architecture, Rules, Assets, Dressing,
Interactive, Edits, Performance, Publish). The new *Interactive* tab holds the viewport tools and shows only the
settings of the active tool; Terrain Sculpt's settings sit on the *Terrain* tab; *Edits* keeps the hero buildings and
a collapsed *Authored City Data* box; the zone colour codes and Performance's camera and LOD settings fold away;
*Update* moved under *Publish*. The viewport HUD lists only the active tool's keys (12 rows instead of about 25).
Parameter names are unchanged, so scenes and scripts keep working.
**Version 1.19** (tag `v1.19`): `otls/metropolaris_city_1.19.hda` and
`otls/metropolaris_building_1.19.hda`. It adds *T Terrain Sculpt* to the
[Interactive Mode](REFERENCE.md#interactive-mode): raise, lower, flatten, smooth and terrace the ground with a brush. The sculpted
ground is added to the generated relief; roads, sidewalks and buildings follow it, the brushes land on it, and lots
under the water level stay empty. Demo: `h22/Plan/metropolaris_terrain.hip`: a hill, a
terraced slope and a flooded lake basin on a flat grid. The release package now carries `rules/`.
**Version 1.18** (tag `v1.18`): `otls/metropolaris_city_1.18.hda` and
`otls/metropolaris_building_1.18.hda`. It adds *O Override* to the
[Interactive Mode](REFERENCE.md#interactive-mode): click buildings to give each its own height, type and style. And
[rule presets](REFERENCE.md#rule-presets): the zoning, lot and height rules of a city as a named preset (four built in) or a
versioned JSON file, plus *Zone Rules*, a table that changes the heights, types and density of an area type without
code. Demo: `h22/Plan/metropolaris_overrides.hip`: the Downtown preset with taller
commercial rules (saved as `rules/downtown_tall.json`), a 300 m Gulf tower and a row of Paris blocks set by hand.
**Version 1.17** (tag `v1.17`): `otls/metropolaris_city_1.17.hda` and
`otls/metropolaris_building_1.17.hda`. It adds *B Building Stamp* to the
[Interactive Mode](REFERENCE.md#interactive-mode): a ghost of a procedural building or a USD model follows the mouse, turned to
face the nearest street, and a click places it; the lots under it stay empty and the rest of the city does not move.
Demo: `h22/Library/metropolaris_stamps.hip`: a 240 m landmark tower, two setback towers, a
factory and six Building HDA models stamped on a 1.2 km grid. And *A Architecture Paint*: brush a *Region* preset
(Paris, Tokyo, Gulf, ...) onto neighbourhoods; each building takes its painted style. Demo:
`h22/Plan/metropolaris_styles.hip`: a Manhattan grid with a Paris quarter, a Tokyo strip and
a Gulf corner.
**Version 1.16** (tag `v1.16`): `otls/metropolaris_city_1.16.hda` and
`otls/metropolaris_building_1.16.hda`. It adds *N District Draw* (click the corners of
an area, Enter gives it a zone), *D Density Paint* (more or fewer buildings under the brush) and *G Regional Regenerate*
(new buildings under the brush, the rest of the city unchanged) to the
[Interactive Mode](REFERENCE.md#interactive-mode). Demo: `h22/metropolaris_districts.hip`: a
central park, a north-west industrial quarter and an east commercial strip drawn on a 1.2 km grid, density painted down
in the south-west suburbs and up in the northern farmland.
**Version 1.15** (tag `v1.15`): *R Road Draw* in the
[Interactive Mode](REFERENCE.md#interactive-mode): click points in the viewport to lay a new road that joins the street network,
Ctrl + click a street to delete it. Road Draw demo: `h22/Streets/metropolaris_roads.hip`: a 1.2 km
grid with a diagonal primary avenue, a bent secondary bypass and a service lane drawn on it, and one street deleted.
**Version 1.14** (tag `v1.14`): the [Interactive Mode](REFERENCE.md#interactive-mode):
select the city node and press Enter in the viewport to inspect buildings, paint zones and heights, demolish and lock
buildings; what you paint is saved in the scene as *Edits > Authored City Data*.
**Version 1.13** (tag `v1.13`): *Merge Instancers* (Performance tab, on) turns the
850 PointInstancers of the Manhattan demo (one per tile and kind) into 11, one per kind, with identical models sharing a
prototype: Karma's load time follows the number of instancers and prototype slots, not the number of instances, so
the scene loads in 15 s instead of 4:38, renders in 4:18 instead of 8:16 and peaks at 19.9 GB instead of 27.1 GB
(husk, 1600 x 900, from Midtown_Aerial). Demo: `h22/Manhattan/Overview/metropolaris_manhattan.hip`, same buildings and
levels as v020. The tabs now follow the workflow: Asset Library & Bank, Plan, Terrain, Roads / Streets, Districts,
Architecture, Dressing, Edits, Performance, Publish, Update (*Sources* is *Plan*; the old Plan parameters City Root, Tile Size and
Layout Seed moved to Performance; parameter names are unchanged).
**Version 1.12** (tag `v1.12`) was released before it: `otls/metropolaris_city_1.12.hda` and
`otls/metropolaris_building_1.12.hda`. Level Of Detail got lighter and faster: levels
are reduced from each other (a chain, about half the generation time for the heavy kit models), LOD levels are split
like the models (the viewport draws the model's proxy, renders the level), and buildings behind the camera get the
cheapest level instead of the full model; the far boxes carry the building's average facade colour (a solid
massing instead of grey clay). The Manhattan demo (`h22/Manhattan/Overview/metropolaris_manhattan.hip`, and
`h20.5/metropolaris_manhattan_v020.hip` for Houdini 20.5) shows all 21,263 buildings and renders 865 M triangles with the
kit's textures instead of 9,649 M from its camera (0.6 M for the buildings in the viewport).
1.11 (tag `v1.11`, GitHub release *Metropolaris 1.11*) added *Build On Every Parcel* now also builds on
what a parcel's lot leaves (L-shaped arms, back yards, odd parcels) with 14 m lots, so blocks are full; Houdini 20.5
is supported. 1.10 (tag `v1.10`) added *Fill Unfitted Lots* (Asset Library & Bank: lots no model fits get the
closest-proportioned model, stretched, instead of a placeholder), *Viewport Proxy* (Performance: Stacked Boxes, the default since 1.30, or a
Reduced Copy of every library building in the viewport, full models in renders, through USD proxy / render purposes)
`landmark` plan features (a point with `model`, `yaw`, `scale` places that model, see `docs/SCHEMA.md`), and four
ways to fill a city: *Footprint Cover* (library buildings widen to their lot, heights kept), *Plinth Margin* (the
ground a kit models around its Bank buildings no longer counts in the fit), *Build On Every Parcel* (block interiors
without frontage get a lot) and *Park Trees* (trees per 1,000 m2 over whole park parcels, lakes kept clear).
Manhattan demo: `h22/Manhattan/Overview/metropolaris_manhattan.hip`, step-by-step guide in [MANHATTAN.md](MANHATTAN.md), case study with the method and the numbers in [docs/MANHATTAN_CASE_STUDY.md](MANHATTAN_CASE_STUDY.md) (`tools/manhattan_plan.py` from OpenStreetMap, the KitBash3D
Manhattan kit through `tools/manhattan_library.py` as the Building Bank, Manhattan buildings made with the Building
HDA by `tools/manhattan_buildings.py` as the Model Library, `tools/build_manhattan.py`; native LOPs and the city HDA
only).
1.9 (tag `v1.9`) fixed *Edits > Promote Selection*: clicking any part of a library building
(a wall, a window) promotes the whole building, the pick prompt no longer fails with "Recursion in parm callback",
and it only picks buildings of the node's own city.
1.8 (tag `v1.8`) added [tagged assets](REFERENCE.md#tagged-assets): an asset's tags (skyscraper, office,
house, factory, tree, car, person, bench, props, ...) place it automatically, buildings in their district and the rest
instead of the placeholder street items; the Asset Library suggests tags on import. Tags demo:
`h22/Library/metropolaris_tags.hip`. Tile size demo:
`h22/Plan/metropolaris_tiles.hip`.
1.7 (tag `v1.7`): every city prim carries a `displayColor` taken from its material's base colour
(per face on zoned ground), so a viewport that draws no materials (Display Options > Materials off, or no MaterialX)
shows the city in colour instead of gray.
1.6 (tag `v1.6`) added the *Polygon* city shape (*Sources > Sides*; Central and Circular rings
follow it) and removes the *Weathering* and *Look* tabs: one daylight look with the physical sky, no haze, no
weathering or micro-details (the pure-API `build()` still has them, off by default).
1.5 (tag `v1.5`) added the [release package, installer and a version-aware Update](REFERENCE.md#install-and-update).
1.4 (tag `v1.4`) added the [Asset Library](REFERENCE.md#asset-library) above the city node's parameters; 1.3 (tag `v1.3`) moved the
Model Library, Custom Models and the Building Bank into one *Asset Library & Bank* tab. 1.2 (tag `v1.2`) added the
[Building Bank](REFERENCE.md#building-bank). 1.1 and 1.0 were the first two releases.

This repository carries the current version only (the HDAs of 1.33, in `otls/` and `h20.5/otls/`). Scenes saved with an
older version move to it with *Metropolaris > Move Scene Nodes to the Newest Version*, or in the Python shell with
`node.changeNodeType("metropolaris::city::1.33", keep_parms=True)`.
