# Asset Browser performance and flipbooks

Materials Library 1.0.16 and Materials Toolbox 0.4.32 address thumbnail loading, obsolete material branches and internal-clock setup. Offline library ZIPs remain unchanged.

## Thumbnail resolution

The previous Asset Browser thumbnails are 256 × 256 pixels. The remote listing now serves 128 × 128 WebP thumbnails at quality 90. The original 256-pixel artwork and embedded material previews remain available in the source/bundles; material textures and viewport detail are unchanged.

A trial on all 893 current listing entries (873 materials and 20 Worlds) reduced thumbnail payloads from 10,409,268 to 1,936,602 bytes, about 81%. The decoded pixel count falls by 75%. These are thumbnail measurements, not a claim that Blender startup or search becomes 81% faster. Blender's own listing, disk cache, network requests, asset count and UI work also contribute. Badge updates can slightly change the final payload total.

Refresh the remote listing to obtain the new thumbnail URLs. Previously appended scene materials are not automatically replaced.

## Material cleanup

The cleanup removes 11,547 disconnected top-level computation nodes from 484 source materials. Counting obsolete group dependencies per affected material, the dependency total falls from 74,578 to 55,083. Shared group definitions are not edited. Active shader paths, image controls, color controls, native export properties, material IDs and catalogs are preserved. The reduction concerns data loaded and copied when an asset is applied; already disconnected nodes did not contribute to the rendered shader.

Structural checks compare active graphs before/after. Twelve matched renders cover CustomBricks, vista DecoHill and Chrono with two painted RGB/alpha states. Separate regressions cover palette controls, RGB editing, shared clocks and the three custom TIAdd exhaust exports. A representative three-material append was measured separately; it is not a full Asset Browser latency benchmark.

Download fresh affected assets and replace older scene copies to obtain their cleaned graphs. Existing copies retain their original node trees.

## Pink filmstrip badge

![Pink filmstrip](images/badge-flipbook.png)

Search **Moving-group flipbook**. The badge identifies 96 source assets, including 88 remote entries; the others remain Preview only. Asset aliases are counted separately. This is a capability badge, separate from the existing amber animation badge.

Only `Tech3_Block_TDSN_CubeOut_DispIn` and `Tech3_Block_TDSN_CubeOut_DispIn_Parallax` qualify. The moving image is `MulInside`, shader texture register 3 (the fourth slot). Its UVs can change while diffuse, normal, roughness and the separate SI light mask remain fixed. The serialized material slot array can include additional entries, so the audit identifies the semantic binding rather than indexing that array blindly.

The audit resolves native image references, including image-array layers. A uniform-color moving image cannot show a flipbook change; a black SI mask hides it. That excludes TrackBorders, the inactive lamp/obstacle-light variants, LightShape/LightSpot, RaceArch, plain ScreenPusher and the other non-visible cases. Show4x1 is explicitly excluded following the tester's current ingame observation, despite variation in the archived image: static bitmap checks alone do not establish its runtime behavior.

The [complete audit](../data/flipbook-support.json) records shader, moving image, mask, measured variation and exclusions. The two unresolved engine-template entries receive no badge. Native shader bindings and images come from the previously extracted game-data snapshot; this update does not claim a fresh ingame test of each material.

**A badge does not make a material animate automatically.** Configure the moving group's texture animation in Blendermania. Pusher/start-light materials retain fixed gameplay-state previews by default. Chrono and TurboRoulette retain their separately reviewed automatic clocks. Projected, glass, water, decal, TAdd and other shader families do not inherit this moving-group capability.

The three adapted custom TIAdd exhaust materials have their own explicitly exported UV animations. Those are a separate mechanism and do not receive this native moving-group badge.

## Internal clock

In **N > TM Materials Toolbox > Animation Preview**, use **Play Internal Clock**. It connects recognized scene materials, enables material animation preview and starts Blendermania's shared clock with timeline sync disabled. The timeline remains stationary. Use the existing Play, Time and Speed controls to pause or adjust it; timeline sync remains available.

**Auto-connect Applied Materials** is enabled by default. While material animation preview is enabled, newly applied materials with reviewed automatic clocks are connected automatically. A lightweight discovery check runs once per second; playback uses Blendermania's existing timer. No second playback clock is introduced. Unsupported/native gameplay-state textures are not promoted to automatic animations.

The previous manual connection works in a stationary-timeline test, but newly applied materials required another Connect click. The new controls remove that setup gap. Tests exercise a real shared-clock tick without changing frames, subsequent material application, custom exhaust shader time, fixed gameplay states, timeline mode, the UV toggle, save/reopen and restoration. Interactive playback in the user's current session still needs tester confirmation.

**Restore Original Clocks** also disables automatic reconnection, so restored materials stay restored. Turn automatic connection back on or use Connect Materials when desired. Existing shader/export bindings are not changed by the clock bridge.
