# Changelog

## TM Materials Toolbox 0.4.26

- Add 13 native datasets embedded in transition textures, including their sprite models and atlases.
- Add an opt-in Experimental transition placements preview; authored UV placements are shown without an additional guessed alpha cutoff. Game filtering and combination with base foliage remain unverified.
- Prefer current known material routes over stale saved asset properties. Disable the unverified GreenCoast TrackWallInWorld grass route.
- Keep existing default mask rules and transforms pending further engine evidence. No export or runtime RandomInstances override.


## TM Materials Toolbox 0.4.13

- Round the title banner upper corners, use opaque dark grey, join its lower edge to Updates and restore the screwdriver/wrench logo in color.
- Use matching blue car, stopwatch, painter palette, UV grid and mesh-export icons for Gameplay States, Playback, Color Palettes, UV Coordinates and Mesh Export.

## TM Materials Toolbox 0.4.12

- Add an opaque dark title banner with colored logo, larger uppercase name and a single version number. It scrolls with the sidebar without changing the global Blender theme.
- Use bold panel/section titles and matching colored tool icons instead of dots.
- Remove the redundant Viewport Preview labels and entire Active Material information block.

## TM Materials Toolbox 0.4.11

- Rename the addon and sidebar to TM Materials Toolbox, preserving its extension ID and update repository.
- Replace the expanded title block with a compact native box, bold Markdown title and one version number. Remove the repeated Updates version.
- Use Blender 5.3 Markdown for preview/export badges and selected short explanations. Dynamic material names and controls remain plain text. Global theme settings are unchanged.

## Materials Library 1.0.9, Studio Lights 1.1.0 and Materials Toolbox 0.4.9 ? 2026-12-03

- Reconstruct direct sun/moon lighting for all 20 moods from measurements in the running game, retaining the native ambient panoramas. Actual Blender scene comparisons and fidelity limits are included on the Studio Lights installation page.
- Remote Library 1.0.9 updates only the 20 World bundles; all 102 material bundles retain their exact bytes. Refresh Remote Listing and download updated Worlds. Already appended Worlds require fresh copies.
- Studio Lights updates replace older installed EXRs automatically; isolated public installation, restart, repair and unchanged material-library preferences were verified.
- Palette previews now apply to the entire Scene by default, or to a Collection/Selected scope, using every compatible material slot and its own native mask.
- Linked materials automatically share reusable editable copies. Repeated palette edits and newly assigned equivalent assets reuse those copies.
- Material Cleanup consolidates equivalent duplicate materials while preserving differing/animated materials. Scoped operations support Undo.
- Refresh the Toolbox layout with a title/version, clearer labelled sections and collapsed Foliage/Animation panels. Offline editions remain deferred.

## 2026.11.23-native-inputs-1

- Move 15 conditional ColorBlindness variants and six unsupported Warp originals to Complete / Preview only. Materials Only now contains 826 materials; Complete retains 1,119, including 293 Preview only.
- Correct native UV and vertex-colour declarations while retaining UV inputs for mixed shaders.
- Add source-textured vertex-alpha transition layers to 14 materials, with an editable English example.
- Include source-resource catalogue cleanup and omit empty categories per edition. Existing effect badges remain; no customization letter badges are included.

## 1.0.0 asset refresh — 2026-11-17

- Added adjustable animated previews to the five ordinary water materials, following the two-layer UV motion recovered from compiled game shaders.
- Smoothed height-texture sampling with cubic interpolation and wider bump filtering, removing the visible texel facets in close-up reflections.
- Added an editable water example and English controls/provenance notes to both editions.
- Preserved native export bindings, material counts, asset icons and catalogue identities.

The existing release tags and two-ZIP layout are retained for this owner-requested refresh. Updated assets have new checksums. Previously installed libraries and already appended material copies must be replaced to receive the update.

## 1.0.0 — 2026-11-16

First standalone GitHub release, based on the V9 material library.

- **Materials Only:** 847 native-linked materials.
- **Complete Library:** 1,119 materials, including 272 Preview only assets.
- Both editions include 20 HDRI Worlds and 42 shader node-group assets.
- Relative texture paths, complete dependency packages and a Windows installer.
- English installation and usage guides, a short badge legend and an offline searchable catalogue.
- Preview assets organised under **Trackmania2020 → 08 Preview only**.
- An editable three-material example scene.

Vegetation remains preview only. ColorBlindness variants use the game's accessibility setting. Native links do not imply universal runtime compatibility.
