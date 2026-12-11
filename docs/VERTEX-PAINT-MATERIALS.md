# Vertex paint materials

The purple **palette badge** uses the same palette artwork as the Toolbox tab. Search the Asset Browser for **Vertex paint** to find tagged materials. This is separate from the red brush badge for the game item/block colorpicker.

All **1,172 material assets** were inspected. **146** receive a badge: **110 alpha**, **35 RGB** and **1 technical water-alpha** material. **141** are exportable entries in the remote library; the remaining five retain their existing Preview only classification. All 873 exportable materials have a resolved native material descriptor in this audit. The 277 unresolved native identities are confined to Preview only entries.

## What the badge means

| Channel | Use | Blender preview / controls |
| --- | --- | --- |
| Alpha | Terrain transitions, DecoHill layers, decal fading, WaterWall controls | 104 materials have a reachable `Color.Alpha` preview connection. Six other native materials explicitly enable VertexAlpha, but their current preview does not display it. |
| RGB | Custom hue-family surfaces and additive TriggerFX / CustomMod effects | The compiled shaders consume vertex RGB. The current alpha Toolbox deliberately preserves RGB; use Blender's ordinary RGB Vertex Paint tools. 20 effect previews have a reachable Color.RGB connection; 15 Custom surface previews do not yet reproduce the native RGB modulation. |
| Technical water alpha | Native Water / Sea shader input | The shader forwards mesh alpha as TEXCOORD3.w. Its specific water behaviour needs a separate native-formula review; this is not a general opacity slider. Current Blender preview does not consume this painted channel. |

The badge identifies an established editable channel. It does not promise matching native rendering for every material or mean every badged material works with the **alpha-only** Toolbox. No new in-game per-material test was performed. For decals whose exact native shader descriptor is unavailable, the evidence is the export Color0 declaration and connected Blender alpha preview; the exact native permutation remains unverified.

Use a mesh color attribute named **Color**. The Vertex Alpha tab prepares its export-compatible Corner / Float Color layer and edits only alpha. Paint is interpolated between vertices: subdivide coarse geometry if you need finer strokes. Use Material Preview or Rendered shading. Updating the remote library does not replace materials already appended into a scene.

## Evidence and classification

The audit joins current asset identities, native MaterialLib `DColor0`, decoded native material options, compiled shader **input** signatures and reachable Blender shader connections. A `COLOR` output signature, a colorpicker table or `DColor0` on its own is insufficient evidence.

[Compiler input records and disassembly hashes](../tools/data/vertex-paint-program-evidence.json) identify the exact inspected files.

RGB evidence: `Block_TAddModCV_v.hlsl` consumes COLOR0.xyz and squares it before forwarding it to the additive pixel shader. `Block_PyPxz_X2H2_Hue_v.hlsl` converts COLOR0.xyz with a 2.2 exponent and the corresponding pixel shader multiplies the surface colour by it. `Sea_v.hlsl` consumes COLOR0.w. Terrain materials require their own VertexAlpha option; indexed terrain RGB is not treated as unrestricted paint.

Download the [complete per-material CSV](../tools/data/vertex-paint-audit.csv) or [JSON with options and evidence](../tools/data/vertex-paint-audit.json). The list includes all unbadged materials and the reason each was withheld.

## Badged materials

