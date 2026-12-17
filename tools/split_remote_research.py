"""Split research from a verified export, preserving unrelated packed bundles.

Run in background Blender with --reference EXPORT --output EXPORT --local-source
MASTER.blend --dev-directory DIRECTORY. Does not change the original library.
"""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from remote_library_scope import public_catalog

p=argparse.ArgumentParser()
for k in ('reference','output','local-source','dev-directory'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]); out=a.output.resolve(); ref=a.reference.resolve()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
(out/'host/materials').mkdir(parents=True,exist_ok=True);(out/'contracts').mkdir(exist_ok=True)
build=read(ref/'build-report.json'); catalogs={}
lines=(ref/'host/blender_assets.cats.txt').read_text(encoding='utf-8-sig').splitlines()
for line in lines:
    if line and not line.startswith(('#','VERSION')):
        uid,path,*_=line.split(':',2);catalogs[uid]=path
keep=[];removed=[]
for row in build['materials']+build.get('worlds',[]):
    c=read(ref/row['contract_path'])
    (keep if public_catalog(catalogs[c['identity']['catalog']]) else removed).append(row)
assert all(r in build['materials'] for r in keep)
report=dict(build,materials=keep,worlds=[],bundles=[],revision='2026.12.17-public-materials-scope-1')
for row in keep:shutil.copy2(ref/row['contract_path'],out/row['contract_path'])
for bundle in build['bundles']:
    members=[r for r in keep if r['path']==bundle['path']]
    if not members:continue
    dest=out/'host'/bundle['path']; original=ref/'host'/bundle['path']
    excluded=[r for r in removed if r['path']==bundle['path']]
    b=dict(bundle)
    if excluded:
        bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False)
        for coll in (bpy.data.materials,bpy.data.worlds,bpy.data.node_groups):
            for block in coll:
                if block.asset_data and block.name not in {r['name'] for r in members}:block.asset_clear()
        bpy.data.libraries.write(str(dest),{bpy.data.materials[r['name']] for r in members},path_remap='NONE',fake_user=True,compress=True)
        b.update(sha256=sha(dest),bytes=dest.stat().st_size,materials=[r['id'] for r in members])
        for r in members:r.update(sha256=b['sha256'],bytes=b['bytes'])
        bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
        assert {m.name for m in bpy.data.materials if m.asset_data}=={r['name'] for r in members}
        assert not any(m.name.startswith('TM_Experimental_') for m in bpy.data.materials)
    elif not dest.exists():os.link(original,dest)
    report['bundles'].append(b)
    print('PUBLIC_BUNDLE',b['id'],len(members),bool(excluded),flush=True)
catlines=[line for line in lines if not line or line.startswith(('#','VERSION')) or public_catalog(line.split(':',2)[1])]
(out/'host/blender_assets.cats.txt').write_text('\n'.join(catlines)+'\n',encoding='utf-8')
metadata=[r for r in read(ref/'metadata.json') if r['name'] in {m['name'] for m in keep}];write(out/'metadata.json',metadata)
report.update(total_bytes=sum(b['bytes'] for b in report['bundles']),asset_count=len(keep))
write(out/'scope-removal.json',removed)
# A small immutable source descriptor keeps the standard publisher's source check.
write(out/'scope-source.json',dict(reference=str(ref),reference_source_hash=build['source_sha256'],policy=report['revision']))
report.update(source=str(out/'scope-source.json'),source_sha256=sha(out/'scope-source.json'))
write(out/'build-report.json',report)

# Local research includes preview-only materials and the installed ShootMania fixes.
source_hash=sha(a.local_source);bpy.ops.wm.open_mainfile(filepath=str(a.local_source),load_ui=False)
localcats={}
local_lines=(a.local_source.parent/'blender_assets.cats.txt').read_text(encoding='utf-8-sig').splitlines()
for line in local_lines:
    if line and not line.startswith(('#','VERSION')):
        uid,path,*_=line.split(':',2);localcats[uid]=path
dev=[m for m in bpy.data.materials if m.asset_data and ('Experimental' in localcats.get(m.asset_data.catalog_id,'') or m.name.startswith('TM_Experimental_'))]
assert {r['name'] for r in removed if r in build['materials']} <= {m.name for m in dev}
names={m.name for m in dev}
for coll in (bpy.data.materials,bpy.data.worlds,bpy.data.node_groups):
    for block in coll:
        if block.asset_data and block.name not in names:block.asset_clear()
from build_remote_pilot import trees
for m in dev:
    for tree in trees(m.node_tree):
        for node in tree.nodes:
            im=getattr(node,'image',None)
            if im and im.source=='FILE' and not im.packed_file:
                im.filepath=bpy.path.abspath(im.filepath);im.pack()
a.dev_directory.mkdir(parents=True,exist_ok=True);target=a.dev_directory/'Experimental_DEV.blend'
bpy.data.libraries.write(str(target),set(dev),path_remap='ABSOLUTE',fake_user=True,compress=True)
used={m.asset_data.catalog_id for m in dev};paths={localcats[u] for u in used}
devlines=[line for line in local_lines if not line or line.startswith(('#','VERSION')) or any(path==line.split(':',2)[1] or path.startswith(line.split(':',2)[1]+'/') for path in paths)]
(a.dev_directory/'blender_assets.cats.txt').write_text('\n'.join(devlines)+'\n',encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
assert {m.name for m in bpy.data.materials if m.asset_data}==names
assert all(im.packed_file for m in bpy.data.materials if m.asset_data for tree in trees(m.node_tree) for n in tree.nodes if (im:=getattr(n,'image',None)) and im.source=='FILE')
assert sha(a.local_source)==source_hash
write(out/'dev-library-verification.json',dict(path=str(target),materials=len(names),names=sorted(names),packed_images_verified=True,original_library_unchanged=True))
print('SPLIT_COMPLETE',len(keep),len(removed),len(names),flush=True)
