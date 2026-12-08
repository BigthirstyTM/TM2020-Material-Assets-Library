"""Native regression checks for foliage dedup and density control."""
import argparse,json,sys
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
toolbox.register();w=toolbox;scene=bpy.context.scene
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_BlueBay_Land_asset']
mat=dst.materials[0]
bpy.ops.mesh.primitive_plane_add(size=32)
obj=bpy.context.object
obj.data.materials.append(mat)
scene.tm_foliage_enabled=True
scene.tm_foliage_density=1.0
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene, force=True)
previews=toolbox.foliage.preview_objects(scene)
assert len(previews)==1
full=previews[0].get('tm_foliage_count')
assert full>0
scene.tm_foliage_density=0.25
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene, force=True)
previews=toolbox.foliage.preview_objects(scene)
assert len(previews)==1
reduced=previews[0].get('tm_foliage_count')
assert 0 < reduced < full, (full,reduced)
assert reduced >= int(full*0.15), (full,reduced)
assert abs(reduced - int(full*0.25)) <= max(4, full*0.08), (full,reduced)
a.output.mkdir(parents=True,exist_ok=True)
(a.output/'verification.json').write_text(json.dumps(dict(passed=True,full=full,reduced=reduced,ratio=round(reduced/full,3)),indent=2),encoding='utf-8')
toolbox.unregister()
print('FOLIAGE_DENSITY_PASSED',full,reduced)