| Asset | Channel | Painted channel preview connected | Edition |
| --- | --- | --- | --- |
| TM_BlueBay_CliffPxz_asset | Alpha | No | Remote |
| TM_BlueBay_DecoHill2_asset | Alpha | Yes | Remote |
| TM_BlueBay_DecoHill_asset | Alpha | Yes | Remote |
| TM_BlueBay_HillPxz_asset | Alpha | No | Remote |
| TM_BlueBay_RocksTop_asset | Alpha | No | Remote |
| TM_BlueBay_Sand_asset | Alpha | No | Remote |
| TM_BlueBay_SeaFloor_asset | Alpha | No | Remote |
| TM_BlueBay_TransitionRocksToCliffPxz_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionRocksToLand_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionRocksToRocksTop_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionRocksToSand_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionRocksToSeaFloor_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionToCliffPxz_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionToLand_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionToSand_asset | Alpha | Yes | Remote |
| TM_BlueBay_TransitionToSeaFloor_asset | Alpha | Yes | Remote |
| TM_Boost2_Decal_asset | Alpha | Yes | Remote |
| TM_Boost2_Decal_ColorBlindness_asset | Alpha | Yes | Preview only |
| TM_Boost2_TriggerFX_asset | RGB | Yes | Remote |
| TM_Boost2_TriggerFX_ColorBlindness_asset | RGB | Yes | Preview only |
| TM_Boost_Decal_asset | Alpha | Yes | Remote |
| TM_Boost_Decal_ColorBlindness_asset | Alpha | Yes | Preview only |
| TM_Boost_TriggerFX_asset | RGB | Yes | Remote |
| TM_Boost_TriggerFX_ColorBlindness_asset | RGB | Yes | Preview only |
| TM_Cruise_Decal_asset | Alpha | Yes | Remote |
| TM_Cruise_TriggerFX_asset | RGB | Yes | Remote |
| TM_CustomBricks_asset | RGB | No | Remote |
| TM_CustomConcrete_asset | RGB | No | Remote |
| TM_CustomDirt_asset | RGB | No | Remote |
| TM_CustomGrass_asset | RGB | No | Remote |
| TM_CustomIce_asset | RGB | No | Remote |
| TM_CustomMetal_asset | RGB | No | Remote |
| TM_CustomMetalPainted_asset | RGB | No | Remote |
| TM_CustomModAddSelfIllum2_asset | RGB | Yes | Remote |
| TM_CustomModAddSelfIllum_asset | RGB | Yes | Remote |
| TM_CustomModDecal2_asset | Alpha | Yes | Remote |
| TM_CustomModDecal_asset | Alpha | Yes | Remote |
| TM_CustomPlastic_asset | RGB | No | Remote |
| TM_CustomPlasticShiny_asset | RGB | No | Remote |
| TM_CustomRock_asset | RGB | No | Remote |
| TM_CustomRoughWood_asset | RGB | No | Remote |
| TM_CustomSand_asset | RGB | No | Remote |
| TM_CustomSnow_asset | RGB | No | Remote |
| TM_DecalCurbs_asset | Alpha | Yes | Remote |
| TM_DecalGateGameplay_asset | Alpha | Yes | Remote |
| TM_DecalMarks_asset | Alpha | Yes | Remote |
| TM_DecalMarksItems_asset | Alpha | Yes | Remote |
| TM_DecalMarksRamp_asset | Alpha | Yes | Remote |
| TM_DecalMarksStart_asset | Alpha | Yes | Remote |
| TM_DecalObstaclePusher_asset | Alpha | Yes | Remote |
| TM_DecalObstacleTube_asset | Alpha | Yes | Remote |
| TM_DecalObstacleTurnstileLeft_asset | Alpha | Yes | Remote |
| TM_DecalObstacleTurnstileRight_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Logo4x1_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Logo8x1_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1A_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1B_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1C_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1D_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1NoColorizeA_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1NoColorizeB_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1NoColorizeC_asset | Alpha | Yes | Remote |
| TM_DecalPaint2Sponsor4x1NoColorizeD_asset | Alpha | Yes | Remote |
| TM_DecalPaintLogo4x1_asset | Alpha | Yes | Remote |
| TM_DecalPaintLogo8x1_asset | Alpha | Yes | Remote |
| TM_DecalPaintLogo8x1Colorize_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1A_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1B_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1C_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1D_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1NoColorizeA_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1NoColorizeB_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1NoColorizeC_asset | Alpha | Yes | Remote |
| TM_DecalPaintSponsor4x1NoColorizeD_asset | Alpha | Yes | Remote |
| TM_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_DecalSpecialTurbo_asset | Alpha | Yes | Remote |
| TM_DecalSponsor1x1BigA_asset | Alpha | Yes | Remote |
| TM_DecoHill2_asset | Alpha | Yes | Remote |
| TM_DecoHill_asset | Alpha | Yes | Remote |
| TM_Fragile_Decal_asset | Alpha | Yes | Remote |
| TM_Fragile_TriggerFX_asset | RGB | Yes | Remote |
| TM_GateGameplayDesert_Decal_asset | Alpha | Yes | Remote |
| TM_GateGameplayRally_Decal_asset | Alpha | Yes | Remote |
| TM_GateGameplaySnow_Decal_asset | Alpha | Yes | Remote |
| TM_GlassWaterWall_asset | Alpha | Yes | Remote |
| TM_GreenCoast_CliffTransition2ToCliff3_asset | Alpha | Yes | Remote |
| TM_GreenCoast_CliffTransition2ToGrass_asset | Alpha | Yes | Remote |
| TM_GreenCoast_CliffTransitionToCliff2_asset | Alpha | Yes | Remote |
| TM_GreenCoast_CliffTransitionToGrass_asset | Alpha | Yes | Remote |
| TM_GreenCoast_DecoHill2_asset | Alpha | Yes | Remote |
| TM_GreenCoast_DecoHill_asset | Alpha | Yes | Remote |
| TM_GreenCoast_Lake_asset | Alpha | No | Remote |
| TM_GreenCoast_LakeShoreToGrass_asset | Alpha | Yes | Remote |
| TM_GreenCoast_LakeShoreToLake_asset | Alpha | Yes | Remote |
| TM_GreenCoast_TransitionForestToGrass_asset | Alpha | Yes | Remote |
| TM_GreenCoast_TrunkToGrass_asset | Alpha | Yes | Remote |
| TM_NoBrake_Decal_asset | Alpha | Yes | Remote |
| TM_NoBrake_TriggerFX_asset | RGB | Yes | Remote |
| TM_NoEngine_Decal_asset | Alpha | Yes | Remote |
| TM_NoEngine_Decal_ColorBlindness_asset | Alpha | Yes | Preview only |
| TM_NoEngine_TriggerFX_asset | RGB | Yes | Remote |
| TM_NoSteering_Decal_asset | Alpha | Yes | Remote |
| TM_NoSteering_TriggerFX_asset | RGB | Yes | Remote |
| TM_PlatformDirt_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_PlatformDirt_DecoGrass_asset | RGB | No | Remote |
| TM_PlatformDirt_DecoHill2_asset | Alpha | Yes | Remote |
| TM_PlatformDirt_DecoHill_asset | Alpha | Yes | Remote |
| TM_PlatformGrass_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_PlatformIce_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_PlatformIce_DecoGrass_asset | RGB | No | Remote |
| TM_PlatformIce_DecoHill2_asset | Alpha | Yes | Remote |
| TM_PlatformIce_DecoHill_asset | Alpha | Yes | Remote |
| TM_PlatformPlastic_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_RaceTriggerFXCheckpoint_asset | RGB | Yes | Remote |
| TM_RaceTriggerFXFinish_asset | RGB | Yes | Remote |
| TM_RaceTriggerFXMultilap_asset | RGB | Yes | Remote |
| TM_RedIsland_DecoHill2_asset | Alpha | Yes | Remote |
| TM_RedIsland_DecoHill_asset | Alpha | Yes | Remote |
| TM_RedIsland_DetailsCliffToDirt_asset | Alpha | Yes | Remote |
| TM_RedIsland_DetailsRocksToCliff2_asset | Alpha | Yes | Remote |
| TM_RedIsland_DetailsRocksToDirt_asset | Alpha | Yes | Remote |
| TM_RedIsland_DetailsVegetationToDirt_asset | Alpha | Yes | Remote |
| TM_RedIsland_RiverShoreToRiverSide_asset | Alpha | Yes | Remote |
| TM_RedIsland_RiverSideToLakeBottom_asset | Alpha | Yes | Remote |
| TM_RedIsland_RockToDirt_asset | Alpha | Yes | Remote |
| TM_Reset_Decal_asset | Alpha | Yes | Remote |
| TM_Reset_TriggerFX_asset | RGB | Yes | Remote |
| TM_RoadDirt_asset | Alpha | Yes | Remote |
| TM_RoadDirtFullColorize_asset | Alpha | Yes | Remote |
| TM_SlowMotion_Decal_asset | Alpha | Yes | Remote |
| TM_SlowMotion_TriggerFX_asset | RGB | Yes | Remote |
| TM_TrackWall_asset | Alpha | Yes | Remote |
| TM_TriggerFXGateGameplay_asset | RGB | Yes | Remote |
| TM_TriggerFXTurbo_asset | RGB | Yes | Remote |
| TM_Turbo2_Decal_asset | Alpha | Yes | Remote |
| TM_Turbo2_TriggerFX_asset | RGB | Yes | Remote |
| TM_TurboRoulette_Decal_asset | Alpha | Yes | Remote |
| TM_TurboRoulette_TriggerFX_asset | RGB | Yes | Remote |
| TM_Water_asset | Technical alpha | No | Remote |
| TM_WhiteShore_DecoHill2_asset | Alpha | Yes | Remote |
| TM_WhiteShore_DecoHill_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShore_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreRocky_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreRockyToWaterBottom_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreToBeach_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreToWaterBottom_asset | Alpha | Yes | Remote |

