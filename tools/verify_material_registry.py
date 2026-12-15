"""Check compiled capabilities, source freshness and user-facing metadata."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

p=argparse.ArgumentParser();p.add_argument('--metadata',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
from asset_search_metadata import metadata
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
d=read(root/'materials_toolbox/data/material-registry.json')
for name,digest in d['inputs'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
paint=read(root/'materials_toolbox/data/vertex-paint-materials.json')
alpha=read(root/'materials_toolbox/data/vertex-alpha-materials.json')
source=read(a.metadata);inventory=read(root/'data/source-materials.json')['materials']
assert len(d['materials'])==len(inventory)==1172
two=0
for item in inventory:
    row=d['materials'][item['id']];assert row['name']==item['name']
    assert row['paint']==paint.get(item['id']) and row['native_alpha']==alpha.get(item['id'])
    props=source[row['name']]['props']
    assert row['badges']==json.loads(props.get('tm_asset_effect_badges','[]'))
    result=metadata(row['name'],props,item)
    assert all(field in result['description'] for field in ('Physics:','HasBasematerial:','HasLightMap:'))
    confirmed=row['features']['two_sided'] is True
    assert ('Two-sided' in result['tags'])==confirmed
    two+=confirmed
    assert row['native']['shaders']==d['sidedness']['materials'][item['id']]['shaders']
assert two==60
water=next(r for r in d['materials'].values() if r['name']=='TM_Water_asset')
assert water['animation']['automatic']
pusher=next(r for r in d['materials'].values() if r['name']=='TM_ItemObstacle_ScreenPusherLevel0_asset')
assert not pusher['animation']['automatic']
a.output.write_text(json.dumps(dict(passed=True,materials=1172,positive_two_sided_tags=two,
    badges_paint_metadata_and_shader_records_consistent=True,water_clock_retained=True,pusher_gameplay_state_fixed=True),indent=2))
print('MATERIAL_REGISTRY_VERIFIED',len(inventory))
