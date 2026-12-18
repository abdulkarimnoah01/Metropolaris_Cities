# Metropolaris status

Keep this file under 60 lines. Update it when a version is released or work starts or stops.

## Versions
- **1.60** for Houdini 22.0.368 includes independent lighting masters, Fast Preview, Lookdev recovery and Render & Sample.
- Start with [Manhattan Aerial v012](../h22/Manhattan/Aerial/metropolaris_manhattan_live_v012.hip) in daylight, [Render v001](../h22/Look_Publish/metropolaris_render_v001.hip) or [Lighting v002](../h22/Look_Publish/metropolaris_lighting_v002.hip). See the [handoff](HANDOFF.md).
- v009 keeps the bounded dusk setup. Avoid full-light v008 for editing after a reported GPU timeout. Live viewport retest pending.

## Paths
- Code trunk is the root of this checkout on `main` (repo `Metropolaris_Cities`; the owner's folder is still `metropolaris-city`). Find it with `git rev-parse --show-toplevel`.
- Private master is the separate Metropolaris workspace for production scenes, licensed demos and old HDAs.
  Keep workstation paths in local notes.

## In progress
- Codex · City 1.60 release and portable Manhattan scene · 2026-12-18

## Open items
- Bring the full City suite (`validate_metropolaris.py`, at 1.46 in the private master) up to date with 1.58:
  with `METROPOLARIS_TEST_SLOW=2` it stops at line 472, "ground pad not colour coded" (regression or intended).

## Known issues
- Release only from this checkout (`tools/release.py`); the private master cannot build a package.
