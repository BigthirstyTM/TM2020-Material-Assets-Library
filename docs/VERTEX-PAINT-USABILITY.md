# Vertex Paint and material information

Materials Toolbox **0.4.38**, online Materials Library **1.0.21**. Offline
packages are unchanged. Refresh the remote listing, download and append fresh
assets to receive new saved descriptions; existing scene materials keep their
old information.

## Material information

Every material now includes **Mapping**, alongside Physics, HasBasematerial and
HasLightMap. Alpha is a shader input with different jobs in different families:

- Reviewed DecoHill and PyPxz/UV transition families: **World projection at
  stored alpha 0%; BaseMaterial UV at stored alpha 100%**, weighted by the
  native texture mask. This is the opposite of a universal "painted = projected"
  label. Partially masked areas may still show projection at alpha 100%.
- Deferred decals: BaseMaterial UV; alpha controls decal opacity. Projected
  geometric decals additionally use a BaseMaterial UV mask. Endpoint directions
  are not asserted where the native permutation has not been verified.
- Water: BaseMaterial UV; alpha scales normal perturbation, from flat normals
  at 0% to authored waves at 100%. It is not an opacity fade.
- GlassWaterWall: BaseMaterial UV; alpha controls foam opacity and normal
  strength. Zero alpha does not make the whole water-wall material invisible.

Unresolved mappings are identified without inventing an alpha behavior.
**isAnimated: Yes** indicates an audited automatic animation or the adapted
material's automatic image sequence. Configurable moving-group flipbooks retain
their separate setup instruction and search tag. Animation is no longer listed
as a generic Supports entry.

## Fill selected faces or vertices

Only the active material's available **Alpha** and/or **RGB** buttons are shown.
There is no Auto button. Switching materials automatically selects an available
method; when both are supported, either channel can be chosen.

Select faces/vertices in Edit Mode, choose Alpha or RGB, and click **Fill
selection**. Alpha uses **Alpha target**; RGB uses the colour picker. Unselected
corners and the other channel remain unchanged. These operations return to Edit
Mode after writing the real exportable `Color` attribute.

**Fill face scope** (Alpha) and **Fill colour** (RGB) use the Faces selector.
Selected faces is the default. In Edit Mode, fills and alpha presets respect the
mesh selection unless **Whole object** is explicitly chosen. **Active material**
still limits Object/Vertex Paint operations to that material slot.

The alpha presets fill immediately and also select that paint target. Changing
Alpha target or the RGB picker alone does not fill the mesh. The old RGB
**Live fill in this face scope** control and behavior have been removed.

## Paint Alpha

Choose a target such as 35%, click **Paint Alpha**, and drag on the mesh.
Blender's native brush calculates coverage and falloff; the Toolbox applies
those weights toward the target on `Color.alpha` while preserving RGB. No proxy
colour channel or exporter patch is needed. Full-strength strokes at the brush
centre reach the target; repeated softer strokes approach it from either side.

Adjust the brush radius/strength in the panel. Middle mouse and wheel still
navigate. Enter/right-click finishes the target-paint session; Escape restores
the colour values from its start. **Finish Painting** returns to Object Mode and
restores the saved face-selection/mask settings. Paint RGB continues to use
Blender's native alpha-preserving MIX brush.

Vertex painting requires vertices within the brush. A small stroke in the
centre of a four-corner plane can change nothing. Subdivide or enlarge the
brush to create finer transitions; the Toolbox never subdivides automatically.

**Show mesh edges** now enables actual object wire edges and the paint-wire
overlay, and turns viewport overlays on. This has been visually checked in
Material Preview; it is not just a toggle of an otherwise hidden overlay flag.

## Reset after geometry edits

The first edit records the original channel. New backups also live in hidden
FLOAT/FLOAT_VECTOR face-corner attributes, which Blender interpolates with
topology edits such as subdivision. These are not extra vertex-colour layers.
Reset preserves the other channel, material boundaries and separate mesh users.
The backups survive saving and reopening the blend file.

An old packed-array backup cannot be reconstructed after its topology has
already changed. Undo that geometry change, or use **Record current as
original** to establish a new whole-mesh RGB/alpha baseline explicitly. This
button discards both earlier original snapshots; it does not recover lost data.

## Verification scope

Tests cover selected-face/vertex fills, Edit Mode retention, alpha/RGB isolation,
shared meshes, topology-aware reset, legacy guards and save/reopen. Native
operator-driven GUI tests cover arbitrary target dabs from both directions,
modal ray hits and cancel, and visible wire overlays. This is not a new
game-render parity test. Remote bundles preserve shader graphs, export bindings,
packed textures and thumbnail pixels; only material descriptions/tags change.
