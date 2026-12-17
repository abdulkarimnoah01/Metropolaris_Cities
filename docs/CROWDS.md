# Crowds

## Lightweight character proxies in City 1.54

1. Choose **Houdini VK** in Solaris. Display **Proxy** purpose and hide **Render** purpose.
2. Enable **Crowds → Lightweight Character Proxies** on City or **Lite Proxy** in the Crowds HUD. Turn it off to return to the default articulated guides.
3. For close shots, switch to **Render** purpose to inspect the original full characters. The toggle only changes proxy geometry. It leaves the viewport renderer and purpose settings under your control.

Each pulled character shares reduced geometry across its poses, targeting about 650 faces. The meshes follow the original animation samples and use vertex colors sampled from the source material. Faces, small clothing patterns and complex materials are approximate. Electra uses its authored display color. Static model pulls and the explicit capsule-only agent keep their generic guides.

The optional preview runs downstream of the simulation. The first use builds a cached USD layer for the current crowd shot. Switching views reuses that layer until the source changes. Render meshes remain available, so this reduces viewport geometry without removing the full shot from memory. Keep preview layers containing derived characters private.

## Pull rigged agents in City 1.54

1. Select the City and open **Crowds**. Choose **Ambient** or **Intelligent** and set the population.
2. Click **Pull Agents** in the parameters or the Crowds HUD. The picker reads the active Solaris Asset Gallery and the Metropolaris Asset Library. To use another catalog, set **Agent Gallery** to its `assetCatalog.db` before opening the picker. **Exclude Characters** hides comma-separated names or USD file stems from the picker.
3. Choose the source, search and tick characters, or use **Select visible**. Check **Selected only** with **All sources** to review the cast. Click **Apply agents**. Incompatible rigs report the file and problem before any selection is saved.
4. Use **Render** purpose for the animated skins and **Proxy** for lightweight guides. **Relaxed Street Arms** swings compatible arms opposite the stride. Turn it off for the source poses. **Clear selection → Apply agents** restores the previous source. Selecting a new set through **Static Models / Pull Assets** clears the rigged cast.

The database is read-only. The HIP stores selected USD paths. Keep those files, payloads and textures accessible. No library import or building redeploy is required. Each character gets one idle and four staggered walking prototypes. The simulation controls travel and keeps each pedestrian's identity through turns, waits and crossings. Character choice cycles evenly through the selection.

**Supported rigs.** Supply a forward-facing (+Z after conversion to Y-up) USD default component with one skeleton and weighted visible meshes under a SkelRoot. Set units on the stage. The adapter selects the `model=rigged` variant when available. It uses `clip=idle` and `clip=walk` variants or named UsdSkelAnimation prims, with a procedural fallback for missing clips on common humanoid skeletons. Examples of supported joint names include LeftUpLeg, LeftLeg, LeftArm and LeftForeArm or UpperLeg_L, LowerLeg_L, UpperArm_L and Forearm_L with their right-side counterparts.

The adapter samples skinning into shared mesh poses. It keeps UVs and material bindings, removes horizontal root travel and grounds the feet. It does not auto-rig static geometry, solve per-foot contacts or transfer facial blend shapes. Use referenceable USD materials. Keep generated crowd layers containing character geometry private.

## Test Geometry Electra in City 1.54

1. On City 1.54 open **Crowds**. Leave **Default Agent** on **Test Geometry: Electra**.
2. Set **Simulation** to **Ambient** for walkers, **Intelligent** for crossings that account for traffic, or **Static** for a still. New cities start with simulation off.
3. In Solaris, switch from **Proxy** to **Render** purpose to see Electra. Proxy keeps the articulated figures for layout. Use **Articulated Proxies** under Default Agent for capsules in both purposes.

Electra uses Houdini's built-in geometry with a simple display color. The first active cook prepares poses in memory. Animated crowds share an idle cycle and four walking phases. No external library or FBX is required. A saved crowd layer includes the generated poses, so keep these local caches out of version control.

**Pull Agents** takes priority over static models. **Static Models / Pull Assets** takes priority over **Electra Pose Library**, which takes priority over **Default Agent**. To restore Electra, clear the pulled selection and the library path. The HUD shows the selected source under Motion.

## Earlier demo

