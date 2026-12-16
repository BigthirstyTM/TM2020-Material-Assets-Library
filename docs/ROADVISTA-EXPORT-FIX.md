# RoadVista export fix — MaterialLib 1.0.23

The online asset library and Blendermania use separate files. An outdated local MaterialLib can omit all nine new aliases even while Blender correctly shows their previews. Select the current MaterialLib in Blendermania Settings and export affected items again. Existing exported items and map-embedded copies are not changed by downloading materials.

Blendermania 5.0.0-beta.1 uses the updated Tarmac enum name for native physics ID 79. MaterialLib 1.0.23 changes RoadVista from Free3 to Tarmac; the native material link is unchanged. The separate MaterialLib-legacy.txt retains version 1.0.22 for older converters that use Free3.

All nine assets from the published bundle were exported with Blendermania 5.0.0-beta.1. Full GBX.NET readback verifies the native game links, numeric physics, and expected UV/Color0 streams. This covers all six RoadVista variants, GreenCoast CliffEndsPxz, GreenCoast GrassHill and TrackWallNoSkin. This is export validation; the new outputs have not been visually checked in the game renderer.

Publication now reads the authoritative data/MaterialLib-online.txt, preventing an old build snapshot from reverting the downloadable matlib. The existing 1.0.25 asset bundles, Toolbox and offline distributions are unchanged.
