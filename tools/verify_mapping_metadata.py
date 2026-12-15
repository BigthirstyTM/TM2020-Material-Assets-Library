"""Check shader-specific alpha mapping and always-present material information."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from asset_search_metadata import metadata,registry_features
root=Path(__file__).resolve().parents[1]
inventory=json.loads((root/'data/source-materials.json').read_text())['materials']
source=json.loads(Path(sys.argv[1]).read_text())
proof={}
for item in inventory:
 name=item['name'];info=metadata(name,source[name]['props'],item)
 assert len(info['description'])<=1023,name
 assert sum(line.startswith('Mapping: ') for line in info['description'].splitlines())==1,name
 assert all('Animation' not in line and 'Animated' not in line for line in info['description'].splitlines() if line.startswith('Supports: ')),name
 row=registry_features(name);assert row['mapping'] in info['description'],name
 if row['animation']['automatic']:assert 'isAnimated: Yes' in info['description'],name
 if name in {'TM_BlueBay_DecoHill_asset','TM_Water_asset','TM_GlassWaterWall_asset','TM_Boost_Decal_asset','TM_ItemObstacle_ScreenPusherLevel0_asset'}:proof[name]=info['description']
assert 'World projection (Vertex Alpha 0%)' in proof['TM_BlueBay_DecoHill_asset']
assert 'BaseMaterial UV (Vertex Alpha 100%)' in proof['TM_BlueBay_DecoHill_asset']
assert 'Invisible' not in proof['TM_Water_asset'] and 'normal strength' in proof['TM_Water_asset']
assert 'isAnimated: Yes' not in proof['TM_ItemObstacle_ScreenPusherLevel0_asset']
Path(sys.argv[2]).write_text(json.dumps(dict(materials=len(inventory),always_mapping=True,shader_specific_alpha=True,automatic_animation_only=True,examples=proof),indent=2))
print('MAPPING_METADATA_VERIFIED',len(inventory))
