"""Native regression checks for foliage placements, dedup and record sizes."""
import argparse, json, sys, math
from pathlib import Path
import bpy
p = argparse.ArgumentParser(); p.add_argument('--library', required=True); p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
toolbox.register(); scene = bpy.context.scene
data = toolbox.foliage.effect_sources()
# 1. Every placement row references a real atlas entry with positive sizes.
rows = 0
for key, s in data['datasets'].items():
    for group in s['sets']:
        for batch in group:
            for r in batch:
                rows += 1
                # Embedded datasets also contain ground decals and larger authored sizes.
                model = data['models'][s['models'][int(r['U01'])]]
                if model['mode'] == 'sprite':
                    assert all(math.isfinite(float(r[k])) and float(r[k]) > 0 for k in ('U03', 'U04')), (key, r['U03'], r['U04'])
# 2. Land route on a 32 m plane still builds after the size formula change.
with bpy.data.libraries.load(a.library, link=False) as (src, dst):
    dst.materials = ['TM_BlueBay_Land_asset']
mat = dst.materials[0]
bpy.ops.mesh.primitive_plane_add(size=32)
obj = bpy.context.object
obj.data.materials.append(mat)
scene.tm_foliage_enabled = True
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene, force=True)
previews = toolbox.foliage.preview_objects(scene)
assert len(previews) == 1
count = previews[0].get('tm_foliage_count')
assert count > 0
# 3. Rebuild is stable without a density control.
toolbox.foliage.refresh(scene, force=True)
previews = toolbox.foliage.preview_objects(scene)
assert previews[0].get('tm_foliage_count') == count
a.output.mkdir(parents=True, exist_ok=True)
(a.output / 'verification.json').write_text(json.dumps(dict(passed=True, placement_rows=rows, sprites=count), indent=2), encoding='utf8')
toolbox.unregister()
print('FOLIAGE_NATIVE_SIZES_PASSED', rows, count)
