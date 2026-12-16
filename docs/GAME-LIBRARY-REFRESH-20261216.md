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

All 882 saved Blender material contracts were reopened and checked, including packed image decoding without external texture files. Unchanged neighbours in bundle 0016 match their previous contracts; 112 pre-existing bundles are reused byte-for-byte. All 20 World bundles are unchanged. Companion Toolbox updates from 0.4.40 in the same isolated Blender process with settings preserved. Native asset-library registration is checked in a disposable profile. No user Blender session, map or offline installation is modified.

These additions use existing supported shader adapters, but this release does **not** claim a new exact game-render comparison. Experimental shader support is not promoted without evidence. See `data/game-library-refresh-20261216.json` for material paths and readback results.

## Updating

Update the library extension to 1.0.22 and Toolbox to 0.4.41. Run Refresh Remote Listing, download and append fresh assets. Download the current MaterialLib separately if your converter uses a local copy. Existing scene materials retain their prior nodes. Check the first line of MaterialLib to confirm version 1.0.22.

## Additional native image refresh

The final release also refreshes 25 substantial image variants across fifteen existing materials. This includes source RGB, roughness, normals, masks and alpha: GreenCoast Cliff, Cliff2, Cliff3 and Cliff4; the four Sponsor4x1A decals; DecoHill2, PlatformIce DecoHill2 and PlatformDirt DecoHill2; CustomPlastic; WarpScreen155 and the two Stadium Ad155Screen variants. Export links, physics and the existing shader adapters are preserved. The new sponsor mask carries current Trackmania artwork. See the visual review for all fifteen before/after comparisons.

The bounded image audit hashes 1,062 current native image files and compares 1,017 historical DDS variants across 984 basenames. 959 variants match native bytes directly. 25 substantial image variants are refreshed. WarpRace155 is a renamed but byte-identical WarpRace155B source; the inactive WarpRace16x9C preview alias is retained. Of 31 other compatible preview encodings, 19 decode identically at full resolution and 12 differ only sparsely, by at most 9/255 per channel. They are retained rather than claiming every packed DDS is byte-identical. Full-resolution results and source hashes are in the JSON evidence file.

The final count remains **882 materials + 20 Worlds**. There are nine additions and twenty updated existing materials (five projection updates + fifteen texture updates). Offline distributions and existing scene copies remain untouched.

## Public release verification

The production listing contains 902 assets (882 materials + 20 Worlds). Every staged public site file and release payload was hash-checked. The extension was installed from the public repository in a disposable Blender profile; all 29 changed/new materials were downloaded and appended, and sampled Worlds were applied. The public Toolbox updater successfully moved 0.4.40 to 0.4.41 in the same process with settings preserved. The public MaterialLib version header and SHA256 sidecar were checked against the staged bytes.
