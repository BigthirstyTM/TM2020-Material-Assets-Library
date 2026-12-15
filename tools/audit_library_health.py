"""Read-only whole-library inventory, resources, connections and metadata audit."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time
import bpy

p=argparse.ArgumentParser()
p.add_argument('--library',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);start=time.monotonic()
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from materials_toolbox import vertex_alpha_tools as paint
from materials_toolbox import animation, sidedness
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
original_sha=sha(a.library)
bpy.ops.wm.open_mainfile(filepath=str(a.library),load_ui=False)
assets=[m for m in bpy.data.materials if m.asset_data]
inventory=json.loads((root/'data/source-materials.json').read_text())['materials']
expected={r['id']:r for r in inventory}
by_id=defaultdict(list)
catalogs={line.split(':',1)[0] for line in (a.library.parent/'blender_assets.cats.txt').read_text(encoding='utf-8-sig').splitlines() if ':' in line and not line.startswith('#')}
tags={r['badge']:r['tag'] for r in json.loads((root/'data/badge-search-tags.json').read_text())['badges']}
issues=defaultdict(list);stats=Counter();paint_rows=[];nodes=Counter();drivers=[]
images_used=set();referenced_trees=set();duplicate_files=defaultdict(list);optional_empty_images=[]
def trees(tree):
    seen=set()
    def walk(t):
        if t is None or t.as_pointer() in seen:return
        seen.add(t.as_pointer());yield t
        for node in t.nodes:
            if node.type=='GROUP' and node.node_tree:yield from walk(node.node_tree)
    return walk(tree)
for m in assets:
    mid=m.get('tm_asset_id');by_id[mid].append(m.name)
    if mid not in expected:issues['unexpected_asset_id'].append(m.name)
    elif expected[mid]['name']!=m.name:issues['renamed_asset'].append(m.name)
    if m.asset_data.catalog_id not in catalogs:issues['missing_catalog'].append(m.name)
    preview=m.preview_ensure();size=tuple(preview.image_size)
    stats['thumbnail_'+str(size)]+=1
    if min(size)<=0:issues['missing_thumbnail'].append(m.name)
    for field in ('Physics:','HasBasematerial:','HasLightMap:','Mapping:'):
        if field not in m.asset_data.description:issues['missing_required_metadata'].append((m.name,field))
    try:badges=json.loads(m.get('tm_asset_effect_badges','[]'))
    except (TypeError,ValueError):badges=[];issues['invalid_badge_json'].append(m.name)
    actual_tags={t.name for t in m.asset_data.tags}
    for badge in badges:
        if badge in tags and tags[badge] not in actual_tags:issues['missing_badge_search_tag'].append((m.name,badge))
        stats['badge_'+badge]+=1
    t=m.node_tree
    outputs=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output] if t else []
    if not outputs:issues['missing_active_output'].append(m.name)
    elif not outputs[0].inputs['Surface'].is_linked:issues['unconnected_surface'].append(m.name)
    for tree in trees(t):
        referenced_trees.add(tree.as_pointer())
        for n in tree.nodes:
            nodes[n.type]+=1
            if n.type=='TEX_IMAGE':
                if n.image:images_used.add(n.image)
                elif any(s.is_linked for s in n.outputs):optional_empty_images.append((m.name,n.name))
            if n.type=='GROUP' and not n.node_tree:issues['missing_node_group'].append((m.name,n.name))
        if tree.animation_data:
            for fc in tree.animation_data.drivers:
                try:tree.path_resolve(fc.data_path)
                except (ValueError,TypeError):issues['broken_driver_path'].append((m.name,fc.data_path))
                drivers.append(dict(material=m.name,expression=fc.driver.expression,valid=fc.is_valid))
    rule=paint.paint_support(m)
    if rule and rule.get('channel') in {'Alpha','RGB'}:
        channel=rule['channel'];connected=paint.alpha_connected(m) if channel=='Alpha' else paint.rgb_connected(m)
        paint_rows.append(dict(material=m.name,channel=channel,connected=connected,status=rule['status']))
        stats['paint_'+channel]+=1
        if not connected:issues['paint_preview_unconnected'].append((m.name,channel))
    side=sidedness.record(m)
    stats['sides_'+(side['state'] if side else 'unknown')]+=1
    if m.get('tm_shootmania_preview_revision'):stats['local_shootmania_review_previews']+=1
for image in images_used:
    stats['used_images']+=1
    if image.source=='FILE':
        path=Path(bpy.path.abspath(image.filepath)) if image.filepath else None
        packed=bool(image.packed_file)
        if packed:stats['packed_used_images']+=1
        if path and not path.is_file():
            if packed:stats['packed_images_with_unavailable_external_path']+=1
            else:issues['missing_unpacked_image'].append(dict(name=image.name,path=str(path)))
        if path and path.is_absolute():
            duplicate_files[(str(path),image.colorspace_settings.name,image.alpha_mode)].append(image.name)
        if image.filepath and not image.filepath.startswith('//'):stats['absolute_image_paths']+=1
for mid,names in by_id.items():
    if len(names)>1:issues['duplicate_asset_id'].append((mid,names))
missing=[r['name'] for key,r in expected.items() if key not in by_id]
if missing:issues['missing_inventory_materials']=missing
worlds=[w for w in bpy.data.worlds if w.asset_data]
for w in worlds:
    if w.asset_data.catalog_id not in catalogs:issues['world_missing_catalog'].append(w.name)
    w.preview_ensure()
    if min(w.preview.image_size)<=0:issues['world_missing_thumbnail'].append(w.name)
assert sha(a.library)==original_sha,'Audit modified source file'
report=dict(materials=len(assets),worlds=len(worlds),source_sha256=original_sha,source_unchanged=True,
            counts=dict(stats),issues=dict(issues),paint=paint_rows,
            connected_empty_image_inputs_requiring_semantic_review=optional_empty_images,
            node_types=dict(nodes),drivers=drivers,
            duplicate_image_datablocks=[dict(path=k[0],colorspace=k[1],alpha_mode=k[2],names=v) for k,v in duplicate_files.items() if len(v)>1],
            duration_seconds=time.monotonic()-start)
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(report,indent=2))
print('LIBRARY_HEALTH_AUDITED',json.dumps(dict(materials=len(assets),worlds=len(worlds),issues={k:len(v) for k,v in issues.items()},counts=dict(stats))),flush=True)
