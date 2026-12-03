# Shared material animation preview

This integration targets Blendermania 4.4.12 and Blender 5.3. Materials Toolbox 0.2.1 introduced this optional integration; it remains included in version 0.3.5. See the [installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/) for the animated comparison and installation button.

In **N > Materials Toolbox > Material Animation Preview**, click **Connect Scene Material Animations**. Only recognized time drivers in local library materials used by objects in the current scene are connected. Connect again after adding materials. Linked read-only materials and Blendermania custom UV animation graphs are left alone. Material copies shared by objects or scenes remain shared.

The shared **UV / Material Animations** switch controls connected previews. With **Sync with Timeline**, Space plays/pauses the timeline; the scene start frame is time zero. Without timeline sync, use Blendermania's Play, Time and Speed controls (Shift+Alt+Space). Both tools read the same time; no second playback timer is introduced.

Non-empty native animation inputs other than RaceTime are fixed at **Gameplay Preview Time (s)** by default. Enable **Simulate Gameplay Inputs** to demonstrate those inputs using the shared clock. This is a demonstration, not recovered gameplay timing. Zero is an unverified example state, not a certified resting state. Materials without an explicit native input retain time-based preview behavior; that alone does not prove they loop in game. RaceTime is previewed by the shared clock, not a full race simulation.

**Restore Original Material Clocks** restores original expressions and removes the bridge variables throughout the blend file. Disabling Materials Toolbox also restores them. Restore before disabling Blendermania or sharing a file with someone who lacks the bridge. Saving/reopening with both add-ons enabled retains the connection.

The master library and published bundles are unchanged. This tool edits preview clock drivers of appended scene copies only; it does not modify native export settings or configure gameplay after export.

## Inventory

The current master contains 75 animated material assets and 82 time drivers. All 82 were connected and restored in a headless test. Tests cover the shared manual clock, timeline/frame-start offset, UV switch, fixed gameplay input, explicit simulation, idempotent connection, saving/reopening, and unchanged material metadata. Interactive playback and game rendering have not been tested for this integration.

| Material | Recorded native input | Default connected behavior |
| --- | --- | --- |
| `TM_BlueBay_Water_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost2_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost2_SpecialFX_ColorBlindness_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost2_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost2_TriggerFX_ColorBlindness_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost_SpecialFX_ColorBlindness_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Boost_TriggerFX_ColorBlindness_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Chrono-00-00-001_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-00-00-01_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-00-00-10_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-00-01-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-00-10-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-01-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Chrono-10-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-00-00-001_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-00-00-01_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-00-00-10_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-00-01-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-00-10-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-01-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoCheckpoint-10-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-00-00-001_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-00-00-01_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-00-00-10_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-00-01-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-00-10-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-01-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_ChronoFinish-10-00-00_asset` | `RaceTime` | Shared clock (race-time approximation) |
| `TM_Cruise_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Cruise_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Fragile_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Fragile_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_GlassWaterWall_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_GreenCoast_Water_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_ItemObstacle_ScreenPusherLevel0_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemObstacle_ScreenPusherLevel1_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemObstacle_ScreenPusherLevel2_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel0_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel1_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel2_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_ItemTorchFlame_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoBrake_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoBrake_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoEngine_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoEngine_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoSteering_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_NoSteering_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_RaceScreenStart_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_RaceScreenStartMed_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_RaceScreenStartSmall8m_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_RaceScreenStartSmall_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_RaceTriggerFXCheckpoint_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_RaceTriggerFXFinish_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_RaceTriggerFXMultilap_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_RedIsland_Water_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Reset_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Reset_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_ScreenPusher_asset` | `ChallengeStartLight5` | Fixed example input |
| `TM_SlowMotion_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_SlowMotion_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_SpecialFXGateGameplay_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_SpecialFXTurbo_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_TriggerFXGateGameplay_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_TriggerFXTurbo_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Turbo2_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Turbo2_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_TurboRoulette_Decal_asset` | `TurboRoulette` | Fixed example input |
| `TM_TurboRoulette_Sign_asset` | `TurboRoulette` | Fixed example input |
| `TM_TurboRoulette_SignOff_asset` | `TurboRoulette` | Fixed example input |
| `TM_TurboRoulette_SpecialFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_TurboRoulette_TriggerFX_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_Water_asset` | `` | Shared clock; native loop behavior unclassified |
| `TM_WhiteShore_Water_asset` | `` | Shared clock; native loop behavior unclassified |
