# Manhattan Live v008 · Midtown Aerial

Open [Manhattan Aerial v008](metropolaris_manhattan_live_v008.hip) in Houdini 22 with City 1.60.
Keep this folder inside the checkout for the relative HDA, [street plan](../../../fixtures/manhattan.geojson)
and texture paths. [v007](metropolaris_manhattan_live_v007.hip) retains the older daylight setup with its embedded 1.55 definition.

## Explore the layout

1. Display `/stage/Aerial_Layout` and choose `/World/Cameras/Midtown_Aerial`. Use **Default + Proxy**
   to see layout buildings. These are excluded from Render purpose. The first cook can take several minutes.
2. Select `/stage/Metropolaris` and press Enter in Solaris, then **F6 → L** for Lookdev. City Lighting
   controls sun, sky, signs and windows. Street Lamps and Traffic Signals have separate switches.
   The scene opens at dusk with the lamp schedule on Always. Try **Fast Preview** when editing.
3. For a close look use **Fifth_34th** or **Crosswalk** at frame 97. The timeline runs from 1 to 240 at 24 fps.
4. Under **Render & Sample**, change the shot or passes for `/Render/Metropolaris`. Use
   `/stage/Render_Aerial` for disk output after connecting your local kits. Turn off Fast Preview
   and Viewport Lights before final renders. The saved setup uses full lighting and 1920 × 1080.

The 1.60 validation cook produced 23,143 buildings, 718 drivers and 38,085 pedestrians
with Whole City population at 3.2 per 100 m. The inactive Population Target field does not limit this mode.
The scene keeps v007's assignments and zoning. It contains no private rigs,
production lighting, HDRIs, licensed models or simulation caches.

## Connect licensed models

On `/stage/Metropolaris`, set **KitBash Root** to the parent of these
USD folders on your machine. The scene expects the original USD filenames
and each kit's materials and textures.

| Folder under KitBash Root | Example filename |
| --- | --- |
| `Manhattan/Manhattan` | `KB3D_MIM_Skyscraper_C.usdc` |
| `Tokyo/Assets` | `KB3D_NTO_BldgLG_H.usdc` |
| `london kitbash/Assets` | `KB3D_LND_BldgLGSkyscraper_B.usdc` |

Switch to **Default + Render** to see the models. The saved Match selection
uses 46 library entries and seven landmark placements. The three London
towers retain full render geometry at every distance. Use proxy purpose
while editing to keep the viewport light.

Leave **Deploy** alone to retain this selection. Deploy replaces it with
your global library. Clear **KitBash Root** to return to the layout.
Save local edits outside this Public folder so machine paths stay private.

The underlying map is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
available under the Open Database License.
