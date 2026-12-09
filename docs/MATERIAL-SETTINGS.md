# Material Settings - version 0.4.21

Open **3D Viewport > N > TM Materials Toolbox > Material Settings**. Enable
Blendermania for export controls. Version 0.4.21 is published on the
[installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/).

## Color controls

Map-item colour selection belongs to Blendermania map placement and is omitted from this material panel. The material palette remains a masked Blender preview; it does not create a standalone item colour override.

**Brush palette â€” Blender preview** uses audited palettes for all 86 brush-badge
materials. All 13 native map palette names (Classic, Stunt, Red, Orange, Yellow,
Lime, Green, Cyan, Blue, Purple, Pink, White, Black) and their colorblind variants
are included. The **Color Palettes** overview follows the game layout: three columns of
named cards, each with five clickable colour swatches. Classic, Stunt, Red,
Orange, Yellow, Lime, Green, Cyan, Blue, Purple, Pink and White match the shown
game overview; Black is also available from the native data. Use **Expand**
for a separate, persistent Blender window and **Colorblind** for the alternate
native palettes. Clicking outside that window keeps it open. Drag its edges
to resize it; use **Swatch size** to scale the buttons and **Columns** to choose
one to six card columns. Close it using the window close button. Expand reuses
an already open palette window rather than creating duplicates.
First click a palette card to choose the one palette for the whole scene. Only its five colour swatches are enabled. Scene applies one colour to all compatible materials; Selected and Collection allow different colour slots within that same palette. Clicking a different palette card updates existing coloured scene materials while preserving their slots, regardless of the current application scope. If a material cannot switch, the complete switch is cancelled and the existing previews are retained. The choice persists when saving and reopening the scene. The overview
uses native Default-table display colours, while the actual shader still
resolves the slot through its material-specific table and mask. These RGB
values can differ, just as multiple material tables can share a native slot. Preview is
connected for all 86 materials. Version 0.3.5 audits their actual active shader
paths, including modern projected groups, legacy colour chains, ice internal
layers, self-illumination and Vista sponsor decals. The native mask-alpha /
chroma-grey reconstruction replaces the old HSV chain. Palette colour is
applied inside the appropriate layer; diffuse/decal opacity, logo red-channel
coverage, projection, roughness and normals keep their existing roles.

Every material was rendered on a UV plane and angled cube using Classic slots
2/3 and Stunt slot 2. All three opacity passes match exactly. 85 materials
respond to those palettes. **CanopyGlass has zero native mask alpha** and does
not visibly recolour; the tool does not invent an unmasked tint. Identical
native table entries can also make two slots look the same. One conflicting
Canopy table slot remains refused rather than guessed.

**Restore Original Preview** restores all affected node-output and group-input values, including
after saving/reopening or disabling the add-on. Existing previews from older
development versions retain their original restore values. After updating, select the scene palette and click a swatch again to repair an existing scene copy. The Toolbox update button supports updating without restarting Blender.

See the [all-86 audit](BRUSH-MASK-AUDIT.md) and
[rendered examples](images/brush-mask-examples.png). Synthetic render checks
also exercise mask alpha 0, .25, .5 and 1. This is source-based Blender preview
verification, not a new game test or standalone brush-colour export support.

The source material tables explicitly define Classic/Stunt; SportDecals also
defines all other palettes. For missing named palettes the preview uses the
corresponding row of the native Default.ColorTable. The UI identifies this
fallback. Its runtime selection for each missing table entry still needs game
validation; colors are sourced from native data, not sampled from screenshots.

Clicking a swatch also sets the native item color on the active object when it
is a placed map-item object. For other meshes it changes the masked preview
only. Choose the matching palette in the target map's editor. The Toolbox does
not yet write the map-wide palette selection from this dropdown.

### Map palette versus material and item color

The native map stores its palette in CGameCtnChallenge chunk `0x0304306C`.
A placed anchored item separately stores its color slot. The palette is shared
across the map, and the item slot applies to the placed item as a whole.
These are not independent per-material palette settings in a standalone Item.
Do not interpret choosing Red/slot 2 on one material and Blue/slot 4 on another
as two native map palettes that standalone export can preserve.

