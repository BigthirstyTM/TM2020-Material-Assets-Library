# Texture Quality

Open **N > TM Materials Toolbox > Texture Quality**.

- **Low - 1K**: use existing DDS mip levels up to 1024 pixels.
- **512 px**: use the native 512-pixel mip level, or retain a smaller original.
- **256, 128, 64, 32, 16, 8, 4, 2 and 1 px**: expose the remaining native mip levels for extremely light previews and inspection. These deliberately lose substantial detail.
- **Medium - 2K**: use existing DDS mip levels up to 2048 pixels. This is the remote library's new baseline.
- **Original**: restore the original encoded texture bytes. Smaller images are never enlarged.

Every numbered level limits the longest image side, preserving aspect ratio. For example, a 4096 x 512 decal becomes 512 x 64 at the 512 level. The initial audit of 472 larger native DDS textures found complete 12- or 13-level mip chains ending at 1 x 1. Their originals have a longest side of 2048 or 4096 pixels. Original therefore covers the available 4K source tier without upscaling 2K originals. Smaller native DDS textures are also cataloged, so 512 and lower can apply to those previews too.

Choose **Apply to Selected Objects** or **Apply to Entire Project**. A material shared by multiple objects changes on all of its users. Library-linked materials are copied into editable object slots; the source library file is unchanged. Node groups used by other materials are isolated before replacing image references.

**Set as Default** saves the chosen quality in Blender preferences for newly added materials. It does not change materials already in an open or newly loaded project. A new remote drop initially contains 2K resources; choosing another default replaces those preview resources asynchronously after the drop.

Only known native Trackmania preview textures are managed. Custom-material export textures, modified/painted images, unrecognized image data, HDRI Worlds, and generated images are skipped. Shader links, physics, UVs, vertex colours, animation drivers, native material links and export metadata are retained. Lower mip levels naturally have less fine detail; choose Original when inspecting small masks or fine detail.

Each active material references one image tier. Unused replaced local image data is removed. Other materials may legitimately continue using a different tier; their images are retained. The original files are stored outside the project in Blender's user datafiles directory under `tm-materials-textures-v1`. A compatible resource already used elsewhere in the project is reused.

Missing resources download only with Blender Online Access, with byte-count and SHA-256 verification. File work runs in a background worker; Blender changes run on the main thread after every resource is ready. Cancellation, a file load, a cache miss while offline, or a failed checksum prevents the pending switch. Original packed images in existing projects can seed the cache, so their lower mip tiers can be prepared offline. Save the project after switching to retain its chosen quality.

**Clear Unused Texture Cache** removes only known hash-named texture cache files that are not currently used. It never purges project materials or images. Deleted optional resources can be downloaded again.

The remote library packs only the 2K tier. The 1K tier is derived from its existing mip levels locally, without a download. Switching first caches the current tier outside the project, so it can be restored offline. If a required larger tier is no longer cached, the original texture is downloaded as a verified, losslessly compressed resource; lower tiers can be derived from it. Original resources are shared across materials. Optional total online storage increases, while default library bundles and projects get smaller. Existing downloaded bundles require a fresh remote listing and updated downloads; existing scene materials can be switched through the Toolbox.

The setting controls Blender previews. Native game materials still use the game's original textures. Custom export quality controls are intentionally separate.
