# Shared material registry and resource optimization

Toolbox 0.4.37 renames the optional setting to **Auto Backface Culling from
Shader Data**. It drives Blender's existing backface-culling flag; it is not
a separate renderer. Existing preferences retain their value. Material Preview
and Eevee support this flag; Solid and Cycles do not use it per material.

## One compiled registry

`materials_toolbox/data/material-registry.json` contains all 1,172 source
material records. It compiles the reviewed capability audits, effective export
bindings and resolved archived shader references. The runtime and asset build
tools now use this same record for:

- Vertex Alpha/RGB support and native alpha declarations.
- Reviewed automatic animation clocks, including the existing procedural Water
  preview clock. Gameplay-state inputs such as Pusher remain fixed by default.
- Foliage routes, flipbook panel routing and optional shader-derived culling.
- Asset feature descriptions, badge search tags and confirmed Two-sided tags.

Records include inherited texture-slot bindings, address/UV generators, decoded
constants and raster states, retaining native names and source paths. Unknown
fields remain unknown. Capability review, authored Blender preview and archived
shader evidence are identified separately; no new game-runtime confirmation
is inferred. Legacy audit JSON files remain compilation inputs and are checked
for freshness. Runtime feature decisions do not load independent paint/sides
tables. Public materials now receive the same confirmed sidedness information
as the Toolbox, including previously missed non-Techno3 shader namespaces.

Rebuild with `tools/build_material_registry.py` and validate with
`tools/verify_material_registry.py`. Build inputs include an extracted source
metadata snapshot and the archived native-resource manifests. Source hashes
identify the reviewed inputs; build-machine paths are not embedded.

## Additional render coverage

`tools/verify_shader_family_renders.py` exercises 24 representative materials in
14 matched before/after passes. Each material has an authored-UV plane, an
angled cube and an inclined plane. The test covers:

- Projected top/side transitions and vertex Alpha endpoints/gradients.
- RGB paint and layered/decal surfaces.
- TriggerFX and all four adapted exhaust/glow materials.
- GrassFence cutout, glass, Water, screens, Chrono and TurboRoulette.
- Separate Alpha, Normal, Roughness and Emission Color diagnostic outputs where
  a top-level Principled input is available. Other shaders still receive beauty
  coverage; their missing diagnostic inputs are recorded rather than invented.

All matched output differences were below 0.00001, with finite output values.
Paint endpoint renders visibly differ. These tests establish that optimization
retains the reviewed Blender adapters. They do not establish game parity or
recover unavailable runtime buffers. No speculative shader graph changes were
introduced merely to make a test image look plausible.

## Conservative resource transforms

Images merge only when encoded source bytes, colour space, alpha mode, view and
multiview settings, stereo settings and custom properties agree. Dirty, linked,
animated and non-FILE images are excluded. Image users are remapped without
changing sampling nodes, geometry, material links or export settings. DDS image
data is preserved exactly; native 3D DDS limitations remain documented.

Embedded previews are area-downsampled from 256 to 128 pixels using the same
premultiplied artwork. Lighting, composition and badge placement are retained.
The original source library remains available for regenerating larger artwork.
The remote listing already used 128-pixel WebP images; those are unchanged.

In the full staging copy, 557 image datablocks merge and 1,192 material/World
previews become 128 pixels. The source stays unchanged. The staged file decreases
from 531,683,180 to 475,700,440 bytes. Deduplication alone yields 530,740,731
bytes in this full-library save; embedded thumbnails account for most of its
file-size difference. All 1,172 material graph/export/metadata signatures match
after normalizing image identities by content. Material image bytes and colour
spaces match. The 14 shader-family renders also match.

The online build transforms the existing published bundles directly, keeping
their memberships. It does not accidentally publish unrelated local ShootMania
preview edits. Across 122 bundles, 393 image datablocks merge and all 893
material/World embedded previews become 128 pixels. Every material contract
must remain equivalent except image identity and regenerated presentation
metadata/preview pixels. Fresh-file contract tests follow saving; lossless
compression checks compare decoded Blender streams. The completed losslessly
compressed online build decreases from 4,230,958,756 to 3,448,703,314 bytes
(about 18.5%). Existing memberships, texture resolutions and texture bytes
are retained; this does not imply the same percentage improvement in UI speed.

## Measured scope

![Measured file sizes and warm-cache append time](images/material-optimization-summary.png)

A six-material, three-repeat alternating warm-cache append-and-assign test
measured median 1.491 seconds before and 0.908 seconds after staging. Loaded image
datablocks decreased from 35 to 26. This is a local headless append measurement;
it excludes network requests, asset-list search, cold startup and GPU shader
compilation. It must not be advertised as a universal Blender speedup.

The optimized master is a staging artifact. Offline editions and the user's
configured full-library file are unchanged. Online clients need the new listing
and fresh asset downloads; existing materials in working scenes are preserved.
