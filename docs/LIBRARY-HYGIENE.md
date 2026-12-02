# Portable export metadata and viewport HDRIs

The library hygiene update sets both Blender's actual Blendermania material
properties and serialized export settings to `Trackmania2020`. Native-linked
materials use their existing Link with an empty BaseTexture. Native links,
physics/gameplay overrides, shaders, packed image bytes, catalogs, badges and
asset identities are preserved.

Distributed files use relative texture paths. Machine-specific paths are
removed from custom properties, Blender 5 system properties, nested JSON,
packed-image filenames and append provenance. Release gates scan the actual
decompressed Blender files and public payloads, as well as checking material
properties after reopening.

MaterialLib excludes exactly these rejected original aliases: `WarpCeiling`,
`WarpDetails`, `WarpGlass`, `WarpTechnic`, `WarpWall2` and `WarpWall`.
Their `_WithLightmap` definitions remain available. Other Warp materials are
unaffected; the original preview assets remain in Complete's Preview only.

## Viewport HDRIs

The 20 original EXRs remain World assets for scene lighting and rendering.
They can additionally be installed as Blender Studio Lights for the Material
Preview environment menu. Their unique names follow `TM2020_BlueBay_Day.exr`.

The offline installer installs these lights during Blender configuration.
If you skipped configuration, run the included `configure_blender.py` through
Blender's Python as described in the installation instructions, or install
the EXRs manually through Preferences > Lights > HDRIs > Install.

The remote installation page provides a separate 671 MB viewport HDRI pack.
Extract it, click Install in that same HDRI preferences section, open `HDRIs`
and select all 20 EXRs. Blender copies them into its user Studio Lights folder;
no account-specific path is embedded in the pack. The optional
`install_hdri.py` can also install them using Blender's Python.

A native asset-library extension registers an asset library and cannot run
an arbitrary installer on drag and drop. Consequently its small extension ZIP
does not install Studio Lights or configure Blendermania. The separate
MaterialLib download remains available on the installation page.

An optional, separate [Studio Lights add-on extension](STUDIO-LIGHTS.md) can
install the HDRIs automatically through its own drag-and-drop button. The
Materials Library extension and existing users' library settings remain
unchanged. The Studio Lights extension handles updates to its own EXRs.

Restart Blender after an external HDRI installation if an already open
session has not refreshed its lighting menu. Material Preview uses the chosen
Studio Light when Scene World is disabled; rendered scenes use their World.
Previously appended scene materials retain their existing metadata until
replaced with a fresh copy from the updated library.
