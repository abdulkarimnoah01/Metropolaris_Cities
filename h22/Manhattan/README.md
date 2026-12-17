# Manhattan case study

Three groups of scenes built on the same Midtown and lower Manhattan plan. The kit buildings (KitBash3D Manhattan) are not
included; without them the scenes use the 36 generated buildings of `buildings/manhattan` or layout proxies.

| Folder | Start with | For |
|---|---|---|
| [Live](Live) | `metropolaris_manhattan_live_v004.hip` | the street benchmark: moving traffic, crowds and paving. Start at frame 97. v002 and v003 are earlier versions |
| [Aerial](Aerial/README.md) | `metropolaris_manhattan_live_v008.hip` | Midtown Aerial at dusk in City 1.60 with lighting, render settings and local kit selection. v007 keeps the daylight setup |
| [Overview](Overview) | `metropolaris_manhattan.hip` | lower and mid Manhattan, 21,263 buildings |

The numbers, the build steps and the benchmark are in [docs/MANHATTAN.md](../../docs/MANHATTAN.md) and
[docs/MANHATTAN_CASE_STUDY.md](../../docs/MANHATTAN_CASE_STUDY.md). The scenes sit three folders below the repository root, so
they read `$HIP/../../../fixtures` and `$HIP/../../../buildings`.
