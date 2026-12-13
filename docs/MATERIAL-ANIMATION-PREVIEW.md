# Shared material animation preview

Materials Toolbox **0.4.32** adds **Play Internal Clock** and automatic connection of newly applied materials while material preview is enabled. Restore Original Clocks disables automatic reconnection. The clock still belongs to Blendermania; no second playback timer is added. See [the current controls and flipbook distinction](PERFORMANCE-AND-FLIPBOOKS.md). Native moving-group capability is separate from an automatic material animation.

This integration targets Blendermania 4.4.12 and Blender 5.3. Materials Toolbox 0.2.1 introduced this optional integration; its reviewed input policy is updated in version 0.4.27. See the [installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/) for the animated comparison and installation button.

In **N > Materials Toolbox > Material Animation Preview**, click **Connect Scene Material Animations**. Only recognized time drivers in local library materials used by objects in the current scene are connected. Connect again after adding materials. Linked read-only materials and Blendermania custom UV animation graphs are left alone. Material copies shared by objects or scenes remain shared.

The shared **UV / Material Animations** switch controls connected previews. With **Sync with Timeline**, Space plays/pauses the timeline; the scene start frame is time zero. Without timeline sync, use Blendermania's Play, Time and Speed controls (Shift+Alt+Space). Both tools read the same time; no second playback timer is introduced.

Only reviewed inputs `RaceTime` (Chrono) and `TurboRoulette` connect to the shared clock. Explicit water preview clocks also remain supported. An empty native input no longer qualifies a material for connection: the other FX inputs still require a separate native behavior audit.

`ChallengeStartLight5` selects texture states for Pusher and start-screen materials. It is not an automatic clock. The corrected library holds its eleven authored preview clocks at input zero. This is a static example, not a verified in-game resting state. Native texture-frame selection and export bindings are preserved. Existing scene copies are migrated when connecting or restoring clocks; recognized older Toolbox bridge backups are also changed so disconnecting cannot restore automatic playback. Custom driver expressions are left alone. The former gameplay simulation controls are no longer offered; old saved properties remain readable for compatibility.

**Restore Original Material Clocks** restores automatic expressions and removes bridge variables throughout the blend file. Disabling Materials Toolbox also restores them. The reviewed state-selection correction remains static. Saving/reopening with both add-ons enabled retains the automatic connections. These controls do not configure exported gameplay.

## Inventory

The corrected bridge connects 35 clocks: 21 Chrono digit clocks, three TurboRoulette clocks and eleven authored water preview clocks. Regression tests cover manual time, timeline/frame-start offset, UV switch, static gameplay states, old-bridge migration, custom-driver preservation, save/reopen and restoration. Game rendering and interactive playback have not been verified in this correction.

| Material | Recorded native input | Default connected behavior |
| --- | --- | --- |
| `TM_BlueBay_Water_asset` | `` | Authored water preview clock |
| `TM_Boost2_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost2_SpecialFX_ColorBlindness_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost2_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost2_TriggerFX_ColorBlindness_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost_SpecialFX_ColorBlindness_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Boost_TriggerFX_ColorBlindness_asset` | `` | Not connected; native loop behavior unclassified |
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
| `TM_Cruise_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Cruise_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Fragile_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Fragile_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_GlassWaterWall_asset` | `` | Authored water preview clock |
| `TM_GreenCoast_Water_asset` | `` | Authored water preview clock |
| `TM_ItemObstacle_ScreenPusherLevel0_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemObstacle_ScreenPusherLevel1_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemObstacle_ScreenPusherLevel2_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel0_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel1_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemObstacleDiscontinuous_ScreenPusherLevel2_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_ItemTorchFlame_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoBrake_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoBrake_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoEngine_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoEngine_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoSteering_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_NoSteering_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_RaceScreenStart_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_RaceScreenStartMed_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_RaceScreenStartSmall8m_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_RaceScreenStartSmall_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_RaceTriggerFXCheckpoint_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_RaceTriggerFXFinish_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_RaceTriggerFXMultilap_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_RedIsland_Water_asset` | `` | Authored water preview clock |
| `TM_Reset_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Reset_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_ScreenPusher_asset` | `ChallengeStartLight5` | Static texture-state example (no clock) |
| `TM_SlowMotion_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_SlowMotion_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_SpecialFXGateGameplay_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_SpecialFXTurbo_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_TriggerFXGateGameplay_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_TriggerFXTurbo_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Turbo2_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Turbo2_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_TurboRoulette_Decal_asset` | `TurboRoulette` | Shared clock |
| `TM_TurboRoulette_Sign_asset` | `TurboRoulette` | Shared clock |
| `TM_TurboRoulette_SignOff_asset` | `TurboRoulette` | Shared clock |
| `TM_TurboRoulette_SpecialFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_TurboRoulette_TriggerFX_asset` | `` | Not connected; native loop behavior unclassified |
| `TM_Water_asset` | `` | Authored water preview clock |
| `TM_WhiteShore_Water_asset` | `` | Authored water preview clock |
