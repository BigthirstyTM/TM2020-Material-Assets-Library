# Material Settings — development version 0.3.0

Open **3D Viewport > N > Materials Toolbox > Material Settings**. Enable
Blendermania for export controls. This development build adds authoring tools;
the public installation page still offers version 0.2.1.

## Color: three different operations

**Editor Color — placed map items** sets Blendermania's native
`tm_map_object_difficultycolor` on selected map-item objects that have an item
path. Choose Default, White, Green, Blue, Red or Black and press **Set Selected
Map Item Colors**. Use Blendermania's map-placement export. This is the native
editor palette index of the whole placed item. It is not stored by standalone
item export, and it cannot give two materials on the same item independent
palette slots. Default removes the palette override; White selects slot zero.

**Brush palette — Blender preview** uses audited palettes for all 86 brush-badge
materials. Classic, colorblind and stunt tables are included. Preview is
available on 51 materials with existing connected color adapters; 35 are left
unchanged because a masked adapter is missing. The tool modifies those adapters,
preserving the existing mask wiring, and inserts no full-surface tint. This is
not a new validation of the masks against the game. Default restores the original
preview, also after saving/reopening. Disabling the add-on restores previews.
If multiple native tables disagree for a slot, the operation is refused.

Slot names describe editor choices, not arbitrary RGB colors. For example,
`DecalPaintSponsor4x1D` uses the SportDecals palette: its classic Green, Blue and
Red slots all target `#F9F9F9`. The panel displays the actual target RGB. Selecting
Green cannot promise green for every brush material. The table's fourth byte is
not used as Blender opacity.

**Material color — native TargetColor** offers a free color picker only for
the 16 native link families explicitly supported by Blendermania. Press **Apply
Export Material Color**. It sets the existing `cus_color` node and `useColor`;
the actual exporter serializes Color and the converter writes TargetColor.
Disable Use Color in Blendermania to remove that material override. Copy a shared
material first if only one object's material should change.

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

| Setting | Toolbox control | What export currently supports |
| --- | --- | --- |
| Terrain grass/sprite amount and location | Existing Foliage Preview | Preview geometry only; native linked terrain shader density/placement has no current item-config override. |
| Falling tree leaves | Tree Leaf Settings (Export) | Native Tree Model leaf count per second, size, emission positions/radius/cone; also tree size variation and random rotation. Requires a correctly configured Tree Model and leaf textures in Blendermania. This is separate from terrain grass. |
| Brush overlay | Editor palette and masked preview above | Native whole-item palette through map placement. Fixed standalone per-material brush override remains unsupported. |
| Custom linked color | Material color | TargetColor for supported links, including the Custom material families. |
| Texture repetition on a UV-mapped mesh | UV repeat multiplier / Scale Exported UVs | Edits BaseMaterial UVs on faces using the active material slot. Preserves LightMap and other objects sharing the original mesh. This is a multiplicative UV edit, not a persistent shader scale slider. |
| World-projected texture scale | Informational limitation | Mesh UV edits do not change native world projection; no generic linked-shader scale override in the current converter config. |
| Custom texture animation | Custom texture animation (Export) | Up to two supported custom shader animation layers: period, input source, scroll speed or flipbook grid/count. Add/remove animations in the Toolbox. Gameplay-driven input is not necessarily elapsed time. |
| Native linked animation speed | Material Animation Preview | Shared clock and simulation are Blender previews; native shader/gameplay speed has no current generic export override. |
| Surface physics / gameplay | Native material overrides or Custom material surface | Existing Blendermania physics and gameplay fields; actual behavior depends on the native material/game. |
| Custom texture addressing / emission | Custom material controls | Wrap/clamp addressing and self-illumination scale where supported. Addressing is not texture repetition scale. |

Leaf positions are relative to the Tree Model. The panel writes Blendermania's
existing fields, not a separate preset that export could overlook. It does not
create the tree's required textures or other assets.

Animation controls apply only to Blendermania **CUSTOMMATERIAL** assets whose
shader model supports UV animation. Changing a native linked preview clock does
not create those custom material fields or alter the game shader.

## Validation and boundaries

Headless Blender 5.3 with Blendermania 4.4.12 checked all 86 palette records,
three palettes and five slots; 51 apply/restore routes, 35 refusals, and one
ambiguous table/slot refusal. Export configuration checks cover supported
TargetColor, rejection of the brush TargetColor shortcut, active-face UV edits,
shared-mesh isolation, LightMap preservation, two custom UV animations, and
native Tree Model leaf emission. Save/reopen/restoration is checked.

An actual Blendermania map-placement conversion on an isolated map copy wrote
a placed item's native Green color, independently read back with GBX.NET. A
standalone item conversion independently showed the TargetColor mismatch above.
These are file/export checks, not game rendering verification. Existing library
files, asset IDs, icons and library registration are not rebuilt by these tools.
