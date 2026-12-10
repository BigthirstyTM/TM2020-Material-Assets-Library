# TM Materials Toolbox

TM Materials Toolbox is a separate optional Blender 5.3 extension for tools used
with the material library. It includes Foliage Preview, Material Animation Preview and Material Settings. More tools can
be added without changing the Materials Library extension.

Use the [TM Materials Toolbox installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/)
for the installation button, instructions and four actual Blender examples.
Version **0.4.24** is published. The public download, native installation, restart and sprite generation passed verification.

Version **0.4.24** includes [Material Settings](MATERIAL-SETTINGS.md):
supported custom material export colors, scoped masked palette previews,
live mesh UV scaling and supported custom material controls.
The native custom-material color picker updates the active material immediately
and uses the same supported color as Blendermania's standalone exporter
(including CustomIce). Brush palette previews apply to Scene by default, or to
a Collection/Selected scope, covering every compatible material slot. Linked
materials automatically share reusable editable copies; native identity is retained.
The palette preview includes 13 native palette names, colorblind variants and
a game-style grid with five clickable swatches per palette, a colorblind toggle and a persistent, resizable Expand window with Swatch size and Columns controls; the map-wide palette must currently be chosen in the target
map editor. Brush swatches provide a Blender material preview; choose the map palette in the game's map editor.
Fixed brush color per standalone material still requires converter support;
the preview must not be mistaken for that export feature.

After installation, enable TM Materials Toolbox, press N in the 3D Viewport,
and open **TM Materials Toolbox > Foliage Preview**. Enable **Automatic foliage
preview**. Apply a supported terrain material and use Material Preview or
Rendered. **Refresh Foliage Preview** rebuilds the generated sprites.

Five original texture atlases and native placement records for 37 material
records are included. A local game installation is not needed for this tool.
Matching materials are identified by their native link or supported asset name.
UV routes require suitable BaseMaterial or active UV coordinates.

The generated vegetation uses crossed sprite cards and approximates the game;
wind and exact game rendering are not reproduced. Large objects have a preview
limit. Generated objects are kept in an `_ignore_` collection and marked for
exclusion where Blendermania provides its ignore properties. They are preview
helpers, not game-export vegetation. Disabling the add-on removes them.

The tool does not change library registration, material graphs, native export
links, or the scene World. Its feature module has its own register/unregister
entry points so it can later be integrated into Blendermania.

Headless Blender 5.3 tests cover native ZIP install and restart, decoding all
five atlases, actual sprite generation, repeated refresh without duplicates,
toggle cleanup, disable cleanup and preservation of the host object and World.
No interactive drag-and-drop or game exporter test is claimed.

Build from source with `python tools/build_materials_toolbox.py --output dist/toolbox`.

See [Material Animation Preview](MATERIAL-ANIMATION-PREVIEW.md) for the shared Blendermania clock, timeline playback with Space and explicit gameplay-input simulation. Click Connect Materials once after applying materials; then use the shared UV and playback controls.

Version 0.3.8 fixes Expand failing to open a palette window. The native window lifecycle was tested in an isolated Blender UI process: open, palette selection, keep open while using the main window, prevent duplicates, close and reopen.

## Updates without restarting Blender

Starting with 0.3.9, open **N > TM Materials Toolbox > Updates**.
With Blender **Online Access** enabled, the add-on checks the official listing
15 seconds after startup and then hourly. **Check for Updates** checks manually.
When a newer compatible release is found, **Update to <version>** appears.
Click it to download, verify and install that update using Blender's native
extension installer. Only update checks are automatic; installation requires
the button. Automatic checks can be turned off in the panel or add-on preferences.

The installer unloads the old Toolbox and imports the updated modules in the
same session. Scene settings, current masked palette values and their restore
backups, shared animation drivers, generated foliage and open palette-window
tracking are retained. A failed activation attempts to reinstall the previous
version. The temporary rollback ZIP is retained if rollback also fails.

Installing the updater itself needs one initial Blender restart. Later updates
through this button do not. The feature requires the standard Blender extension
installation, rather than importing the source as a development Python module.
The Materials Library and Studio Lights remain separate installations.

Same-process native replacement and intentional failed-package rollback were
tested in an isolated Blender profile, including preservation of previews,
foliage counts, clocks, settings and the automatic-check preference. Fixture
versions used for that test are not published releases.

The real public update from 0.3.9 to 0.4.0 was also verified in one Blender
process through the official listing and download, without restarting Blender.
Version 0.4.0 also ensures the first automatic check runs on computers with
less than one hour of uptime.

Version 0.4.1 makes Expand a palette-only window: unrelated material panels,
editor navigation and the search field are hidden there. Normal Properties
editors keep their panels. The window stays open when working elsewhere;
resize its edges or adjust Swatch size and Columns. Use the update button
in 0.4.0 or later to install this change without restarting Blender.

Version 0.4.2 applies palette swatches and native export colors to the active
material slot of all selected editable meshes with compatible materials. Each
material uses its own mask and table. Unsupported materials are skipped.
Shared or linked materials are isolated per object slot so unselected objects,
shared mesh data and other slots stay unchanged. Restore Original Preview
restores the selected material previews. Placed map items also receive the
native color slot when their palette preview succeeds. Existing standalone
brush-palette export limitations still apply.

Version 0.4.3 loads Updates first at the top of the sidebar,
followed by Foliage Preview, Material Animation Preview and Material Settings.

Version 0.4.4 also shows the installed version in the Updates panel header,
even when collapsed. When a newer compatible version is available, the
Update to <version> button uses Blender's red alert styling; the normal
Check for Updates button stays neutral.