Open [the Houdini 22 demo](../h22/Traffic_Crowds/metropolaris_crowds_v003.hip). Select Metropolaris, press Enter over the viewport, then **F6** and **C**. City generates the rounded corners internally. See [Streets](REFERENCE.md#streets-in-141) for changing the layout.

The demo opens with animated proxies and needs no clip downloads. Full Electra geometry is optional. The release excludes third-party scans, FBX files and baked character geometry.

## Populate the whole city (1.51)

Open **Crowds**, choose **Population → Whole City** (or press **Populate City** in the HUD). Every sidewalk fills by **Crowd Density**, in pedestrians per 100 m of sidewalk, with no brushing. Off becomes Ambient on the first click. The count follows the plan: a street grid of 1.2 km at density 30 holds about 20,000 people and cooks in seconds, and the HUD shows the people it placed.

- **Where.** The generator records a demand field per 40 m cell: each lot adds its district weight (skyscraper 2.2, commercial 1.8, park 1.2, residential 1.0, suburban 0.45, industrial 0.25, farm 0.05) times 0.5 plus its height over 60 m (capped at 200 m). Downtown streets get more people than industrial edges. Painted Population Zones multiply on top, so a zero zone still empties a place and a brush is optional.
- **When.** Time of Day scales the count: 0.25 at night, 1.3 in the rush hours, 1.0 at midday.
- **How many.** Raising the density keeps everyone already placed and adds more. The limit is 100,000 pedestrians; a larger request is cut with a node warning.
- **Cost.** All pedestrians are simulated over the shot. On a 1.5 km grid with 82 km of sidewalk, density 8 placed 6,569 people in 2.9 s and density 30 placed 24,633 in 10.1 s (Ambient, 120 samples; Intelligent 3.5 s and 11.8 s), with USD layers of 16 and 61 MB. Use Sample Every 3 or more for layout, and a Crowd Cache Folder for reuse.
- **Population Target** stays available for small crowds and keeps its 1.50 behaviour.

## Direct the shot

- Off preserves existing city scatter. The other modes hide the old People instancers in the downstream layer. Static holds a single pose. Ambient animates paths. Intelligent checks Standard traffic signals and the sampled vehicle trajectories before crossing. With vehicles disabled, crossings are free.
- Traffic First Frame and Last Frame set the shared shot range. Use the Crowds sample spacing for pedestrian transforms. Try 1 for close work or 2 for layout.
- The HUD changes the target by 25 per click. Rush, Noon and Night set the city hour. Commuting hours increase pace and reduce the initial dwell probability.
- Click to add a circular demand zone, Ctrl-click for zero spawn weight, Shift-click to erase the most recent circle under the cursor. Adjust Zone Radius and Zone Demand before clicking. The last circle at each location wins. The population target is citywide. Exclusion affects initial placement only.
- Walk Network shows sidewalk paths, crossings and demand circles under Guide purpose. In City 1.51 and earlier, an empty Electra Pose Library gives capsules in both Proxy and Render when no models are pulled.
- Set Crowd Cache Folder to reuse a USDC layer across sessions. Otherwise the latest layer stays in memory. Preserve any custom model and pose library paths. Use the per-instance activity array on `Crowds/Pedestrians` to inspect idle (0), walking (1), queued (2) and crossing (3).

## Prepare local motion

Run in a separate Houdini 22 hython process from the project root. Use a new library filename for every bake. Set **Crowds > Electra Pose Library** to the resulting USDC file. Switch to Render purpose to see the skin. Keep the generated file available when moving the scene.

```powershell
hython tools/build_electra.py --out cache/crowds/electra_custom.usdc --rest "path/to/T-Pose.fbx" --walk "path/to/Walking.fbx" --idle "path/to/Idle.fbx"
hython tools/build_electra.py --out cache/crowds/electra_procedural.usdc
```

Omit --walk or --idle to generate a procedural fallback for that role. Use a single cycle of motion per clip. The importer samples joint directions from namespace-stripped Mixamo names and applies them to Electra's rest lengths through KineFX and Bone Deform. Navigation owns translation. Walk cycles are normalized to one second and idle to three seconds. The optional --rest checks the source skeleton. The optional --run bakes a separate mesh for inspection, currently unused by playback. Keep all FBXs and derived caches local.

## Scope

The graph follows ground street spans and joins coincident corner endpoints. Skew intersections can have disconnected returns. Pedestrians use local route choices and directional queue spacing. They anticipate vehicles but cannot command a vehicle to yield. Large sample steps, merges, props and sharp turns can still produce intersections. No guaranteed collision-free motion, per-foot IK, gait blending, destination schedules, group or seat reservations, hero direction, or camera-based simulation tiers yet. The shared Electra mesh has a simple display color. The clock changes motion probabilities, without assigning persistent citizen lifepaths.

The [Cities: Skylines II citizen design](https://www.paradoxinteractive.com/games/cities-skylines-ii/features/citizen-simulation-lifepath) informed the time-of-day behavior.
