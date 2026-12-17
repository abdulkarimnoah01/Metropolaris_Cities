# Brainstorming — Metropolaris architecture and artist customization

**Answered by Codex (OpenAI)** · **16 December 2026**  
**Version discussed** · Metropolaris 1.58 · Houdini 22.0.368

## Original question

```text
most of metropolaris now is python code only \
but is this way more efferent than a mix of python code and native houdini nodes? i mean if i or any artist want to dive in to make custom edits directly?
```

## Answer

Honestly, **I recommend moving Metropolaris toward a hybrid architecture.** Especially if you want it to become a professional tool that other Houdini artists and studios can customize.

The current Python-heavy approach has advantages, but artist accessibility is one of its biggest weaknesses.

## 1. Python vs native Houdini vs hybrid

| Feature | Python-heavy | Native Houdini | Hybrid |
|---|---|---|---|
| City planning algorithms | Excellent | Moderate | Excellent |
| Large geometry processing | Moderate | Excellent | Excellent |
| Multithreading | Limited in Python loops | Strong for suitable SOPs | Strong |
| USD authoring | Excellent | Good | Excellent |
| Artist customization | Difficult | Excellent | Excellent |
| Debugging visually | Difficult | Excellent | Excellent |
| Procedural modeling | Moderate | Excellent | Excellent |
| Custom viewport tools | Excellent | Limited | Excellent |
| Cache management | Excellent | Good | Excellent |
| Studio pipeline integration | Good | Excellent | Excellent |

These are architectural assessments. We haven't benchmarked equivalent implementations yet.

## 2. Where Metropolaris stands today

I reviewed the actual 1.58 architecture.

The City HDA currently looks approximately like this internally.

```text
METROPOLARIS CITY
│
├── Generate             Python LOP
├── Sidewalks            Python LOP
├── Optimize             Python LOP
├── Atmosphere           Python + native SOPs
├── Traffic              Python LOP
├── Crowds               Python LOP
├── Crowd Preview        Python LOP
├── Traffic Signals      Python LOP
├── Overrides            Sublayer LOP
└── OUTPUT
```

An artist diving inside encounters relatively few nodes containing substantial amounts of Python logic.

For comparison, **our Building HDA already uses 151 native SOP nodes**, including VEX, with no Python cooking nodes in its geometry network.

That's much closer to how I would like the modeling side of Metropolaris to work.

### Current performance

From our latest Manhattan benchmark:

| Operation | Time |
|---|---:|
| Lots and blocks | 17.1 s |
| Zoning and heights | 27.5 s |
| Setup | 47.4 s |
| USD tile authoring | 12.5 s |
| Camera and LOD | 41.7 s |
| Complete initial cook | 215.9 s |

The scene contained 19,121 buildings, 718 drivers and 920 pedestrians.

Python caching is already doing something valuable here. Scrubbing the timeline didn't recook the city generator or sidewalks.

We should preserve that behavior.

## 3. My proposed architecture

I would keep Metropolaris as **one unified Solaris HDA** externally, with organized, editable subsystems internally.

```text
METROPOLARIS CITY
│
├── 01  PLAN & LAYOUT
│   ├── Python · Planning engine
│   ├── SOPs   · Street curves
│   ├── SOPs   · Block generation
│   └── VEX    · Parcel attributes
│
├── 02  TERRAIN
│   ├── HeightFields
│   ├── Masks
│   ├── Road projection
│   └── Terrain deformation
│
├── 03  ROADS & INFRASTRUCTURE
│   ├── SOPs   · Road profiles
│   ├── SOPs   · Intersections
│   ├── SOPs   · Sidewalks and curbs
│   ├── VEX    · Lane attributes
│   └── SOPs   · Markings and UVs
│
├── 04  BUILDINGS
│   ├── Python · Asset selection
│   ├── SOPs   · Procedural buildings
│   ├── VEX    · Placement points
│   └── USD    · Instancing
│
├── 05  VEGETATION
│   ├── Masks
│   ├── Scatter
│   ├── Attribute randomization
│   └── USD instancing
│
├── 06  TRAFFIC
│   ├── Python · Routing and signals
│   ├── SOPs   · Lane network
│   ├── VEX    · Vehicle transforms
│   └── USD    · Animated instances
│
├── 07  CROWDS
│   ├── Python · Behavior and routing
│   ├── SOPs   · Walkable surfaces
│   ├── KineFX · Character animation
│   └── USD    · Crowd instances
│
├── 08  LOOKDEV
│   ├── Material Library
│   ├── MaterialX
│   └── Material assignments
│
├── 09  OPTIMIZATION
│   ├── Camera culling
│   ├── LOD
│   ├── Proxy / Render
│   └── USD caching
│
├── 10  ARTIST OVERRIDES
│
└── OUTPUT
```

