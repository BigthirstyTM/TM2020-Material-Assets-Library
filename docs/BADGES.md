# Badge legend

The small symbols on saved material thumbnails identify features.
[View material and HDRI examples on the installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/#badges-heading).

| Badge | Meaning |
| --- | --- |
| Green foliage / grass | Foliage or sprite-growth family. Some entries are preview references only. |
| Blue waves | Water material family. |
| Purple layered rectangles | Screen depth or parallax. |
| Orange/red flag | Cloth or flag feature. |
| Amber play symbol | Animation, animated UVs or an image atlas. |
| Pink filmstrip | Verified native moving-group flipbook capability on the light/screen image. Requires a configured moving-group texture animation; does not imply automatic playback. Search **Moving-group flipbook**. [Scope and exclusions](PERFORMANCE-AND-FLIPBOOKS.md). |
| Teal grid / arrow | World-projected material or projection adapter. |
| Blue arrow / dashed wall | Invisible in game, with collision information recorded in the item files. |
| Red paintbrush | Native ingame colorpicker palette binding. Only authored regions may change. See [all 86 materials and source evidence](COLORPICKER-MATERIALS.md). |
| Purple painter palette | Mesh vertex paint (alpha, RGB or a documented technical channel). Search **Vertex paint**. See [per-material channels and preview support](VERTEX-PAINT-MATERIALS.md). |
| Gold World mood | HDRI World asset and its lighting mood. |

A feature badge is an identification aid, not a guarantee that Blender and the game render the effect identically or that every gameplay behaviour has been confirmed.

**Preview only** means export behaviour is unconfirmed, conditional or unsupported. **No static texture** means the material has no single standalone texture image. **Collision only** identifies a collision-focused surface. These labels describe the asset's role; they are not additional visual effects.

The repository's README badges show edition material counts and the Blender authoring version.

The local [A/B/C thumbnail styles](THUMBNAIL-STYLES.md) retain all existing badge symbols. In the latest local source, ordinary and CustomMod tiles retain source image/frame proportions. They use flat layered color/emission, with composed previews for emissive sign/light families. Vegetation retains tiles with representative source sprites standing on top, and non-Mod Custom materials use spheres with enlarged detail. Animation-state footers identify the selected final frame or clock digit time step. Published ZIPs may contain an earlier thumbnail revision; see THUMBNAIL-STYLES.md. Preview vegetation identifies the source family; it does not imply generated vegetation on your object or prove runtime compatibility.
