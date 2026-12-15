# Toolbox and Materials Library audit — 15 December 2026

Scope: Toolbox 0.4.36 candidate, the installed full source library (1,172 material
assets and 20 Worlds), and the current remote listing (873 materials and 20
Worlds). Blender 5.3 was used. The master library was opened read-only for this
audit and its SHA-256 remained unchanged. No game runtime test was performed.
Offline packages and the saved library defaults are unchanged.

## Fixed issues

- **Material consolidation could discard edits.** Native IDs and canonical names
  previously took precedence over differing node/material settings. Cleanup now
  requires the full material signature too. Different preview colours and authored
  material settings remain separate. Scope boundaries and shared meshes remain
  protected. Equivalent copies can still reuse the original canonical material.
- **Foliage surface inspection could raise IndexError** when asked to inspect
  material index zero on a mesh without material slots. Slot access is now bounded.
- **New sidedness lookup:** six preview-only materials contain legacy generic
  custom-model defaults. These are insufficient evidence of a custom export
  binding and now remain unknown. Clearing a native link also invalidates its
  previous sidedness rule.
- **UI clutter:** repeated static help around controls was moved to tooltips.
  Errors, current values and dependency status remain visible. The original
  native panel layout remains the default.

Two verification assumptions also required updates: palette previews now store
their selected slot/variant, and consolidation can choose an earlier equivalent
canonical material instead of retaining the particular copy created by a test.
Neither assumption is an error in material rendering.

## Structural results

| Check | Result |
| --- | --- |
| Material inventory, unique IDs and names | 1,172 checked; no discrepancies |
| Material/World catalogs and embedded thumbnails | Valid for all checked assets |
| Required Physics / HasBasematerial / HasLightMap fields | Present |
| Search tags for declared feature badges | Present |
| Active material surface outputs | Connected |
| Missing node groups / unresolved driver property paths | None found |
| Supported vertex-paint previews | 105 Alpha and 35 RGB channels connected |
| Referenced unpacked images missing from disk | None found |
| Used image datablocks | 2,101 |
| Packed used images | 126; embedded data retained |
| Confirmed source shader sidedness | 769 front-only, 60 both-sided, 343 unknown |
| Confirmed online shader sidedness | 769 front-only, 60 both-sided, 44 unknown |

These are structural checks, not proof that every material matches the game.
The local master also contains three previously staged ShootMania preview
revisions. Their presence does not establish game compatibility or a new online
library release.

## Functional checks

The following completed successfully in isolated Blender processes:

- Persistent Alpha reset and RGB painting/fill, including alpha preservation.
- Live UV scaling, restoration, shared-mesh isolation and a real FBX roundtrip
  retaining Lightmap UVs.
- Bounded material cleanup and canonical reuse, differing material preservation,
  scene/collection/selection palette scopes, and immutable linked sources.
- Internal animation clock with a stationary timeline and newly applied materials.
- Foliage density and projected/UV mask handling, including material-less geometry.
- All 86 colour-picker materials: six actual render passes with UV planes and
  angled cubes, three palettes, opacity invariance and save/reopen restoration.
  CanopyGlass remains the documented zero-alpha native-mask exception; the test
  does not force a tint onto it.
- Panel registration/unregistration, manual focus, grouped automatic material
  focus, material drops and slot changes.
- Optional native-sidedness preview: known/unknown and linked materials,
  changed/cleared links, legacy preview-only metadata, restoration, unregister,
  save/reopen, and actual Eevee backface renders.

The new **Settings > Match Native Material Sides** control defaults to off.
It uses archived shader raster states and only changes Blender's material
backface-culling flag. Use Material Preview or Eevee; Cycles and Solid do not
follow that per-material flag. See [material sides](MATERIAL-SIDES.md) and the
[complete per-material table](../data/material-sides.csv).

## Performance and resource findings

All **893 remote-listing thumbnails are 128 × 128 WebP**, with their listed
hashes verified. The full master embeds 256 × 256 previews; the sampled remote
bundle also embeds 256 × 256 previews. These serve different loading paths.
Reducing embedded previews could help local-library browsing, but will not
reduce the already smaller remote-listing images. Benchmark cold/warm startup,
search, vista switching and material application separately before attributing
lag to thumbnail size.

The master contains **296 duplicate image-datablock groups** sharing an exact
resolved path, colour space and alpha mode. This is a deduplication candidate,
not 296 redundant texture files. Other image settings, animation users, packing
and graph/render equivalence must be checked before merging anything.

All 2,101 used file-image paths are absolute in the local master. No unpacked
file is missing, but a future portable build should normalize paths in a staging
copy and test relocation. 121 packed images point to unavailable external paths;
their embedded data is present. Do not report these as missing textures.

There are **424 connected image nodes without an assigned image**: 215
`tex_D_HueMask`, 122 `tex_L_HueMask`, 85 `tex_I`, and two `tex_L` occurrences.
This is a semantic-review queue, not a count of broken materials. Optional hue
branches can be disabled; an Ad screen example connects the empty mask to its
enable/mix branch. A link alone does not establish contribution to the active
surface. The colour-picker render tests pass. Review the remaining families
against their native defaults before deleting nodes or inventing replacement
textures.

## Recommended next improvements

1. **A single evidence-backed material contract.** Generate badge, tooltip,
   Toolbox routing and preview inputs from the same resolved shader/material
   record. Include channel, sampler/texture role, UV source, default constants,
   blend/cull state and evidence status. The older positive feature-tag audit
   misses some non-Techno3 sidedness states; absence of a badge is not proof of
   front-only rendering. Keep runtime-confirmed, shader-derived and approximate
   behavior distinguishable in hover details.
2. **Resolve the 44 online unknown-sidedness entries first.** Follow missing
   parent/shader references and actual exported custom-model bindings. Leave
   unresolved entries unchanged. An effect visible from behind can also use
   reverse mesh faces or runtime passes; shader state alone cannot prove that.
3. **A non-destructive “Validate Active Material” action.** Check required UV
   maps/order, export link/model, Color attribute name/domain, preview channel,
   missing images and supported animation setup. Offer explicit repairs with
   undo, especially for shared meshes. This makes common setup failures visible
   before export without introducing more permanent explanatory text.
4. **Render tests for the remaining shader families.** Extend the current atlas
   approach to projected top/side transitions, vertex-alpha endpoints and
   gradients, additive effects, cutouts, illumination and normal/roughness roles.
   Recovered constants, channel swizzles, vertex inputs and blend equations should
   drive changes. Screen-space/gameplay/object inputs need documented preview
   substitutes; a plausible Blender image does not establish game compatibility.
5. **Stage and measure image deduplication / embedded thumbnail reduction.**
   Require before/after renders and export metadata equivalence. Keep original
   artwork for regeneration. Measure material application separately from asset
   search; large texture dependencies can dominate even after node cleanup.
6. **Cache feature discovery for large scenes.** The Toolbox's current timers
   poll scene materials. Profile large scenes before replacing polling with
   change invalidation and a slower fallback. Preserve file-load, undo, library
   append and unregister behavior when optimizing.

Foliage remains a preview of recovered placement records and masks. Fixed
random flags do not guarantee full-mask coverage or remove all object/position
dependence. A shader audit cannot promise that every preview candidate appears
in the game. Likewise, an accepted export is not a full visual/runtime test.

Raw local test receipts are stored under the audit working directory; portable
reproduction scripts are in `tools/audit_library_health.py`,
`tools/audit_material_sides.py` and the referenced `tools/verify_*.py` files.
