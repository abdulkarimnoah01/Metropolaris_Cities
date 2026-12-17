# 1.59 Street and traffic lighting · design

Status: draft for the owner's approval · 17 December 2026 · Houdini 22.0.368 only

## Intent

The owner wants full, organised control of the street-lamp and traffic-signal light in a Metropolaris city, in two
places: the Lookdev tab and the viewport. The concept images and the prototype in the owner's `Metropolaris_Lighting`
zip are the inspiration (Lookdev › Lighting with Streetlights / Traffic signals / Render sections; a Lighting HUD in the
viewport). In 1.58 street lamps give no light at all (no light prim, no emissive bulb); signals have lens emission and
one disk-light spill per head, with two sliders on the Traffic tab.

The controls the owner named: **intensity and exposure, colour or colour temperature, softness or spread.**

## Goals

1. Every street lamp lights the street at night (Karma CPU and XPU), with a visible glowing bulb.
2. One city-wide set of controls for lamps and one for signals, in a new **Lookdev › Lighting** folder.
3. The same controls in a viewport **Lookdev HUD**, so the owner can adjust while looking through the camera.
4. Lamps and signals read as lit in the Houdini GL / VK viewport, not only in Karma.
5. Changing a lighting control never rebuilds the city (generate, sidewalks and optimize stay cached).

## Non-goals (1.59)

- Per-district, per-street or per-lamp values, the overhead light map, selection tools and saved sets. The owner said
  city-wide is enough **for now**; the design must not block adding them later (see "Later").
- Vehicle head, tail and brake lights.
- A time-of-day bar or new sky. The existing Lookdev Light menu (Day, Dusk, Night, ...) stays the only sky control.
- Changing traffic timing or the signal phase logic.

## Anti-goals (a failure even if it works)

- Thousands of individual light prims that make Manhattan-size cities slow to open, cook or render.
- A lighting slider that recooks the generator (an 80 s wait on Manhattan Live v009).
- Renamed or removed parameters: saved scenes would lose values.
- A second, competing way to set the signal look (the owner's "one way per task" rule).

## Decided

| Topic | Decision | Who |
|---|---|---|
| Scope | One city-wide set for lamps, one for signals | Owner |
| Controls | Intensity, exposure, colour, colour temperature, spread (cone angle), softness (cone edge) | Owner |
| Places | Lookdev tab **and** viewport HUD; lit look in the GL/VK viewport too | Owner |
| Light per lamp | A real light inside the instanced street-light prototype, so one prim drives every lamp | Claude, tested |
| New stage | A `lighting` Python LOP after `traffic_signals`, reading only lighting parameters | Claude |
| Signal controls | `traffic_glow` and `traffic_spill` move from Traffic to Lookdev › Lighting, names unchanged | Claude |

Evidence for "light per lamp": a husk test with 9 sphere lights in a PointInstancer prototype against the same 9 as
plain prims gave the same image on **KARMA CPU** (mean 0.22972 against 0.22964) and **KARMA XPU** (0.23095 against
0.23097). Instanced lights are therefore rendered and cost one prim per lamp model, not per lamp.

## Design

### Lookdev › Lighting (parameters)

A new folder after Light and Window Occupancy, two groups, each with an Enabled toggle. Defaults are the "on" values.

**Street lamps** (new parameters, prefix `lamp_`)

| Parameter | Label | Default | Range | Writes |
|---|---|---|---|---|
| `lamp_on` | Enabled | on | | lamp lights and bulbs active |
| `lamp_when` | Lit | Night and Dusk | Night and Dusk / Always / Never | follows the Light menu, or forced |
| `lamp_intensity` | Intensity | 1.0 | 0–10 | `inputs:intensity` multiplier |
| `lamp_exposure` | Exposure | 0 | −5–10 stops | `inputs:exposure` |
| `lamp_color` | Colour | white | colour | `inputs:color` |
| `lamp_temp_on` | Use Temperature | on | | `inputs:enableColorTemperature` |
| `lamp_temp` | Temperature (K) | 3200 | 1500–10000 | `inputs:colorTemperature` |
| `lamp_spread` | Spread | 110° | 10–180 | `inputs:shaping:cone:angle` (half angle = spread / 2) |
| `lamp_softness` | Softness | 0.4 | 0–1 | `inputs:shaping:cone:softness` |
| `lamp_bulb` | Bulb Glow | 1.0 | 0–10 | emission of the bulb material (viewport and render) |

**Traffic signals** (existing `traffic_glow`, `traffic_spill`, `traffic_light_limit` move here unchanged, plus new
`sig_` parameters for the spill look)

| Parameter | Label | Default | Range | Writes |
|---|---|---|---|---|
| `sig_on` | Enabled | on | | signal lens emission and spill |
| `traffic_glow` | Lens Emission | 6 (as today) | 0–25 | lens material emission |
| `traffic_spill` | Light Spill | 1 (as today) | 0–5 | spill light intensity multiplier |
| `sig_exposure` | Spill Exposure | 0 | −5–10 | spill `inputs:exposure` |
| `sig_red` / `sig_amber` / `sig_green` | Red / Amber / Green Gain | 1 | 0–5 | per colour, lens and spill |
| `sig_spread` | Spill Spread | 106° (today's 53° half angle) | 10–180 | spill cone angle |
| `sig_softness` | Spill Softness | 0.6 (as today) | 0–1 | spill cone softness |
| `traffic_light_limit` | Max Direct Lights | 24 (as today) | 0–128 | unchanged behaviour |

Signal colour stays the lens colour (red, amber, green); there is no temperature for signals. All lighting parameters
join a new parameter class `LIGHT_ONLY` (like `atmo_only`), read only by the `lighting` stage.

### The `lighting` stage

A new Python Script LOP `lighting` after `traffic_signals`, before the overrides sublayer. It reads only `LIGHT_ONLY`
parameters and the Light menu, so a slider edit recooks this node alone.

- Street lamps: for each street-light prototype under the city's tiles (the `light` dressing kind; kit or built-in),
  it authors once a `SphereLight` child (radius about 0.15 m, `ShapingAPI` cone aimed down) at the bulb and a bulb
  material with emission. Then it sets the lamp attributes from the parameters on those few prototype prims.
- Bulb position: the prototype's prim named like `bulb`, `lamp`, `light` or `glass` if the model has one; otherwise the
  top of the model's bound, offset 0.6 m toward the street side (-Z, the dressing's facing convention). The position is
  computed once per model and kept in the stage's cache.
- Where the light goes: on the prototype root, which `view_proxies` leaves non-instanceable (its `render` and
  `proxy` children are instanceable, and opinions under an instanceable prim are ignored). With Instancer Merge on,
  optimize clones prototypes to `<city>/Merged/.../Prototypes`; the stage handles those clones the same way.
- Lookdev master off (`look_on`): the city authors no lights of its own, so lamps are off unless Lit is Always.
- Default brightness: the base intensity is chosen so the defaults read right on Manhattan Live v009 at Night in
  Karma (checked in the v009 test below); the sliders are multipliers on that base.
- Signals: `cook_signals` keeps reading `traffic_glow`, `traffic_spill` and `traffic_light_limit` as in 1.58 (the
  parameters only move to the Lookdev tab). `lighting` applies the new `sig_*` controls on top: per-colour gains on
  the lens emission and the spill colour, spill exposure, cone and softness, and Enabled. The user still has one
  control per look; a Lens Emission or Light Spill edit recooks `traffic_signals` as in 1.58 (0.3 s on the grid test).
- Each lamp light gets `mp:role` = `street` and `mp:fixture` = its prototype path; each spill light gets
  `mp:role` = `signal` and `mp:fixture` = the signal tag. These are the prototype's attribute names, so the later
  light map can find them. `mp:district` waits for per-district values (the stage does not know districts cheaply).

### Viewport: Lookdev HUD

A seventh Section HUD, **Lookdev** (key L in Edit Mode, tool token `lookdev` appended to the mode list), next to Plan / Layout, Key Zones, Vegetation, Atmosphere, Traffic and Crowds, built
with the existing `section_huds.py` / `section_hud_overlay.py` pattern and the `hud_icon` style.

- Two collapsible groups, Street lamps and Traffic signals, with the parameters above as sliders, a colour swatch and
  the Lit menu. They are the same parameters (no copies), so HUD and parameter pane always agree.
- Sliders commit on release (one cook per drag), like the 1.39 HUDs.
- A Light row with the Lookdev Light menu (Day, Dusk, Night, ...) so the owner can switch to Night from the viewport.

### Lit look in the GL / VK viewport

- The bulb material's emission shows in Houdini GL / VK without lights, so lamps read as lit at any camera distance.
- Real lamp lights in the GL viewport: Houdini's viewport draws a limited number of lights. The HUD gets a "Preview
  lights in viewport" toggle that, when on, authors plain copies of the lamp lights closest to the shot camera (count `lamp_view_limit`, default
  32) with purpose `proxy` for the GL / VK viewport. A husk test showed Karma CPU and XPU render proxy-purpose
  lights too, so the toggle is viewport only and its help says to turn it off before rendering.
