# Vertex Paint tools

Historical controls for Materials Toolbox **0.4.31**, Blender 5.3 or newer.
For current **0.4.38** controls, selected fills, target painting and reset after
subdivision, see [Vertex Paint usability](VERTEX-PAINT-USABILITY.md).

Open **N > TM Materials Toolbox > Vertex Paint** with a mesh selected. Auto follows the active material's verified native channel; Alpha and RGB can also be selected manually. The tools edit the exportable mesh `Color` attribute. Alpha edits preserve RGB; RGB edits preserve alpha. UV maps and other colour attributes are preserved.

![Vertex Alpha controls and native material preview](images/vertex-alpha-toolbox.png)

## RGB controls

Choose **RGB** or use **Auto** on a supported RGB material. Use the colour picker and **Fill colour**, **White / neutral**, **Black**, or enable **Live fill in this face scope** to preview picker changes immediately. These write the actual exportable RGB values.

**Paint RGB** activates Blender's native MIX brush with alpha writing disabled. The picker controls this dedicated brush; radius and strength are available in the panel. **Reset RGB to original** restores RGB captured before the first Toolbox RGB edit, within the chosen face scope, while retaining alpha changes. RGB and alpha snapshots persist separately after saving and reopening.

Updated materials require **Materials Library 1.0.14** and fresh asset copies. Custom/Hue-family surfaces multiply base colour; TriggerFX and CustomMod effects multiply emission. White is neutral and black suppresses that contribution. Water uses alpha to scale normal ripples, not transparency. See the [complete material guide](VERTEX-PAINT-MATERIALS.md).

## Alpha fill and preview

- Pick a material slot directly in the panel when the object has multiple slots.
- **Faces: Active material** changes only faces using that slot. This is the default.
- **Selected faces** uses the current face selection; select faces in Edit Mode first.
- **Whole object** changes all faces on the active object.
- Drag **Alpha** from 0% to 100%, or use the **0% / 50% / 100%** presets.
- **Invert** reverses alpha inside the chosen scope.
- **Reset to original** restores alpha recorded before the first Toolbox edit,
  using the current face scope. It preserves subsequent RGB changes.
- Mixed alpha shows its range; the slider displays the mean and fills the chosen
  faces uniformly when moved. Use painting to retain a spatial gradient.

The viewport switches to Material Preview when applying alpha. The endpoints
depend on the shader: for reviewed DecoHill/transition materials, zero reveals
the projected base and one applies the UV decoration through its texture mask.
For water or opacity shaders, alpha has the material's own meaning.

The panel checks whether `Color` alpha reaches the current material output,
including group socket connections. An unused alpha node does not count.
It separately reports the known native Color0 export declaration. A material
without a connected alpha input will not acquire a new shader input just by
painting mesh colours. Use current library materials for the corrected previews.

## Paint directly in the viewport

1. Choose the object, active material slot and face scope.
2. Click **Paint to 0%** or **Paint to 100%**.
3. Paint on the mesh with Blender's native Vertex Paint mode. The dedicated
   **TM Vertex Alpha** brush uses Erase Alpha or Add Alpha and preserves RGB.
4. Adjust **Brush Radius** and **Brush Strength** in the same panel.
5. Click **Finish Painting** to return to Object Mode and restore the face
   selection and paint-mask settings recorded when this painting session began.

The paint mask follows active material-slot changes and scope changes. Enable
**Show mesh edges** to inspect the paint mesh. Vertex Paint edits vertices, not
texture pixels: a small brush in the middle of a four-corner plane may reach no
vertices at all. Increase the brush radius or add vertices in Edit Mode before
painting. More vertices allow finer transitions. The tools do not change topology
automatically.

On DecoHill materials, the texture mask also limits the effect. Projected grass
outside the UV decoration mask stays visible at both alpha endpoints. Test a
wood or stripe area to see the blend directly while remaining in Vertex Paint.
Native viewport screenshots verify this live update; leaving Paint Mode is not
required.

## Reset to original

The first Prepare, fill, slider or Paint action records the mesh's original alpha.
This backup persists in the blend file and is not replaced by later edits.
Reset follows Active material, Selected faces or Whole object, including mixed
original values. RGB, UVs and other color layers are preserved.

If `Color` did not originally exist, resetting all changed alpha removes the
Toolbox-created layer when its RGB is also unchanged, restoring the native
missing-layer behavior. If RGB has since been painted, the layer stays and only
alpha is restored. An existing Point/Byte layer retains its prepared Corner/Float
storage after alpha reset. Reset refuses changed topology rather than assigning
original values to different vertices. Subdivide before starting the editing
session when a finer mesh is needed.

Edits made before upgrading to 0.4.30 have no recoverable original snapshot.
For those objects, the first edit with this version records their current values.

## Automatic preparation and data preservation

**Prepare Color** creates an active, render/export-selected **Float Color / Face
Corner** attribute named exactly `Color`. Fill and Paint buttons prepare it too,
so a separate preparation click is optional. A newly created layer starts at
alpha 1, matching the reviewed native missing-colour default. If another active
colour layer exists, its RGB is copied into the new Color layer; the original
layer remains unchanged.

Existing Point or Byte Color data is converted to Float Color / Face Corner,
preserving its linear RGBA values. Corner storage prevents edits on one face
from changing the alpha of an adjacent face using another material. A shared
mesh is copied for the active object before editing, preserving other objects.
An incompatible non-colour attribute named `Color` is refused rather than erased.

Older preview graphs with a manual **Use painted vertex alpha** switch are enabled
for editing. If changing that switch would affect other users of the material,
the active object's slot receives an editable copy with its native export
properties retained. The source library is not saved or rewritten.

Presets and painting support Blender Undo. Changes remain after saving and
reopening a project. These are real colour-data edits, not temporary shader
overrides; export them with the appropriate current MaterialLib declaration.

## Verification

Integration checks cover material/selected-face scope, shared-mesh isolation,
RGB and other-attribute preservation, Point/Byte conversion, slider/presets,
Invert, legacy preview isolation, conversion while painting, empty selections,
Edit Mode selection, undo/redo and save/reopen. Native viewport strokes in both
directions were tested on a subdivided DecoHill2 mesh, including RGB preservation,
material-boundary masking and automatic mask changes after switching slots.

The extension is also installed and exercised from its public repository in
an isolated Blender profile. Offline material-library packages are unchanged.
