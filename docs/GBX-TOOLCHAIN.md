# Native game source toolchain

The current research toolchain is GBX.NET CLI **0.3.0**, GBX.NET/Builders **2.5.3**, GBX.NET.PAK **2.4.7**, LZO **2.1.7**, ZLib **1.1.4**, running on .NET **11.0.1**. `tools/gbx-toolchain-lock.json` pins the upstream commit and NuGet package SHA256. This is developer tooling, not a Blender add-on dependency.

Use the NuGet distribution from the lock file and a .NET 11 runtime. The entry point is `tools/net11.0/any/gbx.dll`. The old net10.0 CLI is retained separately for reproducing historical research; do not replace its DLLs with newer ones.

```powershell
& $dotnet $cli --version
& $dotnet $cli script tools/index_current_paks.csx $packs $output
& $dotnet $cli script tools/refresh_native_resources.csx $packs "$output/native-resources"
& $dotnet $cli pack extract "$packs/GreenCoast.pak/GreenCoast/Media/Texture/Lake_D.Texture.gbx" -o "$output/extracted"
& $dotnet $cli verify "$output/extracted" --roundtrip --strict
```

Set `$dotnet`, `$cli`, `$packs` and `$output` to the runtime executable, CLI DLL, installed Packs directory and a new working directory. CLI 0.3.0 passes script arguments directly: **do not insert `--` after the script filename**. `pack list`/`pack extract` replace the older `pak files`/`pak extract` commands.

The index covers all installed `.pak` and `.Pack.Gbx` archives. The resource scan decodes Material, Shader, Texture, TextureArray and ImageArray descriptors; it does not claim to verify every game file or actual game rendering. Unknown archive keys fail explicitly. The index and scan include a fallback over the CLI's built-in keys for packs such as Skins_StadiumPrestige. No game archives are modified.

The new API names bitmap slot references `BitmapOrImage`, material defines `DefineNats` (`Name`/`Value`), and the parent shader material `MaterialModelFileName`. The scanner retains the legacy chunk-shaped JSON used by existing paint classification while reading these typed properties. Material physics include the numeric ID alongside its current enum name; GBX.NET now calls the former `Free3` value `Tarmac`.

## Current sources

`tools/data/native-resources-20261216.json` is the current decoded snapshot. `native_resource_inventory.current_resource_snapshot()` selects it for the four projection/vista preparation tools. These tools use one current inventory rather than combining older snapshots. For explicit historical reproduction, set `TM_NATIVE_RESOURCES` to another complete snapshot. `data/native-material-paths.json` contains the refreshed native-path check, and `data/game-source-refresh.json` contains provenance and the comparison receipts.

The December 16 refresh indexed **13 archives / 73,364 entries** and parsed **2,740 descriptors**, with no failures. All 985 previously reviewed native material paths still exist; 9 additional material paths are now recognized. Twelve descriptors are newly resolved by CLI 0.3.0 compared with running the old CLI on the same current game. Newly resolved is not proof that the game update added the file.

A comparison using the **same old parser** before and after the game update found seven descriptor changes: GreenCoast Lake_D/Lake_N, four Terrain texture arrays, and TerrainLayers_DNRM. The terrain array adds CliffEndsPxz and changes GrassHill/Grass parameters. Lake D/N now reference the Terrain bitmap array. These are recorded as source changes, without treating unknown fields as established visual behaviour.

## Hash correction and validation

The historical scanner hashed `Pak.OpenFile` until EOF. Some uncompressed PAK entry streams continue past the end of the entry, so those hashes are not valid per-file hashes. The new scanner reads **exactly `UncompressedSize` bytes**. This also removes the excessive scan time. Never compare the historical unbounded hashes as evidence of game changes. `compare_native_source_snapshots.py` rejects different hash bases.

Both parsers were run on the current game with bounded hashing: all **2,728 shared descriptors** have identical payload hashes. The new scanner also preserves their legacy material chunk/define data. Extraction of the updated Lake_D descriptor passed strict parse and round-trip verification.

This refresh updates research tooling and source metadata. It does not rebuild Blender material previews or publish a new asset bundle; those changes need material-specific interpretation of the new sources. Offline distributions remain unchanged.
