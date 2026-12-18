# ShootMania shader review — 14 December 2026

This is a staged review of the five existing experimental ShootMania assets. All five have native export evidence and an earlier captured map load cycle. **None has a confirmed visible native surface in Trackmania.** They remain classified as “No surface observed”; loading a map successfully is not visual acceptance.

## Findings and preview changes

| Material | Shader evidence | Isolated Blender review | Remaining native limitation |
| --- | --- | --- | --- |
| Bonus | `Tech3 Block TAddModCV`: additive ONE/ONE, native SelfIllumScale 2, SoftDepth 0.2; reads COLOR0 | Original `Bonus_I.dds`, transparent plus emission at strength 2, replacing the opaque grey surface | Current MaterialLib omits DColor0. Native depth inputs and soft-particle fade are not reproduced |
| BulletRail1Small | `Tech3_Weapon_Laser`: EnergyOp **G and alpha**, hue/intensity lookup, ColorIntens 2, vertex R/alpha and gameplay light scale | Connects the native mask and lookup, vertex fade and additive opacity | Current MaterialLib omits DColor0. `GbxSmSelfIllumScaleGamePlay` is supplied by the game; its static-item value is unknown |
| Rope | `Tech3 BodyParticule PC3`: normal sampled as **A,G,B**; diffuse alpha weights specular rather than opacity | Correct packed-normal channels, opaque surface and diffuse-alpha specular weight | Native cloud/shadow/fog lighting differs; Blender specular is an approximation |
| AttractorBeam | `AttractorBeamPC3`: procedural geometry/orientation and runtime `GbxLightTrailScale` | Existing placeholder retained | No bitmap to substitute; requires game scene inputs |
| GoalDeathZone | `SmGoalOffZone_Perlin3d`: Perlin lookups and runtime `GbxSmOffZoneSurfaceRgbTime` | Existing placeholder retained | Scene colour/time and procedural effect require further reconstruction |

The findings come from the archived native material/shader chains and compiled GPU program assembly, not material-name guesses. Portable source identifiers, render states and assembly hashes are recorded in `data/shootmania-shader-review.json`.

BulletRail's lookup coordinates are `(vertexR + 1/3, EnergyOp.G * vertexAlpha)`. The review file exposes explicitly named **reference** inputs for R, alpha and gameplay light scale. Defaults R=0, alpha=1 and scale=1 are preview choices, not known Trackmania runtime values. Setting the scale to zero makes the beam disappear. These controls do not change native export data.

## Targeted native export test

Bonus and BulletRail read COLOR0, but their current MaterialLib definitions have no `DColor0()`. The test exporter creates a separate temporary MaterialLib with that declaration and writes white vertex colours. GBX readback confirms:

| Probe | Native link | Exported colour values | UV sets |
| --- | --- | ---: | ---: |
| Bonus-native | ShootMania/Media/Material/Bonus | 0 | 2 |
| Bonus-native-white-COLOR0 | Same | 4, all white | 2 |
| BulletRail1Small-native | ShootMania/Media/Material/BulletRail1Small | 0 | 2 |
| BulletRail1Small-native-white-COLOR0 | Same | 4, all white | 2 |
| Rope-native | ShootMania/Media/Material/Rope | 0 | 2 |
| Bonus-static-TIAdd | Custom TIAdd, no native material link | 4 | 1 |

Both native UV inputs, BaseMaterial and Lightmap, are present. The custom Bonus candidate uses the original native image and SelfIllumScale 2 with no animation. It tests a static additive adaptation; it does not fix or prove the native Bonus shader. Missing COLOR0 is a testable hypothesis, not yet a confirmed explanation of invisibility.

## Ingame comparison

1. Open a disposable map. Test the six items in `ShootMania_Shader_Review_20261214`.
2. Compare each native item with its white-COLOR0 variant at the same position, orientation and lighting. These are vertical four-metre planes, centred two metres above their origin.
3. Check front and back, then calculate fast shadows with F. Keep the view and exposure consistent. Record whether any surface is visible before and after calculation.
4. Compare Bonus-static-TIAdd separately. If it works while native Bonus remains invisible, that demonstrates the adaptation only.
5. Use Rope-native as the textured opaque comparison. Capture the item name and view for each result.

Do not interpret a successful import, map load or shadow calculation as a visible rendering result.

## Review artifacts and verification

`ShootMania_Shader_Review.blend` contains three updated preview materials and their `_baseline` originals. The native material identities and export bindings are preserved. Before/after renders and a saved-file reopen check cover all three; a zero-gameplay-scale render is compared with the background for BulletRail. These tests validate the constructed Blender graphs, not equivalence to game rendering.

`tools/build_shootmania_review.py` creates the preview file from an installation receipt. `tools/export_shootmania_review.py` creates the six probes using the installed Blendermania converter. `tools/verify_shootmania_probes.csx` reads their GBX data back to verify links, colour values, UV counts and the custom TIAdd configuration.

The installed master library and MaterialLib remain unchanged. No online or offline library release is included in this review.
