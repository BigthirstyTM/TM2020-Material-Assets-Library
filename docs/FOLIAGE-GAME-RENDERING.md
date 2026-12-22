# Global game rendering checkbox

Historical note: Materials Toolbox 0.4.43 added **3D texture decals (game, global)** to the Foliage Preview panel. The control has been removed. Change the option in Trackmania itself.

This checkbox reads and writes the real Boolean `Decals_3D (TextureDecals)` in the active saved graphics profile of Trackmania's `Config/Default.json`. It uses `DisplaySafe` when `IsSafeMode` is true, otherwise `Display`. The inactive profile, 2D decal setting and all other settings retain their values and original formatting. The control is not a scene-only Blender preference, a material setting, or item-export metadata.

Close Trackmania before changing it. A process-name check disables the control while the game is running, and a fresh check guards the actual write. The saved setting takes effect at the next game launch. No game focus, input, memory write, map edit or automatic restart occurs. If the configuration is missing or cannot be read, a config-file picker is available in the panel. The default path is Documents/Trackmania2020/Config/Default.json.

Opening the panel, registering the addon, opening a .blend file or installing the update does not toggle the game setting. It is changed only by deliberately using the checkbox. The actual saved value is always read back. A first-change backup is stored alongside the config as `Default.json.tm-toolbox-foliage.original`; subsequent toggles preserve that backup. Writes use an atomic replacement and abort if the game starts or another process changes the file during preparation.

## Scope

The executable registers a native scene-decal Boolean named `DrawParams3d.EnableDecals`. Its callback checks the current 3D-decal configuration before enabling the manager. The corresponding saved 3D texture-decal configuration is therefore useful to expose separately from Blender's atlas-card visibility.

This is a client graphics switch, shared by the entire game on this PC. It is not exported with an item. Enabling rendering does not guarantee that the native generator creates foliage at every placement, fill the entire material mask, remove random selection, select a species, or provide a paint mask. A fresh live A/B of this exact foliage family and a separate exportable per-item generation control are still unproved. The checkbox must not be described as 'always generate foliage'.

## Validation

Headless Blender 5.3 tests use temporary config copies to verify both profile paths, literal-only changes, invalid input rejection, backups, repeated toggles, running-game rejection, concurrent-file-change rejection, real RNA checkbox setters/getters and loading a saved .blend without writing configuration. The actual user config is checked byte-for-byte unchanged after the test. Existing scatter and vertex-alpha mask regressions are also run for this update. File read/write tests do not constitute an in-game rendering test.
