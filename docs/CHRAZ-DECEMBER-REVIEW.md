# Native material review, 11 December 2026

The corrections distinguish native dependencies from Blender preview adapters.

| Material family | Native source and correction |
| --- | --- |
| BlueBay, GreenCoast, RedIsland, WhiteShore `Deco` | Fully projected. Remove only `DUvLayer(BaseMaterial, 0)` from the four MaterialLib entries; keep Lightmap as the sole UV at slot 0 and preserve collision/gameplay settings. Hill/Hill2 retain their UV decoration layer. |
| GreenCoast `Deco`, `DecoHill`, `DecoHill2` | Native `Grass_D/R/N/X2.Texture.gbx` select `BitmapArrayElemName: Grass`. The previous recipe incorrectly used the first array image, Lake. Select Grass for all channels. |
| RedIsland `Deco`, `DecoHill`, `DecoHill2` | Native Py textures select Dirt; Pxz textures select DirtHill. The previous recipe used the first array image, DirtSoft. Correct the named images, including the Dirt macro layers. |
| BlueBay, WhiteShore `DecoHill`/`DecoHill2` | Land base textures were already referenced. Keep native Stadium overlay images. A vista-local Texture.gbx can itself reference a Stadium DDS; its directory is not evidence that the DDS should be replaced. |
| Pusher and start screens (`ChallengeStartLight5`) | Eleven state-selection materials no longer advance automatically. The static example uses input zero; the native frame-selection graph and export bindings remain intact. |
| Chrono, TurboRoulette | Keep the authored automatic preview clocks and connect them to the shared clock. |

The named selector is read independently for D, R, N and macro descriptors. `native_bitmap_array.select_image` requires a single matching image in the referenced native array and rejects missing or ambiguous selectors. The repaired recipes retain their existing scale, rotation and translation values. This correction does not claim to reconstruct all native array transforms or game rendering.

The Blender staging check preserves asset IDs, catalog IDs, export properties, icons and unrelated node trees. Only the affected metadata loses misleading timeline/Animation guidance. Reopening checks the repaired images, static state values at two timeline frames, all external image paths and the four MaterialLib edits. Installation keeps a recoverable backup.

Toolbox 0.4.27 also migrates its recognized old state clocks and saved bridge connections. Disconnecting cannot restore the erroneous automatic state playback. Custom driver expressions remain untouched. Materials with empty native inputs are not newly connected until their automatic behavior is verified; their existing standalone preview graphs are retained. Water's explicit procedural preview remains supported.

Publication targets: Materials Library 1.0.10 and Toolbox 0.4.27, content revision `2026.12.11-native-material-review-1`. The [English tester review](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/tester-review/) shows actual before/after renders and the testing checklist. Refresh Remote Listing and download the changed assets; replace existing scene copies explicitly. Download the updated MaterialLib separately for Blendermania export. A visual match for the BlueBay screenshot has not been established; its native Stadium overlay references are valid. In-game comparison remains necessary before claiming complete shader parity. Publishing the Toolbox alone would not update the separately distributed material library.

Offline publication is deferred at the owner's request until the full library has been reviewed. Existing offline downloads are unchanged.

## UV destination slot audit

All 1,344 current MaterialLib definitions were checked. Only the four Deco definitions had an invalid nonzero sole UV slot; they now declare `DUvLayer(Lightmap, 0)`. Fifty-five existing Lightmap-only definitions already used slot zero. Every nonempty UV list now starts at zero and is contiguous; mixed BaseMaterial/Lightmap definitions retain slots 0 and 1. The shared packaging filter normalizes material-local destination indices and regression tests cover single-layer, mixed, noncontiguous and duplicate-semantic cases. This is not a reason to remove a UV input solely because a material name looks projected.

A V2 export/readback fixture confirms all four Deco items and a projected DecoCliff control have UV destination slot 0, while DecoHill2 retains 0/1. Distinct source UV values confirm the sole projected output contains the named LightMap source, even when the Blender mesh also has a BaseMaterial map first. The four Deco preview groups have no connected BaseMaterial UV input, so their existing world-projected previews require no shader change for this destination-slot correction. These checks are converter and preview-graph evidence; in-game lightmapping still requires tester confirmation.

## Subsequent DecoHill alpha repair

[Materials Library 1.0.11 and Toolbox 0.4.28](DECOHILL-ALPHA-REVIEW.md) restore three native Hill2 opacity masks and automatic Color-alpha routing across fourteen materials. This identifies the opaque-overlay cause of the reported vista grass mismatch. Native Stadium decoration references remain valid; projected terrain is vista-specific. Full in-game comparison still requires testers.