Version 0.4.5 fixes update checks freezing after opening a blend file. The
result-processing timer and deferred installation survive file loads. Manual
checks and panel redraws restore a missing timer. Native GUI event-loop tests
cover checks after loading files, a missing timer, and file loads during an
in-flight check, without manually processing updater results.

If 0.4.0?0.4.4 is stuck on Checking for updates, install the 0.4.5 ZIP once
through Preferences > Get Extensions > Install from Disk. If the fixed files
were already installed on disk, one Blender restart loads the repair.

Version 0.4.6 added live absolute UV repetition on selected meshes and Restore
Original UVs, preserving LightMap and unselected shared mesh users. Original
UVs are retained in saved projects. World projection remains unaffected. See
the [brush-colour export research](BRUSH-COLOR-EXPORT-RESEARCH.md) for the
converter limitation and GBX named-constant feasibility test.


Version 0.4.7 simplifies Material Settings by removing the separate map-item colour export section, native material override block, linked shader projection/speed notice, native terrain vegetation notice and Tree Leaf Settings panel. Existing Blendermania data and settings are retained.


## Foliage preview density (0.4.19)

UV-projected foliage routes now collapse repeated hits on the same world position, removing repeated sprites on reused UV islands. A new Sprite density slider (default 1.0) scales generated sprites down to approximate the in-game vegetation density while the native runtime transition mask remains unrecovered. The preview label and quality text describe the approximation. Placement records, atlas cutouts, tile scale and rotation remain the native values described in 
ative-effects.json. Chraz's TransitionToLand feedback is addressed by the density control plus deduplication; exact per-material masking still needs a game-side capture.

## Foliage mask correction (0.4.25)

Versions 0.4.23–0.4.24 incorrectly treated the undecoded U05/U03 ratio as
a spawn probability and selected the first image ending in `_M.dds` as a
foliage mask. Neither interpretation was established from engine code.
The M image was often an unused source node shared by different materials;
it therefore suppressed foliage and erased transition-specific differences.
Both assumptions have been removed.

The preview now samples the material's authored TBaseColor/TBaseColorOp
overlay alpha through BaseMaterial UVs. WORLD routes represent the underlying
projected terrain and use the uncovered fraction (1 minus overlay opacity).
UV routes represent the overlay and use its opacity. Selected vertex-alpha
and fallback controls in Deco native layer controls are respected. Plain
terrain without an overlay remains ungated by texture. Materials that share
native placement data may share candidate positions; different transition
overlays independently determine which candidates are visible.

The 0.5 visibility cutoff is a Blender preview convention. The recovered shader
blend is texture alpha multiplied by selected vertex alpha; this does not prove
the engine uses that cutoff or the same vegetation spawning rule. Exact runtime
spawn conditions, RandomInstances semantics and neighboring-block effects remain
unresolved. The preview must not be described as an exact game reproduction.

POINT and CORNER colors are interpolated at each candidate, UV repetition uses
the image node's repeat setting without a vertical flip, and mixed material
slots retain separate masks. Masked upper floors no longer block lower floors.
After updating, use Refresh Foliage Preview on an existing scene.

## Foliage sprite scale from atlas span (0.4.24)

Native placement sizes are fractions of the atlas image span, computed as atlas pixels divided by the model's TexelByMeter (256 for grass and plants, 64 for bushes and rocks). This replaces the previous tile-based guess and matches measured in-game grass heights of roughly 0.4-1 m. The manual density control remains removed; placement data stays fully native.

## Scoped color palettes and cleanup (0.4.19)

Apply to Scene (default), Collection and its children, or Selected. First click a palette card to select the single scene-wide palette. Its five swatches become available; other palettes have inactive swatches. Scene applies one colour to every compatible slot. Selected and Collection allow different colour slots within that same palette. Switching palette updates existing coloured scene materials while retaining their slots. Each material uses its own native table and mask. Linked assets cannot be edited directly. The Toolbox automatically shares editable scene copies; repeat color changes reuse them. A collection or selection change isolates materials from users outside the scope. Palette colors remain Blender previews with the existing map/item export limits.

Material Cleanup > Consolidate Duplicate Materials groups every local copy by native asset identity and base name. `.001`, `.002` and later copies therefore merge into the original `TM_RoadTech_asset` datablock, even when their previews or settings drifted after copying. Deliberate export colours and animated or unsupported materials remain separate. Unused numbered duplicates involved in this operation are removed, including hidden duplicate mesh-slot references. Unrelated orphan datablocks and materials still used outside the scope are retained. The operation supports Undo.

The visual refresh adds the TM Materials Toolbox title/version and labeled blue preview, green export, purple material and orange update markers. Foliage and Animation start collapsed in a fresh sidebar.


The opaque dark-grey title banner has rounded upper corners, joins the Updates panel and shows a colored screwdriver/wrench logo, uppercase TM MATERIALS TOOLBOX name and one version. It follows the sidebar scroll position and is limited to this tab. Bold panel titles use matching colored tool icons: update arrow, foliage leaf, animation play button, material sliders and cleanup brush. The redundant Viewport Preview labels and Active Material information block are removed. The addon never changes global UI colours or fonts.


### Version 0.4.26: transition foliage

The Foliage Preview panel includes **Experimental transition placements**, off
by default. Enable it and refresh foliage to compare authored placements embedded
in transition textures with the existing base preview. The added route uses the
texture's normalized UV placement coordinates and does not apply an extra image
alpha cutoff. Its combination with base foliage, native mask filtering and
texture rotation have not been validated against the game. Counts describe the
preview, not guaranteed exported instances. Solid and ground decals remain
outside this crossed-sprite preview. Switching the option off restores baseline
routing. The unverified GreenCoast TrackWallInWorld grass route is disabled.

The new data does not alter an exported item's RandomInstances flags. The experimental placement option is off by default.
