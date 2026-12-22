# Materials Toolbox

Standalone Blender 5.3 extension, version 0.4.40.

0.4.40 removes Record current as original from both Vertex Paint panels.

0.4.39 corrects the Fill selection icon in both channels. An invalid icon in
0.4.38 interrupted panel drawing and hid the remaining paint/reset controls.

Vertex Paint includes **Paint Alpha** toward a chosen 0–100% target, explicit
**Fill selection** for faces/vertices in both channels, and visible mesh-wire
overlays. Edit Mode fills respect the selection unless Whole object is chosen.
The RGB picker never fills automatically. Original RGB/alpha backups use hidden
non-colour mesh attributes, so Blender carries them through subdivision; older
invalid backups need undo or an earlier blend backup.
See `docs/VERTEX-PAINT-USABILITY.md` for controls and mapping semantics.

The compiled `data/material-registry.json` is the shared source for reviewed
paint capabilities, automatic clocks, native foliage routing, flipbook routing
and shader culling. Asset description/tag generation reads the same registry.
It retains texture slots, UV generators, decoded constants and raster states
with source references. Unknown data is not interpreted as an enabled feature.

## Native material sides (optional preview)

**Settings > Backface Culling (Native)** is off by default. It applies audited
native shader sidedness to editable materials used on loaded meshes, including
newly dropped materials. It works independently of the panel-layout choice.
Only Blender's material backface-culling flag changes; shader nodes, normals,
geometry and export properties remain intact. Disable it to restore the
captured original flags. Unregistering the add-on restores them too.

Use **Material Preview** or **Rendered** with Eevee. The Settings panel offers a switch to Material Preview when needed. Solid mode has a separate viewport-wide
culling switch, and Cycles ignores this material flag. Unknown materials stay
unchanged. Linked materials stay read-only; Make Editable Copy can prepare the
active material slot explicitly. Hover over the Native sides status for shader
evidence and limitations.

The audit records the complete available native parent-material/shader chain,
not Blender defaults or a name-based guess. Out of 1172 source assets, 769 have
one-sided shader state and 60 have two-sided state; 343 are unresolved or
preview-only. Of the 873 online material assets, 44 are unresolved. These are
archived render states, not proof of runtime overrides or visible game output.
See `docs/MATERIAL-SIDES.md` and the per-material JSON/CSV report.

Repeated static instructions are in control tooltips. Actual errors, changing
values and missing-dependency status remain visible in the panels.

## Settings: section focus and material tools

Open **N > TM Materials Toolbox > Settings**. **Original Panel Layout** is on
by default and restores the native Blender panels from before the Settings
addition, including their original header drawing, icons and backgrounds.
Blender exposes no public setter for native panels' collapsed state, so the
automatic focus options are inactive in this layout. Turn Original Panel
Layout off to use the optional smart layout. The two focus choices remain
stored when switching layouts.

Both focus options are off by default
and are stored in Blender add-on preferences. Use **Save Preferences** if
automatic preference saving is disabled.

- **Auto-collapse / Focus**: manually opening a section closes the others.
- **Auto-open Material Tools**: selecting a mesh, switching its active material
  slot or dropping a material opens the applicable tools. Material Settings
  supplies UV controls for every material; audited vertex-paint support opens
  Vertex Paint, foliage routes open Foliage Preview, and supported animation
  inputs, moving-group flipbooks or custom UV animations open Animation Preview.

When both options are enabled, automatic material selection focuses **all**
matching sections as one group. A subsequent manual open focuses that single
section. Closing a section is respected until the active object, material,
slot or supported features change. Without Focus, automatic opening preserves
other open sections. Empty selection leaves the layout unchanged.

The controls only change section visibility. They do not turn preview features
on, start animations, activate paint mode or edit/export any material data.
The sidebar uses explicit section buttons because Blender has no public API
to set other native panels' collapsed state. Section visibility is local to
the workspace screen and is not saved into the blend file.

Install the ZIP through Preferences > Get Extensions > menu > Install from Disk,
then enable Materials Toolbox. Open the 3D View sidebar with N and select
Materials Toolbox > Foliage Preview. Enable Automatic foliage preview, or use
Refresh Foliage Preview. Use Material Preview or Rendered to see textures.

The toolbox does not require Blendermania to generate previews. Existing
material assets and material-library settings are unchanged.

Supported terrain materials generate vegetation from bundled original atlas
images and native placement records. Projection uses crossed sprite cards and
remains an approximation: it does not reproduce all game rendering or wind.
Surface orientation and, for UV routes, the BaseMaterial or active UV map affect
placement. Each object is limited to 12,000 sprites and 160,000 candidates.

Generated objects are placed in _ignore_Trackmania Foliage Preview, are marked
for exclusion where Blendermania's ignore properties exist, and are removed
when the toolbox is disabled. They are preview helpers, not export vegetation.
No game exporter compatibility claim is made for other exporters.

The foliage module is registered independently from the toolbox entry point,
so more tools can be added and the module can later be integrated into
Blendermania without installing a second foliage updater.

Python code: GPL-3.0-or-later. Bundled Trackmania data and texture assets remain
the property of their respective rights holders; the code license does not
relicense game assets.
