# Crowds in 1.42

Open [the Houdini 22 demo](../demos/metropolaris_crowds.hip). Select Metropolaris, enter Interactive mode and press **C**. Keep the downstream sidewalk node displayed for rounded corners. The included street layout is cached. See [Streets](REFERENCE.md#streets-in-141) for changing the layout.

The demo opens with animated proxies and needs no clip downloads. Full Electra geometry is optional. The release excludes third-party scans, FBX files and baked character geometry.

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
