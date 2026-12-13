# Badge legend

The small symbols on saved material thumbnails identify features.
[View material and HDRI examples on the installation page](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/#badges-heading).

| Badge | Search filter | Meaning |
| --- | --- | --- |
| Foliage / sprites | **Foliage** | Vegetation or sprite-growth layers. |
| Water | **Water** | Water material family. |
| Parallax / depth | **Parallax** | Depth layers shift with the viewing angle. |
| Cloth / flag | **Flag** | Cloth or flag feature; some assets are preview only. This preview-only flag asset is absent from the online library. |
| Animation | **Animation** | Animated UVs, image atlas or time-driven material. |
| Moving-group flipbook | **Moving-group flipbook** | The light/screen image supports a configured moving-group texture animation. |
| World projection | **World projection** | Some texture layers follow world position or surface direction. |
| Invisible / collision | **Invisible collision** | Invisible or collision-related material family; physics is listed separately. |
| Ingame colorpicker | **Game colorpicker** | The game colorpicker colors the material's authored regions. |
| Vertex paint | **Vertex paint** | Mesh color attributes control alpha, RGB or a technical channel. |
| HDRI World / mood | **HDRI World Mood** | Scene lighting and background presets. |

A feature badge is an identification aid, not a guarantee that Blender and the game render the effect identically or that every gameplay behaviour has been confirmed.

**Preview only** means export behaviour is unconfirmed, conditional or unsupported. **No static texture** means the material has no single standalone texture image. **Collision only** identifies a collision-focused surface. These labels describe the asset's role; they are not additional visual effects.

The repository's README badges show edition material counts and the Blender authoring version.

The local [A/B/C thumbnail styles](THUMBNAIL-STYLES.md) retain all existing badge symbols. In the latest local source, ordinary and CustomMod tiles retain source image/frame proportions. They use flat layered color/emission, with composed previews for emissive sign/light families. Vegetation retains tiles with representative source sprites standing on top, and non-Mod Custom materials use spheres with enlarged detail. Animation-state footers identify the selected final frame or clock digit time step. Published ZIPs may contain an earlier thumbnail revision; see THUMBNAIL-STYLES.md. Preview vegetation identifies the source family; it does not imply generated vegetation on your object or prove runtime compatibility.


Search in the Asset Browser with the filter shown above. Filters apply within the selected library and catalog. Vertex paint also supports **Vertex paint Alpha** and **Vertex paint RGB**. Alpha and RGB affect authored layers or regions differently per material; the palette badge does not promise the same layer-reveal effect everywhere.

Material tooltips always show **Physics**, **HasBasematerial: Yes/No** and **HasLightMap: Yes/No**. The UV fields follow the effective export declarations, including projected materials with Lightmap at slot 0. Optional lines appear only when applicable: **Decal: Yes**, an assigned **Gameplay** ID, supported features and relevant mapping/animation instructions. There is no `Gameplay: None` or `Decal: No` line.

Additional search tags (without new thumbnail badges): **Illuminated** identifies documented additive/emissive layers, including TriggerFX, positive custom TIAdd emission and audited nonblack light/screen layers. It describes an emissive surface, not a separate scene light. **Two-sided** identifies explicit native double-sided shader settings; Blender's default backface setting is not used as evidence. Chraz's report of two-sided TriggerFX remains unresolved: the archived shader flag is false, so that family receives no Two-sided tag until runtime or additional native evidence confirms it. The portable evidence and UV declarations are in [material-feature-tags.json](../data/material-feature-tags.json).

The library contains 15 materials with assigned Gameplay IDs, including Turbo, Turbo2, FreeWheeling and Bumper. These IDs remain visible; no new runtime gameplay test is implied. Investigation records remain in the detailed documentation. Refresh the online listing and re-download fresh assets for updated saved metadata. Existing scene copies and offline ZIPs are not replaced.
