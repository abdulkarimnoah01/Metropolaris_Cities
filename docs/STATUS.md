# Metropolaris status

Keep this file under 60 lines. Update it when a version is released or work starts or stops.

## Versions
- Released **1.58 Signals**, 16 December 2026, tag `v1.58`. Houdini 22.0.368.
- Start with [Signals v002](../h22/metropolaris_signals_v002.hip) and the [handoff](HANDOFF.md).
- In development: **1.59 Street and traffic lighting** (VERSION 1.59, built and tested, not released). It becomes the first
  release of the successor repository `Metropolaris_Cities`; creating that repository and publishing wait for the owner.
  Leave the 1.58 HDAs and versioned HIPs intact.

## Paths
- Code trunk is the root of the `metropolaris-city` checkout on `main`. Find it with `git rev-parse --show-toplevel`.
- Private master is the separate Metropolaris workspace for production scenes, licensed demos and old HDAs.
  Keep workstation paths in local notes.

## In progress
- Claude - 1.59 street and traffic lighting (src/lighting.py, Lookdev > Lighting, the Lookdev HUD, tests/validate_lighting.py), plan docs/superpowers/plans/2026-12-17-street-signal-lighting-1.59.md - 2026-12-17.
  the private Manhattan Live v009 - 2026-12-16.

## Open items
- Bring the full City suite (`validate_metropolaris.py`, at 1.46 in the private master) up to date with 1.58:
  with `METROPOLARIS_TEST_SLOW=2` it stops at line 472, "ground pad not colour coded" (regression or intended).

## Known issues
- Release only from this checkout (`tools/release.py`); the private master cannot build a package.
