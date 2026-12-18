# Demo scenes

Houdini 22 scenes, each with the city node at `/stage/Metropolaris` (or `/stage/city`). Every scene sits in the folder of its
topic; a case study such as Manhattan has a subfolder per scene group. The scenes find the HDAs through the package described
in the [README](../README.md#install), and the buildings, fixtures and assets at the repository root: `$HIP/../../` from a
topic folder, `$HIP/../../../` from a case-study folder. Scenes write their caches to a `cache/` folder beside them, which git
ignores.

| Folder | Scenes about |
|---|---|
| [Manhattan](Manhattan/README.md) | the Manhattan case study: street benchmark, aerial layout, lower and mid Manhattan |
| [Dotonbori](#dotonbori) | the Dotonbori, Osaka study from OpenStreetMap |
| [Plan](#plan) | plans, Blueprint, districts, zoning, terrain and rules |
| [Streets](#streets) | roads, sidewalks, markings, rails, shores and roadways |
| [Traffic_Crowds](#traffic_crowds) | traffic, signals and crowds |
| [Dressing](#dressing) | vegetation and Key Zones |
| [Library](#library) | the Building Bank, Deploy, stamps, tags and level of detail |
| [Look_Publish](#look_publish) | lighting, atmosphere, AOVs and publishing |

To add a scene, save it in the folder of its topic and list it here; `python tests/validate_demo_layout.py` checks both and
that its `$HIP/../` paths reach the repository root. To move a scene to another folder run
`python tools/move_scene.py <scene.hip> <new location.hip>`: it shifts those paths and leaves every other byte alone.

## Manhattan

| Scene | What it shows |
|---|---|
| [Live/metropolaris_manhattan_live_v004.hip](Manhattan/Live/metropolaris_manhattan_live_v004.hip) | Midtown benchmark with traffic, crowds and paving. [Start at frame 97](../docs/MANHATTAN.md). |
| `Live/metropolaris_manhattan_live_v002.hip`, `Live/metropolaris_manhattan_live_v003.hip` | earlier versions of the Midtown street benchmark |
| [Aerial/metropolaris_manhattan_live_v012.hip](Manhattan/Aerial/metropolaris_manhattan_live_v012.hip) | Start here for daylight with the 27 mm Midtown camera, refreshed Lookdev controls and Fast Preview. |
| [Aerial/metropolaris_manhattan_live_v009.hip](Manhattan/Aerial/metropolaris_manhattan_live_v009.hip) | Start here for viewport editing at dusk. Fast Preview and a 920-person target. |
| [Aerial/metropolaris_manhattan_live_v008.hip](Manhattan/Aerial/metropolaris_manhattan_live_v008.hip) | City 1.60 at dusk with independent lighting, AOVs and the Midtown Aerial camera |
| [Aerial/metropolaris_manhattan_live_v007.hip](Manhattan/Aerial/metropolaris_manhattan_live_v007.hip), [notes](Manhattan/Aerial/README.md) | the editable Midtown Aerial layout with a local library control for the Manhattan, Tokyo and London kits |
| `Overview/metropolaris_manhattan.hip` | lower and mid Manhattan, 21,263 buildings from the 36 generated buildings of `buildings/manhattan`; see [docs/MANHATTAN.md](../docs/MANHATTAN.md) |

## Dotonbori

| Scene | What it shows |
|---|---|
| `Dotonbori/metropolaris_dotonbori.hip` | a study of Dotonbori, Osaka, from OpenStreetMap |
| `Dotonbori/metropolaris_convert.hip` | Convert To Blueprint on an OpenStreetMap plan of Dotonbori |

## Plan

| Scene | What it shows |
|---|---|
| `Plan/metropolaris_city.hip` | the built-in demo plan |
| `Plan/metropolaris_blueprint.hip` | a master plan on the Blueprint map: cells, areas, a custom shape, districts, roads, a lake, parks, building edits, cameras |
| `Plan/metropolaris_blueprint_expanded.hip` | 1.34: a converted grid city with an area added beside it, a cut taking a block and its streets, a Bezier highway, Blueprint Blue style |
| `Plan/metropolaris_build.hip` | the Blueprint's Build stage: palettes, populate, art direction, dressing |
| `Plan/metropolaris_sopplan.hip` | a plan drawn as SOP curves |
| `Plan/metropolaris_polygon.hip` | a hexagon-shaped city with 12 spokes |
| `Plan/metropolaris_districtpaint.hip` | an empty grid city for District Paint (Districts tab) |
| `Plan/metropolaris_tiles.hip` | the same city at 250, 500 and 1000 m tiles |
| `Plan/metropolaris_terrain.hip` | Terrain Sculpt: a hill, a terraced slope and a lake basin |
| `Plan/metropolaris_overrides.hip` | Override and rule presets: the Downtown preset with taller commercial rules |
| `Plan/metropolaris_styles.hip` | Architecture Paint: a Paris quarter, a Tokyo strip and a Gulf corner on a Manhattan grid |
| `Plan/metropolaris_variation.hip` | Density 1.5, random skyscraper heights, turned residential blocks, varied trees, ads at 0.6, dusk (the Variation tab) |

## Streets

| Scene | What it shows |
|---|---|
| `Streets/metropolaris_streets_v003.hip` | Wet asphalt, worn crossings, parking bays and Standard traffic. Use render purpose in Karma for paving detail. |
| `Streets/metropolaris_streets.hip`, `Streets/metropolaris_streets_v002.hip` | earlier versions of the streets demo |
| `Streets/metropolaris_roadways_v001.hip` | 1.57: editable highways, ramps, interchanges, bridges and elevated decks. [Roads guide](../docs/REFERENCE.md#roads-and-infrastructure-in-city-157-houdini-22) |
| `Streets/metropolaris_roads.hip` | Road Draw: a diagonal avenue, a bypass and a service lane on a grid |
| `Streets/metropolaris_markings.hip` | 1.35: textured streets, lane lines, stop lines, crosswalks and arrows painted by the road material, no marking geometry |
| `Streets/metropolaris_rails.hip` | 1.36: Railway roads (ballast bed, rails, sleepers): a double-track main line and a branch |
| `Streets/metropolaris_shores.hip` | 1.36: a Blueprint city with a sand-beach shore on its south side, a stack interchange, a 9 m bridge and a few Demolish edits |

## Traffic_Crowds

| Scene | What it shows |
|---|---|
| `Traffic_Crowds/metropolaris_signals_v002.hip` | 1.58: synchronized signals and street names; 86 drivers, 80 pedestrians. Open it with `launchers/Open Signals Demo.cmd` |
| `Traffic_Crowds/metropolaris_traffic_v003.hip` | Standard traffic, a 12-second shot with 199 moving cars, parking, signals and queues. Press Enter, F6 and J to change modes. |
| `Traffic_Crowds/metropolaris_traffic.hip`, `Traffic_Crowds/metropolaris_traffic_v002.hip` | earlier versions of the traffic demo |
| `Traffic_Crowds/metropolaris_crowds_v003.hip` | 320 animated pedestrians, painted demand, detailed paving and Standard traffic over 12 seconds. Press Enter, F6 and C. [Crowds guide](../docs/CROWDS.md) |
| `Traffic_Crowds/metropolaris_crowds.hip`, `Traffic_Crowds/metropolaris_crowds_v002.hip` | earlier versions of the crowd demo |

## Dressing

| Scene | What it shows |
|---|---|
| `Dressing/metropolaris_vegetation.hip` | 1.38: a street grid with two drawn green areas and no park group yet; press G (Vegetation tool), Shift+click a park, then Scatter Selected on the Vegetation & Parks section |
| `Dressing/metropolaris_keyzones.hip` | 1.39: a 1.2 km street grid with two Key Zones, Hero Street (Replace overlap) and Back Alley (with a hole); press K (Key Zone tool), click a zone, and edit its layers in the Key Zones HUD. The layers use the built-in stand-in until Library assets are deployed |

## Library

| Scene | What it shows |
|---|---|
| `Library/metropolaris_bank.hip` | the Building Bank: houses and industry from the Building HDA |
| `Library/metropolaris_deploy.hip` | Deploy: Library assets matched to the buildings |
| `Library/metropolaris_direct.hip` | Deploy Asset by dragging a Library asset onto a building |
| `Library/metropolaris_showcase.hip` | buildings made with the Building HDA in a city |
| `Library/metropolaris_stamps.hip` | Building Stamp: a landmark tower, setback towers and a factory |
| `Library/metropolaris_tags.hip` | tagged assets placed by their tags |
| `Library/metropolaris_lod.hip` | level of detail by distance |

## Look_Publish

| Scene | What it shows |
|---|---|
| `Look_Publish/metropolaris_lighting_v001.hip` | 1.59: street lamps and traffic signals at Night with Lookdev > Lighting and the Lookdev HUD (F6 > L). |
| `Look_Publish/metropolaris_lighting_v002.hip` | 1.60 with Fast Preview on. Disable it before rendering. Open it with `launchers/Open Lighting Demo.cmd` |
| `Look_Publish/metropolaris_render_v001.hip` | 1.60. Render & Sample with Street at night, city IDs, light groups, Cryptomatte and a USD Render ROP. |
| `Look_Publish/metropolaris_atmosphere.hip` | industrial smog at dusk, an animated shot |
| `Look_Publish/metropolaris_aov.hip` | 1.36: lighting AOVs, ID AOVs and Cryptomatte at dusk, with Karma Render Settings and a USD Render ROP so the Karma viewport lists every plane |
| `Look_Publish/metropolaris_publish.hip` | 1.36: a city with Building Bank buildings, published (relative paths, proxies and full models) and rendered with ID AOVs and Cryptomatte |
| `Look_Publish/metropolaris_waterfront.hip` | a waterfront block with a pinned shop at dusk, ready to publish, widen the avenue and republish |
