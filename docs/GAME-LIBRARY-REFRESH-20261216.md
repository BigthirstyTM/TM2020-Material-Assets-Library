# Materials Library 1.0.22 — 16 December 2026

Online release: **882 materials + 20 Worlds**, 123 bundles. Companion Toolbox: **0.4.41**. Offline distributions are unchanged.

[Visual review, including every new material and five before/after comparisons](https://bigthirstytm.github.io/TM2020-Material-Assets-Library/updates/1.0.22/).

## Added native assets

| Material | Native physics | Vertex Alpha |
|---|---|---|
| BlueBay RoadVistaToDeco | Grass | Yes |
| GreenCoast CliffEndsPxz | Rock | No |
| GreenCoast GrassHill | Rock | No |
| GreenCoast RoadVistaToDeco | Grass | Yes |
| RedIsland RoadVistaToDeco | Sand | Yes |
| RoadVista | Tarmac | Yes |
| RoadVistaToDeco | Dirt | Yes |
| TrackWallNoSkin | Wood | Yes |
| WhiteShore RoadVistaToDeco | Snow | Yes |

## Updated previews and export definitions

Five existing GreenCoast materials use the current terrain-array transforms and slope blending: Grass, TransitionForestToGrass, CliffTransition2ToGrass, LakeShoreToGrass and CliffTransitionToGrass. GrassHill uses the current 40-metre layer dimensions (previously 50); Grass retains 48 metres and its 40.32-degree rotation. BitmapArray-backed textures are resolved using the named selector, never an arbitrary first layer. Lake routing was checked; no unverified visible Lake change is claimed.

`data/MaterialLib-online.txt` is the authoritative versioned online file. It starts with:

```text
# MaterialLib Version 1.0.22, last updated on 16. December 2026
```

Seven added materials declare BaseMaterial 0, Lightmap 1 and Color0. GrassHill and CliffEndsPxz are fully projected and declare Lightmap 0. RoadVista uses Tarmac physics, numeric ID 79: the existing converter calls this enum member Free3. Native paths, shader options, mapping, Alpha and sidedness records are included in Toolbox 0.4.41. Active static custom adaptations are validated against their real Static_* material model, separately from native MaterialLib aliases.

## Verification and limits

All 13 current archives were indexed (73,364 entries); 2,740 descriptors were decoded without parse errors. Hashing is bounded by UncompressedSize. Nine added assets pass actual Blendermania conversion and full GBX.NET readback for native links and numeric physics. Seven Alpha outputs contain two UV sets and Color0. The two projected outputs contain zero UV streams after conversion; their shaders generate projection coordinates, and their input MaterialLib declares Lightmap at 0. The version header is accepted by the real converter.

All 882 saved Blender material contracts were reopened and checked, including packed image decoding without external texture files. Unchanged neighbours in bundle 0016 match their previous contracts; 121 pre-existing bundles are reused byte-for-byte. All 20 World bundles are unchanged. Companion Toolbox updates from 0.4.40 in the same isolated Blender process with settings preserved. Native asset-library registration is checked in a disposable profile. No user Blender session, map or offline installation is modified.

These additions use existing supported shader adapters, but this release does **not** claim a new exact game-render comparison. Experimental shader support is not promoted without evidence. See `data/game-library-refresh-20261216.json` for material paths and readback results.

## Updating

Update the library extension to 1.0.22 and Toolbox to 0.4.41. Run Refresh Remote Listing, download and append fresh assets. Download the current MaterialLib separately if your converter uses a local copy. Existing scene materials retain their prior nodes. Check the first line of MaterialLib to confirm version 1.0.22.