A separate file-level test created a map copy with native Green palette, ran
Blendermania's actual map-placement converter with a Green-slot item, then
independently read both palette and item color back with GBX.NET. Both survived.
This confirms the existing map-export route retains the palette already in the
target map. It does not add automatic map-palette writing to the Toolbox, solve
standalone material overrides or establish runtime mask/fallback correctness.

Slot names describe editor choices, not arbitrary RGB colors. For example,
`DecalPaintSponsor4x1D` uses the SportDecals palette: its classic Green, Blue and
Red slots all target `#F9F9F9`. The panel displays the actual target RGB. Selecting
Green cannot promise green for every brush material. The table's fourth byte is
not used as Blender opacity.

**Material color â€” native TargetColor** offers a live color picker for the
16 native link families explicitly supported by Blendermania, including
`CustomIce`. Select a mesh and its material slot, then choose **Color** in the
Toolbox. The surface updates immediately; there is no Apply step. Editing enables
**Export color override** and writes the material's existing `cus_color`,
`surfaceColor` and viewport color. Blendermania reads that same `cus_color` node
for standalone item export; the converter writes the native TargetColor.
The Toolbox connects the modern PyPxz Hue preview's existing target input to
this node; older assets had retained the editable color only on an obsolete
shader branch. Existing masks, texture projection, normal and roughness wiring
are retained. CustomGlass keeps its distinct complementary-transmittance rule.

The picker belongs to the material rather than the scene: switching material
slots shows each material's own value. Changes made to the source color node by
Blendermania also appear in the Toolbox. Export color override can be disabled
without losing the chosen Blender preview color. Copy a shared material first
if only one object's material should change. Color edits persist through saving,
reopening and disabling the Toolbox.

For a library-linked material, the native custom-material live color picker
automatically creates a local material copy in the active slot before editing.
Brush palette previews instead use the shared Scene/Collection/Selected workflow
described below, including all compatible slots in that scope. **Make Local Material Copy** also performs this
step explicitly. Native asset ID, material link, export settings and textures
are retained. An object-linked slot isolates the assignment, including when
other objects share the same mesh. The source library is never modified.
Further edits reuse that local copy. Objects that are themselves linked and
read-only must be made editable first. Shared materials that are already local
retain Blender's ordinary shared editing behavior.

### Fixed brush color per standalone material: not supported yet

Brush materials use parameters such as `BaseColorTarget`,
`BaseColorTarget_sRGB`, or multiple target/mask parameters. The current
converter's generic material Color writes **TargetColor** instead. A real
standalone item export with a green Color and a brush link confirmed precisely
that mismatch in its GBX. Writing the color property is therefore insufficient.

A proper implementation requires a converter/config extension for typed named
shader constants, exact per-target bindings and color-space handling, followed
by game tests for each shader family. Native ColorTable precedence must also be
checked. The Toolbox does not patch GBX byte strings or present preview tint as
working standalone export. The actual game was not launched for these checks.

## Other controls

The Toolbox omits the native material override block, linked shader projection/speed notice, native terrain vegetation notice, and Tree Leaf Settings panel. Existing Blendermania settings and saved values are preserved.

| Setting | Toolbox control | What export currently supports |
| --- | --- | --- |
| Terrain grass/sprite amount and location | Existing Foliage Preview | Preview geometry only; native linked terrain shader density/placement has no current item-config override. |
| Brush overlay | Editor palette and masked preview above | Native whole-item palette through map placement. Fixed standalone per-material brush override remains unsupported. |
| Custom linked color | Material color | TargetColor for supported links, including the Custom material families. |
| Texture repetition on a UV-mapped mesh | Live UV repeat multiplier / Restore Original UVs | Edits BaseMaterial UVs on faces using the active material slot. Preserves LightMap and other objects sharing the original mesh. The live multiplier is absolute relative to saved originals; Restore Original UVs works after reopening a saved project. |
| World-projected texture scale | No export control | Mesh UV edits do not change native world projection; no generic linked-shader scale override in the current converter config. |
| Custom texture animation | Custom texture animation (Export) | Up to two supported custom shader animation layers: period, input source, scroll speed or flipbook grid/count. Add/remove animations in the Toolbox. Gameplay-driven input is not necessarily elapsed time. |
| Native linked animation speed | Material Animation Preview | Shared clock and simulation are Blender previews; native shader/gameplay speed has no current generic export override. |
| Custom surface physics / gameplay | Custom material surface | Existing Blendermania physics and gameplay fields; actual behavior depends on the native material/game. |
| Custom texture addressing / emission | Custom material controls | Wrap/clamp addressing and self-illumination scale where supported. Addressing is not texture repetition scale. |

