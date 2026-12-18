# Manhattan Live v012 · Midtown Aerial

For viewport editing open [Manhattan Aerial v012](metropolaris_manhattan_live_v012.hip) in a fresh Houdini 22 session with City 1.60.
This study opens with **Fast Preview** on. It keeps emissive bulbs, active signal lenses and the full street layout.
Direct light is limited to eight street lamps and four signal spill lights. Crowds uses a 920-person target
and capsule guides. The 27 mm aerial camera frames Midtown in daylight. The public copy keeps
the 46 library assignments and leaves KitBash Root empty. The Lookdev and Render & Sample
sections now follow the 1.60 layout. [v009](metropolaris_manhattan_live_v009.hip) keeps dusk.

[Manhattan Aerial v008](metropolaris_manhattan_live_v008.hip) retains full direct lighting and the 38,085-person
Whole City crowd. One workstation reported a graphics timeout opening v008. Start with v012.
Keep this folder inside the checkout for the relative HDA, [street plan](../../../fixtures/manhattan.geojson)
and texture paths. [v007](metropolaris_manhattan_live_v007.hip) retains the older daylight setup with its embedded 1.55 definition.

## Explore the layout

1. Display `/stage/Aerial_Layout` and choose `/World/Cameras/Midtown_Aerial`. Use **Default + Proxy**
   to see layout buildings. These are excluded from Render purpose. The first cook can take several minutes.
2. Select `/stage/Metropolaris` and press Enter in Solaris, then **F6 → L** for Lookdev.
   Use **Sun / Dome** and **Street Lights & Signals** independently. The HUD shows both even
   if a saved KitBash Root layout puts new parameters at the bottom of the parameter pane.
   The scene opens in daylight with the lamp schedule on Always. Keep **Fast Preview** on when editing.
3. For a close look use **Fifth_34th** or **Crosswalk** at frame 97. The timeline runs from 1 to 240 at 24 fps.
4. Under **Render & Sample**, change the shot or passes for `/Render/Metropolaris`. Use
   `/stage/Render_Aerial` for disk output after connecting your local kits. Fast Preview also limits
   direct lighting in Karma. For full output use a separate render copy with **Fast Preview** and
   **Viewport Lights** off. Set **Crowds → Population → Whole City** only if the denser crowd is needed.
   Avoid displaying that full stage in the viewport if graphics errors recur.

The 1.60 layout has 23,143 buildings and 718 drivers. Render resolution is 1920 × 1080.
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