## Preview connections that are not currently export-supported

These **18** materials have a Blender alpha connection but no Color0 export declaration. They receive no badge. This discrepancy is recorded for a separate shader/export correction; no native link, shader or MaterialLib declaration was changed in this badge update. RedIsland DetailsToDirt additionally has an explicit native `VertexAlpha=0` override, so adding Color0 alone would not fix it.

- TM_BlueBay_DecalPaint2Sponsor4x1D_asset
- TM_BlueBay_DecalPaint2Sponsor4x1NoColorizeD_asset
- TM_BlueBay_DecalPaintSponsor4x1D_asset
- TM_BlueBay_DecalPaintSponsor4x1NoColorizeD_asset
- TM_GreenCoast_DecalPaint2Sponsor4x1D_asset
- TM_GreenCoast_DecalPaint2Sponsor4x1NoColorizeD_asset
- TM_GreenCoast_DecalPaintSponsor4x1D_asset
- TM_GreenCoast_DecalPaintSponsor4x1NoColorizeD_asset
- TM_GreenCoast_TransitionForestToTrunkA_asset
- TM_RedIsland_DecalPaint2Sponsor4x1D_asset
- TM_RedIsland_DecalPaint2Sponsor4x1NoColorizeD_asset
- TM_RedIsland_DecalPaintSponsor4x1D_asset
- TM_RedIsland_DecalPaintSponsor4x1NoColorizeD_asset
- TM_RedIsland_DetailsToDirt_asset
- TM_WhiteShore_DecalPaint2Sponsor4x1D_asset
- TM_WhiteShore_DecalPaint2Sponsor4x1NoColorizeD_asset
- TM_WhiteShore_DecalPaintSponsor4x1D_asset
- TM_WhiteShore_DecalPaintSponsor4x1NoColorizeD_asset

