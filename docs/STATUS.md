# Metropolaris status

Keep this file under 60 lines. Update it when a version is released or work starts or stops.

## Versions
- Released **1.59 Street and traffic lighting**, 17 December 2026, tag `v1.59`, the first release of
  `abdulkarimnoah01/Metropolaris_Cities` (successor of `metropolaris-city`, full history). Houdini 22.0.368.
- Start with [Lighting v001](../h22/Look_Publish/metropolaris_lighting_v001.hip) and the [handoff](HANDOFF.md).
- Development **1.60** includes [Manhattan Aerial v008](../h22/Manhattan/Aerial/metropolaris_manhattan_live_v008.hip) at dusk with independent lighting switches, [Render v001](../h22/Look_Publish/metropolaris_render_v001.hip) with Render & Sample, [Lighting v002](../h22/Look_Publish/metropolaris_lighting_v002.hip), Lookdev recovery and Fast Preview. Leave the 1.59 HDAs and versioned HIPs intact.

## Paths
- Code trunk is the root of this checkout on `main` (repo `Metropolaris_Cities`; the owner's folder is still `metropolaris-city`). Find it with `git rev-parse --show-toplevel`.
- Private master is the separate Metropolaris workspace for production scenes, licensed demos and old HDAs.
  Keep workstation paths in local notes.

## In progress

## Open items
- Release notes for the next version: demo scenes moved into `h22/<Topic>/` folders (CHANGELOG, README); the ZIP's `demos/` alias follows the same tree.
- Bring the full City suite (`validate_metropolaris.py`, at 1.46 in the private master) up to date with 1.58:
  with `METROPOLARIS_TEST_SLOW=2` it stops at line 472, "ground pad not colour coded" (regression or intended).

## Known issues
- Release only from this checkout (`tools/release.py`); the private master cannot build a package.
