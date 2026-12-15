"""Resource-only rebuild of published bundles, retaining their memberships."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from remote_materials_contract import contract,fingerprint
from build_remote_pilot import trees
from optimize_material_resources import deduplicate,resize_previews
from asset_search_metadata import metadata

p=argparse.ArgumentParser()
for k in ('reference','output'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--worker',type=int,default=0);p.add_argument('--workers',type=int,default=1)
p.add_argument('--worlds-only',action='store_true')
p.add_argument('--metadata-only',action='store_true',help='Preserve images, previews and Worlds; edit material descriptions/tags only')
p.add_argument('--names',type=Path,help='Only rebuild bundles containing a material from this JSON name list')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
inventory={r['name']:r for r in json.loads((root/'data/source-materials.json').read_text())['materials']}
original=json.loads((a.reference/'build-report.json').read_text())
report=json.loads((a.output/'build-report.json').read_text()) if a.worlds_only else copy.deepcopy(original)
changed=json.loads((a.output/'optimization.json').read_text()) if a.worlds_only else []
metadata_rows=json.loads((a.output/'metadata.json').read_text()) if a.worlds_only else []
selected_names=set(json.loads(a.names.read_text())) if a.names else None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def semantic(data):
    data=copy.deepcopy(data)
    aliases={name:fingerprint(info) for name,info in data['images'].items()}
    def walk(value):
        if isinstance(value,list):
            if len(value)==2 and value[0]=='Image' and isinstance(value[1],str):return ['ImageContent',aliases.get(value[1],value[1])]
            return [walk(x) for x in value]
        if isinstance(value,dict):return {k:walk(v) for k,v in value.items()}
        return value
    data=walk(data);data['images']={aliases[k]:v for k,v in data['images'].items()}
    # Only these presentation fields are intentionally regenerated.
    data['identity'].pop('icon',None)
    for k in ('description','tags'):data['identity'].pop(k,None)
    if data['properties'].get('asset_data'):
        for k in ('description','active_tag'):data['properties']['asset_data'].pop(k,None)
    return fingerprint(data)

for i,bundle in enumerate(report['bundles']):
    if i%a.workers!=a.worker:continue
    if selected_names is not None and not any(r['path']==bundle['path'] and r['name'] in selected_names for r in report['materials']):continue
    is_world=any(r['path']==bundle['path'] for r in report['worlds'])
    if a.worlds_only and not is_world:continue
    source=a.reference/'host'/bundle['path'];assert sha(source)==original['bundles'][i]['sha256']
    if a.metadata_only and is_world:
        dest=a.output/'host'/bundle['path'];dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,dest)
        for row in report['worlds']:
            if row['path']!=bundle['path']:continue
            dest=a.output/row['contract_path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a.reference/row['contract_path'],dest)
        (a.output/'build-report.json').write_text(json.dumps(report))
        continue
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    members=[r for r in report['worlds' if is_world else 'materials'] if r['path']==bundle['path']]
    blocks=[bpy.data.worlds[r['name']] if is_world else bpy.data.materials[r['name']] for r in members]
    assert blocks,('Empty bundle selection',bundle['path'])
    if a.metadata_only:
        merged=[];resized=[]
    else:
        merged,skipped=deduplicate(list(bpy.data.images));resized=resize_previews(blocks)
    hashes={im.name:hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None for im in bpy.data.images}
    signatures={}
    for row,block in zip(members,blocks):
        if not is_world:
            info=metadata(block.name,dict(block.items()),inventory[block.name])
            block.asset_data.description=info['description']
            current={t.name for t in block.asset_data.tags}
            for t in list(block.asset_data.tags):
                if t.name not in info['tags']:block.asset_data.tags.remove(t)
            for tag in info['tags']:
                if tag not in current:block.asset_data.tags.new(tag)
            metadata_rows.append(dict(name=block.name,**info))
        data=contract(block,hashes,image_node_types=('TEX_ENVIRONMENT',) if is_world else ('TEX_IMAGE',))
        expected=json.loads((a.reference/row['contract_path']).read_text())
        if semantic(data)!=semantic(expected):
            (a.output/'semantic-mismatch.json').write_text(json.dumps(dict(name=block.name,actual=data,expected=expected),indent=2))
            raise AssertionError(('Unexpected material change',block.name))
        sig=fingerprint(data);dest=a.output/row['contract_path'];dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(json.dumps(data));row['fingerprint']=sig;signatures[row['id']]=sig
    dest=a.output/'host'/bundle['path'];dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.data.libraries.write(str(dest),set(blocks),path_remap='NONE',fake_user=True,compress=True)
    digest=sha(dest);bundle.update(bytes=dest.stat().st_size,sha256=digest,fingerprint=fingerprint(signatures))
    for r in members:r.update(bytes=bundle['bytes'],sha256=digest)
    changed=[r for r in changed if r['id']!=bundle['id']]
    changed.append(dict(id=bundle['id'],path=bundle['path'],merged=len(merged),previews=len(resized),
                        before_bytes=source.stat().st_size,after_bytes=dest.stat().st_size))
    (a.output/'build-report.json').write_text(json.dumps(report))
    (a.output/'optimization.json').write_text(json.dumps(changed,indent=2))
    (a.output/'metadata.json').write_text(json.dumps(metadata_rows))
    print('OPTIMIZED_REMOTE_BUNDLE',i+1,len(report['bundles']),bundle['id'],len(merged),flush=True)
shutil.copy2(a.reference/'host/blender_assets.cats.txt',a.output/'host/blender_assets.cats.txt')
