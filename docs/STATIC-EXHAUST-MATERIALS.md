# Static flame and sparkle materials

Materials Library **1.0.17** adds static-item TIAdd adaptations for four more vehicle-flame colors, ItemTorchFlame and ParticleExhaustCenter. The three previously adapted exhaust materials remain included. Current Blendermania already supports Custom / TIAdd, built-in game-image references and these UV animations; no converter or Openplanet patch is needed. Toolbox remains 0.4.32. Offline editions are unchanged.

| Material suffix | Original game image | Emission scale | Animation |
| --- | --- | --- | --- |
| ExhaustFlame2 | Vehicles/Media/Texture/Image/AnimFire_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| ExhaustNitro | Vehicles/Media/Texture/Image/AnimNitro_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| ExhaustBoost | Vehicles/Media/Texture/Image/AnimBoost_D.dds | 3 | 64 frames, 16 x 4, 0.5 s |
| Boost_Turbo | Vehicles/Media/Texture/Image/AnimBoost_Turbo_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| Boost_Turbo2 | Vehicles/Media/Texture/Image/AnimBoost_Turbo2_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| Boost_TurboRoulette2 | Vehicles/Media/Texture/Image/AnimBoost_TurboRoulette2_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| Boost_TurboRoulette3 | Vehicles/Media/Texture/Image/AnimBoost_TurboRoulette3_D.dds | 5 | 64 frames, 16 x 4, 0.5 s |
| ItemTorchFlame | Stadium/Media/Texture/Image/ItemTorchFlame_I.dds | 1.2 | 64 frames, 16 x 4, **3 s** |
| ParticleExhaustCenter | Vehicles/Media/Texture/Image/Sparkle.dds | 1 (static fixture setting) | Static image; no UV animation |

## What changed and why

The four additional Boost materials bind AnimFire2.FuncShader and Tech3_Dyna_TAdd_AfterDecals. Their own colored images, 0.5-second cycle and emission scale 5 are retained in an explicit static TIAdd custom material. The existing three Exhaust materials use the related Dyna_TAdd shader. The earlier ExhaustFlame2 crash dump identified a missing vehicle shader context when used on a static item: MovingHueIntensGauge read through a null pointer. TIAdd removes this vehicle-context dependency. It does not reproduce vehicle hue/intensity/ghost inputs, randomized instance phase, SoftDepth or the original AfterDecals render ordering.

ItemTorchFlame already used a Block TAdd shader; it is not implicated by that vehicle-context crash. Its native TorchFlame.FuncShader uses a distinct 3-second cycle and SelfIllumScale 1.2. The adaptation makes its texture animation explicit in the static-item export without changing that period to the exhaust period. Exact native depth fading is not reproduced.

ParticleExhaustCenter binds the SpriteAdd shader and Sparkle texture, with no FuncShader UV animation. Its replacement displays the original Sparkle image additively on the authored mesh. **It is a static mesh-material adaptation, not a particle system:** no emitter, lifetime, per-particle colors or automatic camera-facing billboards are created. Orient and size the mesh yourself. Unit emission is an explicit editable fixture choice, not a measured reproduction of runtime particle brightness. This limitation is also recorded on the asset.

Generic Dyna and Sprite shader templates have no reviewed standalone visual definition and are not converted by this update.

## Updating

Update the online library extension, Refresh Remote Listing, download the affected assets again and append fresh material copies. Reassign them on existing meshes and re-export the items. Old scene materials retain their old native links. Use BaseMaterial UVs and current Blendermania custom-material export support. Built-in game-image paths are exported, so custom DDS files do not need to be distributed. Names, asset IDs, catalogs, icons, existing badges and MaterialLib are preserved.

## Evidence and validation

The extracted native material, bitmap and FuncShader data determine the images, emission scales and animation periods. The reviewed adaptation specification is in data/static-effect-adaptations.json. Source save/reopen and bundled-neighbour checks preserve unrelated materials and shared shader groups. Real exporter configurations, converted Item.Gbx files and readback verify TIAdd, an empty native Link, each image reference, emission scale and animation (including the unanimated sparkle). Blender renders verify that the five animated additions change over time and the sparkle remains static.

The user confirmed that the earlier TIAdd flame candidate survived editor use and that blue/yellow flames now display correctly. **No new per-variant game runtime test has been performed for these six additions.** Export/readback and Blender preview checks are not a claim of exact ingame visual parity or a guarantee against every runtime failure.