Animation controls apply only to Blendermania **CUSTOMMATERIAL** assets whose
shader model supports UV animation. Changing a native linked preview clock does
not create those custom material fields or alter the game shader.

## Validation and boundaries

Headless Blender 5.3 with Blendermania 4.4.12 checked all 86 palette records,
three palettes and five slots; 51 apply/restore routes, 35 refusals, and one
ambiguous table/slot refusal. Export configuration checks cover supported
TargetColor, rejection of the brush TargetColor shortcut, active-face UV edits,
shared-mesh isolation, LightMap preservation and two custom UV animations.
Save/reopen/restoration is checked.

An actual Blendermania map-placement conversion on an isolated map copy wrote
a placed item's native Green color, independently read back with GBX.NET. A
standalone item conversion independently showed the TargetColor mismatch above.
These are file/export checks, not game rendering verification. Existing library
files, asset IDs, icons and library registration are not rebuilt by these tools.

Version 0.3.1 additionally tests direct live property edits for all 16 supported
asset materials, separate values per material, bidirectional node reading and
linear/display RGB conversion (display `#0099EE`). A real item export uses the
exporter's generated material configurations. Green and blue CustomIce renders
check the connected surface, and save/reopen/disable checks retain the color.
Independent GBX.NET inspection confirmed CustomIce's display `#0099EE` exports
as the same linear RGB used by the Blender color node, alongside a separate red
CustomConcrete material. Matching parameter values do not imply identical
lighting or pixel rendering between Blender and Trackmania.


## Live UV repeat and restore (0.4.7)

Changing UV repeat multiplier immediately edits BaseMaterial UVs on faces using
the active slot of every selected editable mesh. Values are absolute relative
to the original UVs: changing 2 to 3 gives 3x repetition, not 6x. The control
shows the active mesh/slot's multiplier. Other slots retain their own factors.
Restore Original UVs restores the active slots of the selected meshes and
returns their multiplier to 1. Originals are stored with the mesh, so restore
also works after saving/reopening. Shared meshes are copied before editing;
unselected objects and LightMap UVs remain unchanged. The existing exporter
receives the edited BaseMaterial coordinates, verified by actual FBX readback.

Restore before changing topology or assigning faces to other materials. A
changed face layout is refused instead of restoring to incorrect UV loops.
UV-mapped viewport textures respond live; world-projected textures do not use
these coordinates. This does not introduce a world-projection scale override.

See [brush-colour export investigation](BRUSH-COLOR-EXPORT-RESEARCH.md) for the
fresh converter test and typed named-constant GBX prototype. File-format
feasibility is confirmed; runtime standalone brush-colour export is not.


## Palette scope and shared materials (0.4.9)

Apply to Scene by default, Collection including children, or Selected. All compatible material slots are included. The Toolbox automatically shares editable copies of linked source materials. Repeated color changes reuse the copies; newly assigned source materials join the shared copies on the next palette selection. The linked library itself remains read-only. Changes outside a smaller selected scope are isolated.

Material Cleanup > Consolidate Duplicate Materials reuses equivalent datablocks in that scope by comparing native identity, shader graph, current colors and export settings. Numeric suffixes alone do not qualify. Equivalent numbered copies are assigned to the canonical original, including copies that hold a Toolbox colour preview or other internal metadata, even when it is outside the selection. Unused numbered copies involved in the cleanup are removed, including hidden mesh-slot references. Different colours, settings and animated materials stay separate; copies still used outside the scope and unrelated orphan datablocks are retained. Undo restores the operation.
