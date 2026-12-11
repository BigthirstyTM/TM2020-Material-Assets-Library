# Vertex paint materials

The purple palette badge identifies supported mesh-paint channels. Search **Vertex paint** in the Asset Browser. The Toolbox **Vertex Paint** tab automatically selects the verified channel for the active material, with manual Alpha / RGB selection available.

All **1,172 material assets** were inspected. **140** qualify: **104 alpha**, **35 RGB** and **one technical water alpha**. **135** are remote-library entries; five retain their existing Preview only classification. Every supported channel now has a reachable Blender preview connection.

| Channel | Behaviour | Toolbox controls |
| --- | --- | --- |
| Alpha | Material-specific blending, decal fading and transitions | 0% / 100%, slider, invert, paint and Reset to original; preserves RGB |
| RGB | 15 Custom/Hue-family surfaces multiply base colour; 20 TriggerFX/CustomMod effects multiply emission | Colour picker, scoped fill, white/neutral, black, live fill, native RGB brush and Reset RGB to original; preserves alpha |
| Water alpha | Scales horizontal normal perturbation: 0 gives a flat normal, 1 restores authored ripples | Alpha controls; does not change surface opacity |

Use Material Preview or Rendered shading. The Toolbox creates the exportable **Color**, Corner / Float Color attribute. Paint is interpolated between vertices: increase brush radius or subdivide before editing for finer strokes. Face scope can target the object, active material or selected faces. Separate persistent RGB/alpha snapshots support reset after save/reopen; reset rejects changed topology. A tool-created layer is removed only when both channels can safely return to their original missing-layer state.

**Requires Toolbox 0.4.31 and fresh material copies from Materials Library 1.0.14.** Update both, refresh the remote listing and re-download the affected materials. Updating does not replace existing scene materials. The Toolbox supplies exact Color-attribute presence, so a missing layer uses native white RGB / alpha 1 while deliberately painted zero remains effective.

## Native shader evidence

The audit joins MaterialLib Color0 declarations, decoded material options, actual compiled shader inputs and reachable Blender graph connections. COLOR output or Color0 declaration alone is insufficient.

* Custom/PyPxz_Hue: native base colour multiplied by exported RGB to power 2.2.
* TriggerFX/CustomModAddSelfIllum: emission multiplied by exported RGB squared. Previously optional preview tint controls no longer suppress this paint input.
* Blender Float Color is scene-linear. Preview adapters reproduce exporter sRGB byte encoding/truncation before the native exponent. White is neutral; painting cannot brighten a source beyond white modulation.
* Sea_v forwards COLOR0.w to TEXCOORD3.w. Sea_p multiplies BumpScalePC3 by this alpha before horizontal normal scaling and normalization. Existing Blender water refraction/depth approximations remain.

[Compiler records and hashes](../tools/data/vertex-paint-program-evidence.json). [Complete audit CSV](../tools/data/vertex-paint-audit.csv) / [JSON](../tools/data/vertex-paint-audit.json).

## Six inactive native options corrected

BlueBay CliffPxz, HillPxz, RocksTop, Sand, SeaFloor and GreenCoast Lake store VertexAlpha=1, but their inspected PyPxz_Ids configurations have no UV T-layer samplers. In the Tex permutation, vertex alpha multiplies TBaseColorOp alpha; that does not establish a blend layer in these no-T-layer configurations. Their previous palette badges were false positives and are removed. Their shader graphs remain unchanged.

## Supported materials

| Asset | Channel | Preview connected | Edition |
| --- | --- | --- | --- |
| TM_BlueBay_DecoHill2_asset | Alpha | Yes | Remote |
| TM_BlueBay_DecoHill_asset | Alpha | Yes | Remote |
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
| TM_CustomBricks_asset | RGB | Yes | Remote |
| TM_CustomConcrete_asset | RGB | Yes | Remote |
| TM_CustomDirt_asset | RGB | Yes | Remote |
| TM_CustomGrass_asset | RGB | Yes | Remote |
| TM_CustomIce_asset | RGB | Yes | Remote |
| TM_CustomMetal_asset | RGB | Yes | Remote |
| TM_CustomMetalPainted_asset | RGB | Yes | Remote |
| TM_CustomModAddSelfIllum2_asset | RGB | Yes | Remote |
| TM_CustomModAddSelfIllum_asset | RGB | Yes | Remote |
| TM_CustomModDecal2_asset | Alpha | Yes | Remote |
| TM_CustomModDecal_asset | Alpha | Yes | Remote |
| TM_CustomPlastic_asset | RGB | Yes | Remote |
| TM_CustomPlasticShiny_asset | RGB | Yes | Remote |
| TM_CustomRock_asset | RGB | Yes | Remote |
| TM_CustomRoughWood_asset | RGB | Yes | Remote |
| TM_CustomSand_asset | RGB | Yes | Remote |
| TM_CustomSnow_asset | RGB | Yes | Remote |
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
| TM_PlatformDirt_DecoGrass_asset | RGB | Yes | Remote |
| TM_PlatformDirt_DecoHill2_asset | Alpha | Yes | Remote |
| TM_PlatformDirt_DecoHill_asset | Alpha | Yes | Remote |
| TM_PlatformGrass_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_PlatformIce_DecalPlatform_asset | Alpha | Yes | Remote |
| TM_PlatformIce_DecoGrass_asset | RGB | Yes | Remote |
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
| TM_Water_asset | Technical alpha | Yes | Remote |
| TM_WhiteShore_DecoHill2_asset | Alpha | Yes | Remote |
| TM_WhiteShore_DecoHill_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShore_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreRocky_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreRockyToWaterBottom_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreToBeach_asset | Alpha | Yes | Remote |
| TM_WhiteShore_WaterShoreToWaterBottom_asset | Alpha | Yes | Remote |

## Other discrepancies

18 Blender alpha previews have no Color0 export declaration; 32 declarations alone do not establish an editable channel. They remain unbadged and unchanged. Exact native decal permutations remain unverified where decoded descriptors are unavailable. No new per-material game runtime test was performed.

## Verification and release scope

Toolbox 0.4.31 tests cover face scopes, shared meshes, independent RGB/alpha reset, live fill, native brush channel preservation and save/reopen. A real native RGB stroke on CustomGrass visibly updates the preview while staying in Vertex Paint and preserves alpha. Representative CustomGrass and TriggerFX renders confirm base/emission modulation. Fourteen numerical renders verify native RGB transfer and water-normal alpha, including missing-layer defaults. The source was saved and reopened: all 1,234 asset blocks, native export bindings, IDs and catalogs checked. All existing shader groups and unrelated assets remain unchanged. All 140 supported channels have reachable preview connections.

Materials Library 1.0.14 updates 35 RGB previews, Water and six inactive badges. Offline edition ZIPs remain unchanged. Full in-game visual parity still requires tester confirmation.

## Reproduction

Run tools/inspect_vertex_paint_materials.py read-only in background Blender with the source, inventory and decoded resources. Join with tools/build_vertex_paint_audit.py, then tools/verify_vertex_paint_audit.py. tools/apply_vertex_paint_previews.py applies only audited adapters and removes inactive badges, with saved-source contract verification. tools/verify_vertex_rgb_tools.py and tools/verify_vertex_paint_preview_formulas.py reproduce the editing and numeric render checks.
