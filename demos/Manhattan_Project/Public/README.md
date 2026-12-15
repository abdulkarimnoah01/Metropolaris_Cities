# Manhattan Live v007 · Midtown Aerial

Open [metropolaris_manhattan_live_v007.hip](metropolaris_manhattan_live_v007.hip)
in Houdini 22. Keep the folder inside the checkout so the scene can find
[the public street plan](../../../fixtures/manhattan.geojson) and the street
and grass textures. The HIP embeds its own City 1.55 development definition.
Houdini may flag a newer definition when loading the scene. You can use the
installed City 1.55 or keep the embedded definition. Save edits in a copy.

## Explore the layout

1. Display `/stage/karmarendersettings` and choose `/World/Cameras/Midtown_Aerial`.
2. Enable **Default + Proxy** in Solaris. Without the optional libraries the
   buildings are layout proxies. They are excluded from Render purpose.
3. Select `/stage/Metropolaris` and press Enter over the viewport. Use F6 to
   edit, then W for zoning. For a street view try **Fifth_34th** or
   **Crosswalk** at frame 97. The timeline runs from 1 to 240 at 24 fps.

The layout has 23,197 building sites, including 2,463 skyscrapers. The
saved assignments direct 121 sites around the Midtown shot. The public
scene uses daylight and the built-in Electra crowd option. Private character
rigs, production lighting, HDRIs, model files and caches are excluded.
The first cook and the first level-of-detail build can take several minutes.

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
