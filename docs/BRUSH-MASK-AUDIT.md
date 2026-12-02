# All 86 paintbrush material mask checks

Actual Blender 5.3 renders: UV plane and angled cube per material. Classic slots 2/3 and Stunt slot 2; opacity rendered separately for all three choices. Native asset/export properties and non-colour shader inputs preserved. All controls restore after save/reopen. No new game test.

![Selected actual Blender render comparisons](images/brush-mask-examples.png)

85 materials respond to the tested palettes. CanopyGlass has zero native mask alpha and is retained without inventing a full-surface tint. Equal table entries can give equal colours for different slots. Native table inheritance ambiguity for one Canopy Stunt slot remains explicitly rejected.

| Material | Classic 2/3 max difference | Classic/Stunt max difference | Opacity difference |
|---|---:|---:|---:|
| TM_Canopy_asset | 0.357670 | 0.539000 | 0.000000 |
| TM_CanopyGlass_asset | 0.000005 | 0.000005 | 0.000000 |
| TM_CanopyStructure_asset | 0.308740 | 0.465252 | 0.000000 |
| TM_CustomModColorize2_asset | 0.528716 | 0.582848 | 0.000000 |
| TM_CustomModColorize_asset | 0.528716 | 0.582848 | 0.000000 |
| TM_DecalCurbs_asset | 0.000041 | 0.947307 | 0.000000 |
| TM_DecalMarksItems_asset | 0.000242 | 0.947307 | 0.000000 |
| TM_DecalMarksStart_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_DecalPaint2Sponsor4x1A_asset | 0.316596 | 0.350788 | 0.000000 |
| TM_DecalPaint2Sponsor4x1B_asset | 0.316596 | 0.350788 | 0.000000 |
| TM_DecalPaint2Sponsor4x1C_asset | 0.316596 | 0.350788 | 0.000000 |
| TM_DecalPaint2Sponsor4x1D_asset | 0.316596 | 0.350788 | 0.000000 |
| TM_DecalPaintLogo8x1Colorize_asset | 0.000244 | 0.592114 | 0.000000 |
| TM_DecalPaintSponsor4x1A_asset | 0.000244 | 0.592115 | 0.000000 |
| TM_DecalPaintSponsor4x1B_asset | 0.000244 | 0.592115 | 0.000000 |
| TM_DecalPaintSponsor4x1C_asset | 0.000244 | 0.592114 | 0.000000 |
| TM_DecalPaintSponsor4x1D_asset | 0.000244 | 0.592116 | 0.000000 |
| TM_DecalPlatform_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_DecoCliffBase_asset | 0.225697 | 0.364876 | 0.000000 |
| TM_ItemFlagNoAnim_asset | 0.528736 | 0.582862 | 0.000000 |
| TM_ItemInflatableFloor_asset | 0.305236 | 0.548738 | 0.000000 |
| TM_ItemInflatableMat_asset | 0.305229 | 0.548709 | 0.000000 |
| TM_ItemInflatableTube_asset | 0.305226 | 0.548738 | 0.000000 |
| TM_ItemPillar2_asset | 0.528716 | 0.582848 | 0.000000 |
| TM_ItemPillar_asset | 0.528716 | 0.582848 | 0.000000 |
| TM_ItemRamp_asset | 0.403993 | 0.445208 | 0.000000 |
| TM_ItemSupportTube_asset | 0.528716 | 0.582848 | 0.000000 |
| TM_ItemTrackBarrier2_asset | 0.406639 | 0.448418 | 0.000000 |
| TM_ItemTrackBarrier_asset | 0.406640 | 0.448419 | 0.000000 |
| TM_ItemTrackBarrierB_asset | 0.406048 | 0.447743 | 0.000000 |
| TM_ItemTrackBarrierC_asset | 0.406037 | 0.447743 | 0.000000 |
| TM_OpenTechBorders_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformDirt_DecalPlatform_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformDirt_DecoCliffBase_asset | 0.225697 | 0.364876 | 0.000000 |
| TM_PlatformDirt_OpenTechBorders_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformGrass_DecalPlatform_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformGrass_OpenTechBorders_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformIce_DecalPlatform_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_PlatformIce_DecoCliffBase_asset | 0.225697 | 0.364876 | 0.000000 |
| TM_PlatformIce_OpenTechBorders_asset | 0.150892 | 0.700519 | 0.000000 |
| TM_PlatformPlastic_DecalPlatform_asset | 0.305136 | 0.548709 | 0.000000 |
| TM_PlatformPlastic_PlatformTech_asset | 0.305217 | 0.548735 | 0.000000 |
| TM_RoadBump_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_RoadDirt_asset | 0.153170 | 0.711149 | 0.000000 |
| TM_RoadDirtFullColorize_asset | 0.153165 | 0.711158 | 0.000000 |
| TM_RoadIce_asset | 0.148692 | 0.690174 | 0.000000 |
| TM_RoadTech_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_Stadium_StructureInWorld_asset | 0.000242 | 0.000242 | 0.000000 |
| TM_Stadium_StructureTruss_asset | 0.153169 | 0.711196 | 0.000000 |
| TM_Stadium_TechnicsStepLow_asset | 0.368106 | 0.405843 | 0.000000 |
| TM_Stadium_ThemeDesertBarrier_asset | 0.150354 | 0.705268 | 0.000000 |
| TM_Stadium_TrackBordersInWorld_asset | 0.262873 | 0.233449 | 0.000000 |
| TM_Stadium_TrackWallClipsInWorld_asset | 0.000196 | 0.000196 | 0.000000 |
| TM_Structure_asset | 0.153172 | 0.711215 | 0.000000 |
| TM_Technics_asset | 0.506041 | 0.557965 | 0.000000 |
| TM_TechnicsStep_asset | 0.368105 | 0.405842 | 0.000000 |
| TM_TechnicsTrimsColorize_asset | 0.341429 | 0.398702 | 0.000000 |
| TM_ThemeRallyCastleRoof_asset | 0.084255 | 0.393190 | 0.000000 |
| TM_ThemeSnowRoadBorder_asset | 0.150481 | 0.699041 | 0.000000 |
| TM_ThemeSnowTempleDetails_asset | 0.152472 | 0.710026 | 0.000000 |
| TM_ThemeSnowTempleFloor_asset | 0.163756 | 0.246860 | 0.000000 |
| TM_TrackBorders_asset | 0.536631 | 0.475924 | 0.000000 |
| TM_TrackBordersOff_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_TrackWall_asset | 0.357449 | 0.538248 | 0.000000 |
| TM_TrackWallClips_asset | 0.153157 | 0.711125 | 0.000000 |
| TM_BlueBay_DecalPaint2Sponsor4x1D_asset | 0.307498 | 0.340698 | 0.000000 |
| TM_BlueBay_DecalPaintSponsor4x1D_asset | 0.000244 | 0.575212 | 0.000000 |
| TM_BlueBay_TrackBordersOffInWorld_asset | 0.075049 | 0.348667 | 0.000000 |
| TM_GreenCoast_DecalPaint2Sponsor4x1D_asset | 0.307531 | 0.340697 | 0.000000 |
| TM_GreenCoast_DecalPaintSponsor4x1D_asset | 0.000244 | 0.575267 | 0.000000 |
| TM_GreenCoast_StructureInWorld_asset | 0.000240 | 0.000240 | 0.000000 |
| TM_GreenCoast_TrackBordersInWorld_asset | 0.262911 | 0.233244 | 0.000000 |
| TM_GreenCoast_TrackBordersOffInWorld_asset | 0.075049 | 0.348667 | 0.000000 |
| TM_GreenCoast_TrackWallClipsInWorld_asset | 0.000226 | 0.000226 | 0.000000 |
| TM_RedIsland_DecalPaint2Sponsor4x1D_asset | 0.307549 | 0.340689 | 0.000000 |
| TM_RedIsland_DecalPaintSponsor4x1D_asset | 0.000244 | 0.575215 | 0.000000 |
| TM_RedIsland_StructureInWorld_asset | 0.000242 | 0.000242 | 0.000000 |
| TM_RedIsland_TrackBordersInWorld_asset | 0.262911 | 0.233244 | 0.000000 |
| TM_RedIsland_TrackBordersOffInWorld_asset | 0.075049 | 0.348667 | 0.000000 |
| TM_RedIsland_TrackWallClipsInWorld_asset | 0.000176 | 0.000176 | 0.000000 |
| TM_WhiteShore_DecalPaint2Sponsor4x1D_asset | 0.304698 | 0.337501 | 0.000000 |
| TM_WhiteShore_DecalPaintSponsor4x1D_asset | 0.000244 | 0.569828 | 0.000000 |
| TM_WhiteShore_StructureInWorld_asset | 0.000235 | 0.000235 | 0.000000 |
| TM_WhiteShore_TrackBordersInWorld_asset | 0.262911 | 0.233244 | 0.000000 |
| TM_WhiteShore_TrackBordersOffInWorld_asset | 0.075049 | 0.348667 | 0.000000 |
| TM_WhiteShore_TrackWallClipsInWorld_asset | 0.000191 | 0.000191 | 0.000000 |