Each subsystem would have named inputs, outputs, network boxes, comments and clearly identified customization points.

## 4. What I would keep in Python

Python is still extremely useful for the intelligence behind Metropolaris.

| System | Recommended technology |
|---|---|
| Interactive HUD | Python / PySide6 |
| Asset Library | Python |
| OSM and GIS importing | Python |
| City planning | Python + geometry algorithms |
| District rules | Python |
| Traffic routing | Python initially |
| Pedestrian decisions | Python initially |
| Asset selection | Python |
| USD composition | Python / USD |
| Undo and authored edits | Python |
| Cache management | Python |

## 5. What I would migrate toward native Houdini

| System | Recommended technology |
|---|---|
| Road geometry | SOPs |
| Road profiles | Sweep / PolyFrame / VEX |
| Sidewalks | SOPs + existing geometric planner |
| Curbs and medians | SOPs |
| Road markings | SOPs + MaterialX |
| Terrain | HeightFields |
| Vegetation distribution | Scatter SOPs + VEX |
| Vehicle placement | Points + attributes |
| Street furniture | Points + attributes |
| Procedural buildings | Native SOP networks |
| Character animation | KineFX |
| Artist look development | Material Library LOPs |

The existing geometric planner can continue solving difficult intersections and polygon clipping while native SOPs handle the visible geometry.

## 6. The most important feature — Artist Edit Networks

This is what I would prioritize before attempting a large architectural rewrite.

Imagine an artist diving into the Roads subsystem and finding this:

```text
        GENERATED ROAD CURVES
                  │
          Resample / Orient
                  │
          Generate Road Mesh
                  │
       ┌─────────────────────┐
       │  ARTIST EDITS       │
       │                     │
       │  Add your SOPs here │
       │                     │
       └─────────────────────┘
                  │
             OUT_ROADS
```

They could add a custom bevel, change the curb profile, introduce road damage or create their own UV treatment.

The same principle applies to scattering.

```text
        GENERATED TREE POINTS
                  │
          Density Attributes
                  │
       ┌─────────────────────┐
       │  ARTIST EDITS       │
       │                     │
       │  Paint SOP          │
       │  Attribute Wrangle  │
       │  Group / Blast      │
       └─────────────────────┘
                  │
             OUT_POINTS
                  │
           USD Instancing
```

Houdini supports **editable subnetworks inside locked HDAs**, allowing an artist to modify designated areas while the core definition remains protected. [SideFX documentation](https://www.sidefx.com/docs/houdini/ref/windows/optype.html)

Solaris also provides [SOP Modify](https://www.sidefx.com/docs/houdini/nodes/lop/sopmodify.html), which offers a useful path for targeted geometry customization downstream.

We should support both approaches.

## 7. Performance considerations

I wouldn't convert everything into native nodes blindly.

A badly designed native network could easily become slower than our existing implementation, particularly if it creates thousands of individual nodes or repeatedly converts entire cities between SOPs and USD.

The hybrid architecture should follow these principles:

- One network per subsystem, never one network per building.
- Process geometry in batches.
- Keep stable IDs across regenerations.
- Preserve packed geometry and USD point instancing.
- Cache unchanged tiles independently.
- Keep simulation separate from static generation.
- Allow artist edits to affect only the necessary subsystem.
- Avoid unpacking the entire city for local modifications.

## 8. Recommended development roadmap

| Version | Proposed focus |
|---|---|
| **1.59** | Internal network organization, artist edit subnetworks and performance profiling |
| **1.60** | Native road, sidewalk, curb and marking geometry |
| **1.61** | Native scattering, vegetation and street dressing |
| **1.62** | Terrain and HeightField integration |
| **1.63** | Traffic and crowd geometry optimization |
| **1.64** | MaterialX networks, lookdev and advanced USD overrides |

Every migration should be benchmarked against the existing Manhattan project for generation time, RAM, viewport performance, editing latency and visual consistency.

---

**My recommendation is to make Metropolaris a Houdini-native procedural toolkit powered by a Python planning engine.**

An ordinary artist should be able to generate a complete city without ever opening the HDA. An experienced Houdini artist should be able to dive inside, understand the network, insert their own nodes and customize the result without writing Python or breaking future updates.

That would substantially increase the professional value of Metropolaris.

I haven't changed any code. This is my proposed architectural direction for 1.59 onward.
