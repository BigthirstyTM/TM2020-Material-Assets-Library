"""Prepare a separate Toolbox settings release from the current published site."""
import argparse,hashlib,json,re,shutil,tomllib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--state',type=Path,required=True)
a=p.parse_args();root=a.workspace.resolve();out=a.state.resolve();source=Path(__file__).resolve().parents[1]
manifest=tomllib.loads((source/'materials_toolbox/blender_manifest.toml').read_text(encoding='utf-8'))
version=manifest['version'];repo='BigthirstyTM/TM2020-Material-Assets-Library';base='https://bigthirstytm.github.io/TM2020-Material-Assets-Library/'
archive=root/'share/material-settings'/('materials_toolbox-'+version+'.zip');digest=hashlib.sha256(archive.read_bytes()).hexdigest()
plan=dict(repo=repo,tag='materials-toolbox-v'+version,archive=archive.relative_to(root).as_posix(),archive_url='https://github.com/'+repo+'/releases/download/materials-toolbox-v'+version+'/'+archive.name,repository_url=base+'materials-toolbox/index.json',pages_url=base,sha256=digest,bytes=archive.stat().st_size)
out.mkdir(parents=True,exist_ok=True)
(out/'publication-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
# The caller fetches a current remote-library checkout first. Never regress a
# newer live page from an old staged animation/foliage screenshot template.
checkout=out/'pages-checkout';page=(checkout/'materials-toolbox/index.html').read_text(encoding='utf-8')
section=re.search(r'<section id="materials-toolbox".*?</section>',page,re.S).group()
section=re.sub(r'materials-toolbox-v\d+\.\d+\.\d+','materials-toolbox-v'+version,section)
section=re.sub(r'materials_toolbox-\d+\.\d+\.\d+\.zip',archive.name,section)
section=re.sub(r'Version \d+\.\d+\.\d+','Version '+version,section)
section=section.replace('TM Materials Toolbox: foliage and animation previews','TM Materials Toolbox: foliage, animation and material settings')
settings='''<div id="material-settings"><p>Material Settings omits the separate map-item colour export section, native override block, linked projection/speed and terrain notices, and Tree Leaf Settings.</p><h3>Material Settings: palettes and masked colour previews</h3>
<p>Select your mesh and open <strong>N &gt; TM Materials Toolbox &gt; Material Settings</strong>. Brush-badge materials offer 13 native palette names, their colourblind variants and five colour slots per palette. First click a palette card to choose the one scene-wide palette. Only that palette has enabled colour swatches. Use Scene to apply one colour everywhere, or Selected / Collection for different colour slots within that same palette. Library-linked materials are automatically copied into the active object slot so the library and other objects using the linked material remain intact.</p>
<figure style="margin:20px 0"><a href="materials-toolbox/brush-mask-examples.png"><img loading="lazy" src="materials-toolbox/brush-mask-preview.png" alt="Actual Blender render comparisons of RoadIce, TrackWall and DecalPlatform with Classic and Stunt colour slots and separate opacity" style="display:block;width:100%;height:auto;border-radius:8px"></a><figcaption>Actual Blender renders: UV plane and angled cube, Classic slots 2/3, Stunt slot 2, and opacity. Ice internal layers, projected colours and decal coverage keep their separate roles. Open the image for more examples.</figcaption></figure>
<ol><li>Apply a brush-badge asset and select its material slot.</li><li>Click a palette card in the three-column Color Palettes grid, then click one of its five enabled colour swatches. Other palette swatches are inactive; clicking another card switches the scene palette and preserves existing colour slots. Use Expand for a separate resizable window, or enable Colorblind for the alternate palettes. The cards use native default-table swatches, matching the game overview; the active material still resolves its slot through its own table and mask. Some slots intentionally have the same colour.</li><li>Choose <strong>Default</strong> to restore the original preview. After updating, restart Blender and click a swatch again to correct an existing scene copy.</li></ol>
<p>All 86 brush materials were checked in Blender on a UV plane and angled cube. 85 respond to the tested palettes; <strong>CanopyGlass has zero native mask alpha</strong> and does not visibly recolour. One ambiguous Canopy table slot is refused. Where a named palette is missing from the material table, the UI identifies a native Default-table fallback; its runtime selection still needs game validation.</p>
<details><summary>Which changes are exported?</summary><p><strong>Brush palette swatches are Blender previews, not a fixed per-material colour override in standalone Item export.</strong> For placed map items, a swatch also sets the native whole-item colour slot; select the matching map-wide palette in the game editor. For native Custom/TargetColor materials supported by Blendermania, the live material colour picker writes the same colour property used by its exporter.</p><p>Other controls include live active-material face UV scaling with Restore Original UVs, and supported custom-material surface and UV animation settings. Map-item colour export, the native override block and Tree Leaf Settings are omitted from this material panel. UV scaling edits mesh coordinates; it does not rescale native world projection. Terrain sprite density and native game-driven animation speed are not standalone shader overrides. Foliage Preview remains an approximate Blender visualization.</p></details>
<p>The UV repeat multiplier updates BaseMaterial UVs live on selected meshes relative to saved original UVs. Restore Original UVs also works after reopening a saved project. LightMap and unselected shared mesh users are preserved.</p><p><a href="https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/blob/main/docs/MATERIAL-SETTINGS.md">Material Settings guide and export limits</a> · <a href="https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/blob/main/docs/BRUSH-MASK-AUDIT.md">All 86 material checks</a></p></div>'''
section=re.sub(r'<div id="material-settings">.*?(?=<details><summary>Install from Disk)', '', section, flags=re.S)
section=section.replace('<details><summary>Install from Disk',settings+'\n<details><summary>Install from Disk',1)
previous_updates=re.search(r'<div id="toolbox-updates">.*?</div>',section,re.S)
section=re.sub(r'<div id="toolbox-updates">.*?</div>', '', section, flags=re.S)
updates='''<div id="toolbox-updates"><h3>Update without restarting Blender</h3><p>Open <strong>N &gt; TM Materials Toolbox &gt; TM Materials Toolbox Updates</strong>. With Blender Online Access enabled, the add-on checks for updates after startup and then hourly. You can also click <strong>Check for Updates</strong>. An <strong>Update to ?</strong> button appears when a compatible newer version is available.</p><p>Click the update button to download the verified package and reload TM Materials Toolbox through Blender's native extension installer. Settings, masked colour previews, connected animation clocks and open palette windows are retained. A failed activation attempts to restore the previous version. The first installation of this updater needs one restart; subsequent Toolbox updates do not. Automatic checks can be disabled in the panel or add-on preferences. The Materials Library and Studio Lights remain separate installations.</p></div>'''
if previous_updates: updates=previous_updates.group()
section=section.replace('<details><summary>Install from Disk',updates+'\n<details><summary>Install from Disk',1)

section=section.replace('TM Materials Toolbox Updates','Updates').replace('TM Materials Toolbox &gt; Material Animation Preview','TM Materials Toolbox &gt; Animation Preview').replace('Connect Scene Material Animations','Connect Materials')
section=section.replace('automatically copied into the active object slot so the library and other objects using the linked material remain intact.', 'automatically adapted into shared editable scene materials. Repeated palette changes reuse these materials; the source library remains unchanged.')
section=section.replace('First click a palette card to choose the one scene-wide palette. Only that palette has enabled colour swatches. Use Scene to apply one colour everywhere, or Selected / Collection for different colour slots within that same palette.', 'Choose Scene, Collection or Selected, then click a swatch for an immediate masked preview across every compatible material slot in that scope. Scene is the default.')
section=section.replace('After updating, restart Blender and click a swatch again to correct an existing scene copy.', 'Click a swatch again to update existing scene copies. The Toolbox update button supports updating without restarting Blender.')
style='<div id="toolbox-workflow"><h3>One palette across your item or scene</h3><p>The <strong>Apply to</strong> control offers <strong>Scene</strong> (default), <strong>Collection</strong> (including children) and <strong>Selected</strong>. Choose one palette for the entire scene first. Scene applies one colour slot to all compatible materials. Collection and Selected can use different colour slots, always from that same palette. Switching palettes updates already-coloured scene materials while retaining their slots. Each material resolves its native mask and table. Linked assets are read-only in Blender, so the Toolbox automatically shares editable copies instead of creating a copy for every object.</p><p>In <strong>Material Cleanup</strong>, use <strong>Consolidate Duplicate Materials</strong> to reuse one datablock for equivalent materials in that scope. Matching graphs, colors, native identity and export properties are required. Different or animated materials stay separate. Equivalent numbered copies are assigned to the original material, including when that original is outside the selection. Unused numbered duplicates involved in the cleanup are removed; hidden duplicate mesh-slot references are repaired. Equivalent copies with a Toolbox colour preview are included as well. Different colours or settings, users outside the scope and unrelated orphan datablocks are preserved. Undo restores the operation.</p><p>The sidebar starts with an opaque dark-grey TM MATERIALS TOOLBOX banner with rounded upper corners, colored crossed-tools logo and one version. Bold panel titles use matching colored tool icons. Redundant Viewport Preview labels and the active-material information block are removed.</p></div>'
section=re.sub(r'<div id="toolbox-workflow">.*?</div>', '', section, flags=re.S)
section=section.replace('<div id="foliage-examples">',style+'\n<div id="foliage-examples">',1)

assert 'id="material-settings"' in section
(out/'section.html').write_text(section,encoding='utf-8')
site=out/'site/materials-toolbox';shutil.copytree(checkout/'materials-toolbox',site,dirs_exist_ok=True)
entry={k:v for k,v in manifest.items() if k in ('schema_version','id','version','name','tagline','maintainer','type','blender_version_min','license','tags','permissions','website')}
entry.update(archive_url=plan['archive_url'],archive_size=plan['bytes'],archive_hash='sha256:'+digest)
(site/'index.json').write_text(json.dumps(dict(version='v1',blocklist=[],data=[entry]),indent=2),encoding='utf-8')
shutil.copyfile(source/'docs/images/brush-mask-examples.png',site/'brush-mask-examples.png')
# Crop actual render rows; no generated/illustrated substitutes.
import sys
sys.path.insert(0,str(root/'.tools/page-tools'))
from PIL import Image
image=Image.open(site/'brush-mask-examples.png');image.crop((0,0,image.width,110+3*158)).save(site/'brush-mask-preview.png')
notes=f'''TM Materials Toolbox {version} adds the game-style Color Palettes grid to Material Settings, retaining the audited masked previews for all 86 brush-badge materials.

- Game-style native palette overview: 13 named cards in three columns, five clickable swatches each, colourblind variants, a persistent resizable Expand window with Swatch size and Columns controls and one-click Restore Original Preview. The separate map-item export section has been removed from the material panel.
- Correct active colour controls for projected groups; native mask-alpha/chroma reconstruction replaces legacy HSV mixing. RoadIce internal layers, TrackWall and decals keep their separate roles. Eight Vista sponsor adapters now include their source colour masks.
- Automatically create an editable material copy in the active object slot when editing a library-linked material. Restore previews with Default, including after save/reopen.
- Supported native Custom/TargetColor materials have a live colour picker sharing Blendermania's export colour property. Mesh UV and supported custom-material controls are also included.
- Existing foliage and shared Blendermania animation previews remain included.

All 86 materials were rendered on UV planes and angled cubes across three native palette/slot choices, with separate invariant opacity passes. 85 respond; CanopyGlass has zero native mask alpha. Equal table entries can yield equal colours. One ambiguous Canopy slot is refused. Native Default-table fallbacks are identified and need runtime validation. No new game test is claimed.

Brush palettes are Blender previews: fixed per-material brush colour in standalone Item export is not implemented. Placed map items use a whole-item slot and the target map palette. Supported native TargetColor export is separate. See the Material Settings guide for exact export scope.

Restart Blender after updating and click a swatch again for an existing material copy. Update through Preferences > Get Extensions > Check for Updates, or use the installation-page drag button. The remote Materials Library and Studio Lights do not require updating for this change. Offline editions remain deferred.
'''
(out/'release-notes.md').write_text(notes,encoding='utf-8')
# Scan the actual archive, never infer cleanliness merely from a source tree.
import zipfile
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  assert not name.startswith(('/','\\')) and '..' not in Path(name).parts
  if name.endswith(('.py','.json','.md','.toml')):
   assert not re.search(rb'(?i)C:[/\\]Users|micph|ik-wil-de-nieuwe-assets',z.read(name)),name
(out/'verification.json').write_text(json.dumps(dict(zip_sha256=digest,private_paths_absent=True),indent=2),encoding='utf-8')
print(json.dumps(plan))
