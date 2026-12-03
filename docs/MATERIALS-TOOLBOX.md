# Materials Toolbox

Materials Toolbox is a separate optional Blender 5.3 extension for tools used
with the material library. It includes Foliage Preview, Material Animation Preview and Material Settings. More tools can
be added without changing the Materials Library extension.

Use the [Materials Toolbox installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/)
for the installation button, instructions and four actual Blender examples.
Version **0.3.8** is published. The public download, native installation, restart and sprite generation passed verification.

Version **0.3.8** adds [Material Settings](MATERIAL-SETTINGS.md):
native placed-item palettes, supported export colors, masked palette previews,
mesh UV scaling, custom UV animation controls and Tree Model leaf controls.
The native material color picker updates the selected material immediately and
uses the same color as Blendermania's standalone exporter (including CustomIce).
Library-linked materials are automatically copied into the selected object's
active material slot before a color edit, preserving native export identity.
The palette preview includes 13 native palette names, colorblind variants and
a game-style grid with five clickable swatches per palette, a colorblind toggle and a persistent, resizable Expand window with Swatch size and Columns controls; the map-wide palette must currently be chosen in the target
map editor. Swatches set the item color when used on placed map items.
Fixed brush color per standalone material still requires converter support;
the preview must not be mistaken for that export feature.

After installation, enable Materials Toolbox, press N in the 3D Viewport,
and open **Materials Toolbox > Foliage Preview**. Enable **Automatic foliage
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

See [Material Animation Preview](MATERIAL-ANIMATION-PREVIEW.md) for the shared Blendermania clock, timeline playback with Space and explicit gameplay-input simulation. Click Connect Scene Material Animations once after applying materials; then use the shared UV and playback controls.

Version 0.3.8 fixes Expand failing to open a palette window. The native window lifecycle was tested in an isolated Blender UI process: open, palette selection, keep open while using the main window, prevent duplicates, close and reopen.