- This part is GUI-only; it needs the owner's check in Houdini 22 (VK and GL).

## Testing

- New `tests/validate_lighting.py` (HYTHON): a grid city with street lights at Night has one light per lamp model
  (instanced), each slider writes the expected USD attribute, a lighting edit does not recook `generate`, `sidewalks`
  or `optimize`, the Lit menu follows Day and Night, and signal gains scale lens and spill.
- Karma check (KARMA CPU and XPU): a small husk render at Night is brighter on the street with lamps on than off.
- The existing signal suite (`validate_signals.py`) must still pass with the moved parameters.
- Manhattan Live v009 (private master): open with City 1.59, Night, time the lighting edit, render one frame. Saved as
  the next version (v010), never over v009.
- GUI (owner): the Lookdev HUD, the GL / VK lit look and the viewport light preview.

## Release and repository (1.59)

- 1.59 is the first release of the new public repository **`Metropolaris_Cities`**, the successor of
  `metropolaris-city` with full history; the owner is the sole contributor.
- The updater's source (`UPDATE_SOURCE` in `tools/make_release.py` and `src/hda_update.py`) points at the new repo, so
  installed copies find 1.59 and later. 1.58 installs still check the old repo; that repo keeps a final note pointing to
  the new one, and the owner decides whether to archive it after 1.59 is published.
- Creating the repo, pushing and publishing need the owner's go at release time.

## Later (kept possible, not built)

Per-district and per-selection values, the light map with pick, box, lasso and brush, saved sets, vehicle lights and
a time-of-day bar. The `mp:*` attributes and the `LIGHT_ONLY` stage are where those attach.

## Left to the builder

Exact widget layout in the HUD, icon choice, the bulb material network, and how the bulb position is found for each
street-light model in the built-in and kit libraries.
