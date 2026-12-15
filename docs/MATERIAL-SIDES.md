# Native material sides — optional Toolbox preview

Toolbox 0.4.36 introduced this optional preview; 0.4.37 names it
**Settings > Auto Backface Culling from Shader Data**, disabled by default.
The Materials Library's saved materials and defaults are unchanged.

Face Orientation shows mesh face direction. Front/back-face culling decides
whether the renderer draws the opposite side; a two-sided shader may draw both.
Painting a colour, seeing through an additive material, or viewing a material
from behind in Blender does not establish a native two-sided setting.

## What was checked without opening the game

The audit resolves each archived native material through its referenced parent
materials and shaders, across project namespaces rather than only Techno3.
`IsDoubleSided` must be explicitly present and consistent throughout the
resolved shader chain. Missing/conflicting references stay unknown. Preview-only
assets without an established binding also stay unknown. Adapted custom assets
use the archived `Techno3/Media/MaterialInstance/Static_<model>.Material.Gbx`
shader chain rather than the native shader that the adaptation replaced.

| Scope | One-sided shader state | Two-sided shader state | Unknown |
| --- | ---: | ---: | ---: |
| Complete source inventory | 769 | 60 | 343 |
| Current online materials | 769 | 60 | 44 |

The 299 additional unknown source entries are not in the current online library.
An earlier positive-tag audit did not resolve all non-Techno3 namespaces; its
missing positive tag must not be interpreted as proof of one-sided rendering.

Examples:

- `Stadium_GrassFence`: `Tech3 GrassFence_VDepLight.Shader.Gbx` explicitly permits both sides.
- `Boost2_TriggerFX`: `Tech3 Block TAddModCV.Shader.Gbx` has `IsDoubleSided=false`.
- Static TIAdd (including adapted flame materials): `Tech3 Block TAdd.Shader.Gbx` also has `IsDoubleSided=false`.

These flags describe archived shader raster state. Runtime render-pass overrides,
object-specific rendering, shader pixel rejection and duplicated reverse-facing
mesh triangles can still change what is actually visible. A load/export test
does not establish visibility. This audit does not claim a new ingame test.

## Preview behavior

- Use Material Preview or Eevee. The option sets only `Material.use_backface_culling`.
- Confirmed one-sided: hide back faces. Confirmed two-sided: allow both sides.
- Unknown: preserve the user's existing flag. Linked materials remain untouched;
  the explicit Make Editable Copy button can prepare the active slot.
- Newly applied materials are discovered automatically. Changing an asset's
  native link does not reuse its old rule for the new link.
- Disabling or unregistering restores original flags, including deliberate
  pre-existing user settings. Restoration metadata survives saving a working file.
- No mesh normals, faces, shader nodes, native links or exporter settings change.
  Solid mode's global culling and Cycles are outside this preview option.

Hover over the active material's Native sides status for the shader path and
limitations. The complete portable evidence, including parent-chain hashes,
is `materials_toolbox/data/material-sides.json`. `tools/audit_material_sides.py`
also writes a CSV with one entry per material.

## Validation

Real Blender tests cover one-sided, two-sided, unknown and read-only linked
materials, newly dropped materials, changed bindings, restoration and unregister.
An Eevee render of the same plane from behind becomes invisible under the
one-sided rule and visible again under the two-sided rule. This validates the
Blender preview mechanism; it does not validate game runtime behavior.

The Toolbox's original native panel layout remains the default. Repeated help
paragraphs have moved into the relevant button/property tooltips, including
action-specific vertex-paint and reset descriptions. Live status and errors
remain visible.
