# Metropolaris status

Keep this file under 60 lines. Update it when a version is released or work starts or stops.

## Versions
- Released **1.58 Signals**, 16 December 2026, tag `v1.58`. Houdini 22.0.368.
- Start with [Signals v002](../h22/metropolaris_signals_v002.hip) and the [handoff](HANDOFF.md).
- Next development version is 1.59. Leave the 1.58 HDAs and versioned HIPs intact.

## Paths
- Code trunk is the root of the `metropolaris-city` checkout on `main`. Find it with `git rev-parse --show-toplevel`.
- Private master is the separate Metropolaris workspace for production scenes, licensed demos and old HDAs.
  Keep workstation paths in local notes.

## In progress
- No active claims.

## Open items
- After 1.58 is committed:
  - bring master's 1.56-only work into this repo (`tools/build_manhattan_live_v009.py`, the full City and Building
    suites); the v009 scene stays private (KitBash);
  - move this checkout out of master and point master's `$HIP/otls` junctions at it;
  - add `VERSION`, `tools/bump_version.py`, `tools/run_suites.py` and a guarded `tools/release.py`;
  - move per-release logs from HANDOFF.md to `docs/RELEASES.md`.

## Known issues
- Master's `tools/make_release.py` cannot build a release (its h22 layout differs); release from this checkout only.
