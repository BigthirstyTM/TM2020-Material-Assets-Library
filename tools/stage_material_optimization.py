"""Stage conservative image deduplication and 128px embedded asset previews."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time
import bpy
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--library',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.output.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
source_sha=sha(a.library)
bpy.ops.wm.open_mainfile(filepath=str(a.library),load_ui=False)
bpy.context.preferences.filepaths.save_version=0

def value(v):
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    if isinstance(v,bpy.types.ID):return [v.bl_rna.identifier,v.name]
    if hasattr(v,'items'):return {k:value(x) for k,x in v.items()}
    return [value(x) for x in v]

metadata={m.name:dict(props={k:value(v) for k,v in m.items()}) for m in bpy.data.materials if m.asset_data}
def water_clock(tree,seen=None):
    seen=set() if seen is None else seen
    if not tree or tree.as_pointer() in seen:return False
    seen.add(tree.as_pointer())
    return any(('water' in n.name.lower() and ('time' in n.name.lower() or 'seconds' in n.name.lower()))
               or (n.type=='GROUP' and water_clock(n.node_tree,seen)) for n in tree.nodes)
for m in bpy.data.materials:
    if m.name in metadata:metadata[m.name]['authored_water_clock']=water_clock(m.node_tree)
(a.output/'source-metadata.json').write_text(json.dumps(metadata),encoding='utf-8')

def export_identity(m):
    keys=('MAT_PROPS_AS_JSON','tm_asset_id','tm_asset_effect_badges')
    return dict(properties={k:value(m.get(k)) for k in keys},catalog=m.asset_data.catalog_id,
                description=m.asset_data.description,tags=sorted(t.name for t in m.asset_data.tags))

before={m.name:export_identity(m) for m in bpy.data.materials if m.asset_data}
sys.path.insert(0,str(Path(__file__).resolve().parent))
from optimize_material_resources import deduplicate,resize_previews
merged,skipped=deduplicate(list(bpy.data.images))
dedup_path=a.output/'deduplicated.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dedup_path),compress=True)
(a.output/'dedup-report.json').write_text(json.dumps(dict(merged=merged,skipped=skipped),indent=2))
previews=resize_previews([*bpy.data.materials,*bpy.data.worlds])
assert before=={m.name:export_identity(m) for m in bpy.data.materials if m.asset_data}
optimized=a.output/'optimized.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(optimized),compress=True)
assert sha(a.library)==source_sha
report=dict(source_sha256=source_sha,source_unchanged=True,merged_images=merged,merged_count=len(merged),
    skipped_images=skipped,resized_previews=len(previews),
    source_bytes=a.library.stat().st_size,deduplicated_bytes=dedup_path.stat().st_size,
    optimized_bytes=optimized.stat().st_size,export_identity_preserved=True)
(a.output/'optimization.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('MATERIAL_OPTIMIZATION_STAGED',len(merged),len(previews),flush=True)
