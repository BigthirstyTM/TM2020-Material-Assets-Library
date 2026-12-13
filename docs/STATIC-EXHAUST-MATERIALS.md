# Static exhaust materials

Materials Library 1.0.15 adapts ExhaustFlame2, ExhaustNitro and ExhaustBoost for ordinary static custom items. The current Blendermania custom-material exporter already supports the required TIAdd model, native game image references and flipbook animation; no converter patch or Openplanet runtime patch is required. Toolbox remains 0.4.31.

| Library asset suffix | Game image | SelfIllumScale | Animation |
| --- | --- | --- | --- |
| Experimental_Vehicles_ExhaustFlame2 | Vehicles/Media/Texture/Image/AnimFire_D.dds | 5 | 64 frames, 16 x 4, 0.5 seconds GameTime |
| Experimental_Vehicles_ExhaustNitro | Vehicles/Media/Texture/Image/AnimNitro_D.dds | 5 | Same native AnimFire2 function |
| Experimental_Vehicles_ExhaustBoost | Vehicles/Media/Texture/Image/AnimBoost_D.dds | 3 | Same native AnimFire2 function |

All three now export as Custom / TIAdd with an empty native material Link. An internal unlisted image-carrier material stores the original game-image path. Its image pointer and packed preview data travel with the asset when appended. Textures are referenced from built-in game data during export, so no custom DDS needs to be shipped. Material names, asset IDs, catalogs, icons and existing badges are retained. The Blender preview now uses an actual animated additive shader; use the installed Blendermania UV-animation clock/timeline controls. Self Illum Scale and the animation can be edited in the Toolbox material settings.

## Crash evidence

The user's December 11 crash dump reports a read access violation at address 0x1F0 in Trackmania.exe RVA 0xA9A245. The instruction reads `[r13 + 0x1F0]` while R13 is zero. Its dispatch selector is 0x129, identified as `MovingHueIntensGauge` from the executable's semantic-name pointer table. The ExhaustFlame2 native shader is Tech3_Dyna_TAdd; all four inspected Dyna_TAddModCV pixel permutations request `GbxMovingHueIntensGauge` and `GbxVehicleGhostAlpha`. The original item is a static common-item entity and contains the expected ExhaustFlame2 native link. This establishes the missing moving-context read at the reported crash, rather than a missing texture or UV layer.

The user confirmed that the separate TIAdd candidate works without this crash. Nitro and Boost share the same native Dyna shader and AnimFire2 function, so the same static adaptation removes that dependency; their individual in-game visuals still need confirmation. No claim is made that every vehicle or particle shader can be converted in this way.

The adaptation preserves the authored atlas, period and emission strength. Vehicle hue/intensity/ghost controls and randomized instance phase are intentionally absent in a static item. Exact SoftDepth and vehicle visual parity are not claimed. ParticleExhaustCenter uses SpriteAdd and remains unchanged. ItemTorchFlame already uses a Block TAdd shader and remains unchanged.

## Updating and verification

Update the remote library, refresh its listing, re-download these three assets and append fresh copies. Reassign the updated material on existing meshes and re-export existing Item.Gbx files. Re-exporting an old appended material alone still retains its old binding. Use a current Blendermania version with Custom / TIAdd and GameTexture support.

The source is saved/reopened and unrelated assets, shader groups, material IDs, catalogs, icons and MaterialLib are checked unchanged. Separate tests append the actual saved assets, generate configurations through Blendermania's material builder, convert all three items and read back their custom material/animation values. Public downloads receive the same export checks. These are export checks; only the earlier ExhaustFlame2 candidate has user-confirmed game runtime validation.

Only the remote library is republished. Offline editions, Toolbox and installed converter code remain unchanged.