## Declaration alone is insufficient

These **32** materials declare Color0, but their current native configuration does not establish ordinary editable RGB/alpha paint. In particular, the inspected TAdd, CubeOut, LM1 and Layered vertex programs do not consume a COLOR0 paint input. Their declarations do not justify a palette badge. These entries remain unchanged.

- TM_Boost2_SpecialFX_asset
- TM_Boost2_SpecialFX_ColorBlindness_asset
- TM_Boost_SpecialFX_asset
- TM_Boost_SpecialFX_ColorBlindness_asset
- TM_Canopy_asset
- TM_Cruise_SpecialFX_asset
- TM_DecoCliff_asset
- TM_Fragile_SpecialFX_asset
- TM_ItemFlagNoAnim_asset
- TM_ItemTorchFlame_asset
- TM_NoBrake_SpecialFX_asset
- TM_NoEngine_SpecialFX_asset
- TM_NoSteering_SpecialFX_asset
- TM_PlatformDirt_DecoCliff_asset
- TM_PlatformDirt_PlatformTech_asset
- TM_PlatformDirt_TrackWall_asset
- TM_PlatformGrass_DecoCliff_asset
- TM_PlatformGrass_TrackWall_asset
- TM_PlatformIce_DecoCliff_asset
- TM_PlatformIce_OpenTechBorders_asset
- TM_PlatformIce_PlatformTech_asset
- TM_PlatformIce_TrackWall_asset
- TM_PlatformPlastic_PlatformTech_asset
- TM_Reset_SpecialFX_asset
- TM_RoadIce_asset
- TM_SlowMotion_SpecialFX_asset
- TM_SpecialFXGateGameplay_asset
- TM_SpecialFXTurbo_asset
- TM_ThemeRallyCastleWall_asset
- TM_Turbo2_SpecialFX_asset
- TM_TurboRoulette_SpecialFX_asset
- TM_Waterground_asset

## Release scope

Remote Materials Library **1.0.13** adds the palette to embedded asset previews and remote-listing thumbnails and adds the searchable tag. Existing thumbnail artwork, badges, graphs, export bindings, IDs and catalogs are preserved. Offline edition ZIPs are unchanged. Toolbox remains **0.4.30**.

## Reproduction

`tools/inspect_vertex_paint_materials.py` runs read-only in background Blender. Supply the source blend, `data/source-materials.json`, and each decoded `resources.json` as a separate `--resources` argument. It writes native material options plus reachable alpha/RGB connections without saving the blend. `tools/build_vertex_paint_audit.py` joins that inspection with `materials_toolbox/data/vertex-alpha-materials.json` and the current inventory to reproduce the JSON/CSV. `tools/verify_vertex_paint_audit.py` guards against marking declaration-only, disabled-alpha or preview-only connections as supported export paint.

`tools/apply_vertex_paint_badges.py` accepts the audit and a hash-verified installation receipt. It verifies every saved asset, shader group and unchanged preview pixel before optional source installation. Remote exports rebuild only affected bundles and verify every member, including bundled neighbours. Offline release archives are outside this process.

## Verification

The saved source was reopened and all **1,234 asset blocks** were checked. Existing graphs, all shader groups, native IDs, export bindings, catalog assignments, existing badge pixels and every thumbnail pixel outside the new palette were preserved. No unpacked image references were missing. A second read-only inspection reproduced all **1,172 audit records** exactly, including RGB reachability.
