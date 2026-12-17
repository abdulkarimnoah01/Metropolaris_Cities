# Manhattan Live 1.43 · 13 December 2026

Open [the portable scene](../../h22/Manhattan/Live/metropolaris_manhattan_live_v002.hip) in Houdini FX 22.0.368.
Start at frame 97 through `/World/Cameras/Fifth_34th`, then try `/World/Cameras/Crosswalk` and frames 1–240.
Inspect `/stage/Metropolaris`, `/stage/Midtown_Paving` and `/stage/karmarendersettings`.
The public scene uses generated buildings, procedural paving and animated proxies. Detailed paving covers
360 × 340 m around Midtown. Camera LOD holds frame 1 for static cameras.

## Baseline and next work

The 1.43 headless checks found 19,165 buildings, 2,026 vehicles including 718 drivers, and 920 pedestrians.
Six frame changes caused no generator or paving recooks. The initial sandbox cook took 123 seconds. The repackaged H22 sandbox took 102 seconds and retained 81 animation samples for each moving population.
The public Karma check used frame 97 with distant instances filtered. Interactive FPS remains unmeasured.

1. Time the first GUI draw of this public scene on the work PC. Record peak memory and playback FPS.
   Check the six HUD sections, signals, crossings and paving at street level.
2. Compare the full network with a single USD Sublayer exported from the render branch at frame 97.
   Keep the editable HIP intact. A snapshot cannot test the HUD or editing.
3. The separate local v008 KitBash and Electra scene passed headless checks but stalled before GUI draw
   at roughly 39 GB working memory. Its isolated USD preview opened. The cause remains unknown.
   That scene, its preview cache and licensed assets stay local. Do not assume the public HIP has the same issue.

See [rebuild instructions](../MANHATTAN.md), [builder](../../tools/build_midtown.py) and
[playback test](../../tests/validate_midtown.py). Save edits as a new version, starting with v003.
