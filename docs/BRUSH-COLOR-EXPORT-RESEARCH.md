# Standalone brush-colour export investigation

The GBX format can store named material constants, but the currently installed
Blendermania converter does not expose that route in its material config.
Toolbox palette selection therefore remains a masked Blender preview for
standalone items. Native placed-item color slots and supported TargetColor
materials retain their existing export routes.

A fresh conversion with the installed converter produced a linked sponsor
material with `TargetColor`, type `Real`, count 3, values `[0,1,0]`. Additional
`BaseColorTarget` and `ShaderConstants` JSON fields were ignored. The installed
Python `MaterialConfig` provides Color, link, physics, textures and UV animation
fields, but no general named-constant field.

An isolated GBX.NET prototype renamed the existing constant through typed
serialization, saved a separate item and read the name and values back. That
proves file-format feasibility only. It does not establish shader binding,
correct color space, mask behavior or whether the native ColorTable overrides
that value in the game. The prototype is not an addon export feature.

Native source parameters differ by material:

| Material | Native target parameter examples |
| --- | --- |
| RoadTech | `BaseColorTarget` |
| DecalPaintSponsor4x1D / DecalPlatform | `BaseColorTarget_sRGB` |
| RoadIce | `BaseColorTarget_Subsurface`, `BaseColorTarget_SubsurfaceDecal` |
| TrackWall | `BaseColorTarget_T`, `BaseColorTarget_PyPxz` |

A converter integration needs typed named constants, verified per-material
bindings for each layer, correct linear/sRGB encoding and explicit treatment
of native color-table selection. Then actual exported items need game checks
for these shader families. Simply changing Color or renaming TargetColor for
all materials is insufficient. The original format investigation did not launch the game. A subsequent runtime experiment loaded two maps and visibly exercised CustomIce color constants, but its first fixture lacked tangent/binormal streams for several native shaders. Brush-color overrides remain unproven. See [current export capabilities and test limits](MATERIAL-EXPORT-CAPABILITIES.md).

The evidence uses installed converter SHA256
`ba0ee18dfe4178806e586a829e0721ec930191a235a0e4e41c2fc38919c12ddc`,
a fresh conversion and a separate GBX.NET parse/typed serialization test.
