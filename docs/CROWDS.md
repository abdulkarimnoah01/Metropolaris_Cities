# Crowds in 1.42 (Whole City population in 1.51)

Open [the Houdini 22 demo](../h22/metropolaris_crowds_v003.hip). Select Metropolaris, press Enter over the viewport, then **F6** and **C**. City generates the rounded corners internally. See [Streets](REFERENCE.md#streets-in-141) for changing the layout.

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
- Walk Network shows sidewalk paths, crossings and demand circles under Guide purpose. Select Proxy for articulated capsules and Render for Electra. Leave Electra Pose Library blank for capsules in both.
- Set Crowd Cache Folder to reuse a USDC layer across sessions. Otherwise the latest layer stays in memory. The layer references the pose library, so preserve its path. Use the per-instance activity array on `Crowds/Pedestrians` to inspect idle (0), walking (1), queued (2) and crossing (3).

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
