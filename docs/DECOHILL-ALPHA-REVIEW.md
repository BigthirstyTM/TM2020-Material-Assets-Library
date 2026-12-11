# DecoHill: native masks and vertex alpha

Remote Materials Library **1.0.11** and Materials Toolbox **0.4.28**.
Offline editions remain unchanged.

## What caused the mismatch

The native vista material combines projected terrain from its own environment
with a mesh-UV decoration layer. A Stadium texture reference in that decoration
layer is intentional: it does not select the projected grass.

An exact comparison of all 142 image-slot uses across the fourteen Hill/Hill2
materials found 44 unique images. Three library DDS files differed from the
installed game. Their library copies used DXT1 and decoded with alpha always 1;
the native DXT5 copies contain the grass/wood/stripe opacity mask:

- `Stadium/DecoHill2_D.dds`
- `Stadium/DecoHillDirt2_D.dds`
- `Stadium/DecoHillIce2_D.dds`

That opaque decoration covered the vista terrain and made the preview look like
Stadium grass. Seven Hill2 materials now use isolated copies of the exact native
DDS files; unrelated users of the older image blocks are unchanged.

| Family | Projected layer | UV decoration opacity |
| --- | --- | --- |
| BlueBay, GreenCoast, RedIsland, WhiteShore DecoHill2 | Vista-specific terrain | Native masked Stadium DecoHill2 texture |
| Stadium, PlatformDirt, PlatformIce DecoHill2 | Respective native terrain | Corresponding native masked Hill2 texture |
| All seven DecoHill variants without `2` | Respective native terrain | Native diffuse texture is opaque; no cutout was invented |

## How alpha actually works

Compiled shader instructions sample T texture alpha and multiply it by COLOR0.w:

`result = mix(projected terrain, UV decoration, texture alpha * vertex alpha)`

| Stored Color alpha | Result |
| --- | --- |
| No Color attribute | Native default 1; decoration follows its texture mask |
| 0 | Projected terrain; UV decoration disappears |
| 0.5 | Half decoration strength, still weighted by texture alpha |
| 1 | Full native texture-mask strength |

There is no inversion. Four real Blendermania V2 item exports and GBX readback
confirmed missing/zero/half/one alpha values of FF/00/7F/FF. A brush described as
"100% alpha painted" may mean painted transparency; inspect the stored numeric
alpha rather than inferring its direction from the brush wording.

The old preview also ignored painted Color alpha by default. The new automatic
mode reads it and distinguishes a missing attribute from deliberately painted
zero. Toolbox only records attribute presence in a preview object property;
it does not modify colour values, geometry, material export links or MaterialLib.

## Update and test

1. Update Materials Toolbox to 0.4.28 and the remote library to 1.0.11.
2. Refresh the remote listing and download updated assets. Append fresh material
   copies: existing materials in a scene retain their old node graphs.
3. Keep authored `BaseMaterial` UVs and `LightMap`. Create three matching fixtures:
   a horizontal plane, cube and vertical plane, using a vista DecoHill2 material.
4. Compare missing Color, stored alpha 0, 0.5 and 1. Use an active colour attribute
   named exactly `Color`; Float Color / Face Corner is the recommended export form.
5. At zero, the projected vista surface should remain and the wood/stripes should
   disappear. At one or with no Color, native masked decoration should appear.
6. Repeat for all four vistas and their DecoHill variants without `2`. Those
   opaque native textures legitimately differ from Hill2.

`Deco native layer controls` defaults to **Automatic vertex alpha** enabled.
Disable it to use the existing manual Use painted vertex alpha / Fallback alpha
controls. Automatic detection requires the enabled Toolbox extension.

## Verification and limits

The repair preserves asset IDs, catalogue assignments, export properties and
unrelated material graphs. Fourteen thumbnails were regenerated with existing
badge pixels preserved. Numeric layer-weight renders test shared materials on
objects with missing/zero/half/one alpha; both Cycles and Eevee are exercised.

These checks establish native inputs and blending semantics, not a complete
in-game visual match. Lighting, projected normal bases, angular interpolation
and runtime terrain overrides remain preview approximations. Testers should
repeat the supplied in-game comparison after updating.

Portable image hashes and the reviewed target list are recorded in
`tools/data/decohill-alpha-review.json`. Native shader binaries are not included.

![Reviewed vista thumbnails and alpha rules](images/decohill-alpha-review.png)

## Surface fixture renders

Eight additional full-material Cycles renders compare the old and corrected library on a flat plane, cube and vertical plane for all four vistas. Every image has missing Color on its left set and stored Color alpha 0 on its right set, with matching camera, UVs and lighting. These illustrate the preview correction; they are not in-game captures.

![Before and after on three mesh orientations](images/decohill-alpha-fixtures.png)

## Vertex Alpha editing panel

Toolbox 0.4.29 adds [material-scoped fills and native viewport painting](VERTEX-ALPHA-TOOLS.md). It edits the real mesh Color alpha used by these previews and by export. The remote material library remains 1.0.11.
