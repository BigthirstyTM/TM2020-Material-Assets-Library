"""Headless Blender regression: shared placement points, instances and cleanup."""
import sys
from pathlib import Path

import bpy

module_root = Path(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(module_root))
import materials_toolbox as toolbox

toolbox.register()
scene = bpy.context.scene
with bpy.data.libraries.load(r'C:/Users/micph/Documents/Trackmania/Items/_BlenderAssets/Trackmania2020_assets.blend', link=False) as (src, dst):
    dst.materials = ['TM_BlueBay_Land_asset']
bpy.ops.mesh.primitive_plane_add(size=12)
host = bpy.context.object
host.name = 'ScatterHost'
host.data.materials.append(dst.materials[0])
before = (len(host.data.vertices), len(host.data.edges), len(host.data.polygons))
bpy.ops.mesh.primitive_cube_add(size=0.2, location=(300, 400, 10))
source = bpy.context.object
source.name = 'CustomScatterSource'
source.data.materials.append(dst.materials[0])
scene.tm_foliage_show_points = True
scene.tm_foliage_show_sprites = False
scene.tm_foliage_scatter_enabled = True
scene.tm_foliage_scatter_object = source
scene.tm_foliage_scatter_scale = 2
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene, force=True)
bpy.context.view_layer.update()
helpers = toolbox.foliage.preview_objects(scene)
assert len(helpers) == 3, [(o.name, o.get('tm_foliage_host')) for o in helpers]
roles = {o['tm_foliage_role']: o for o in helpers}
count = roles['sprites']['tm_foliage_count']
assert count > 0
assert roles['sprites'].hide_get() and roles['sprites'].hide_render
assert len(roles['sprites'].data.vertices) == 0, 'Hidden cards should not allocate sprite geometry'
assert roles['markers'].hide_render and not roles['markers'].hide_get()
assert len(roles['markers'].data.vertices) == count * 6
assert len(roles['markers'].data.edges) == count * 3
assert len(roles['scatter'].data.vertices) == count
assert all(o.get('tm_foliage_host') == host.name for o in helpers)
depsgraph = bpy.context.evaluated_depsgraph_get()
instances = [i.matrix_world.copy() for i in depsgraph.object_instances if i.is_instance and i.parent.original == roles['scatter']]
assert len(instances) == count, (len(instances), count)
expected = {tuple(round(v, 4) for v in p.co) for p in roles['scatter'].data.vertices}
actual = {tuple(round(v, 4) for v in i.translation) for i in instances}
assert actual == expected, ('Source transform leaked into placements', next(iter(actual)), next(iter(expected)))
assert all(abs(i.to_scale().x - 2) < 1e-4 for i in instances)
assert before == (len(host.data.vertices), len(host.data.edges), len(host.data.polygons))
base_groups = len(bpy.data.node_groups)
for _ in range(3):
    toolbox.foliage.refresh(scene, force=True)
    assert len(toolbox.foliage.preview_objects(scene)) == 3
    assert len(bpy.data.node_groups) == base_groups, 'Orphan node group leak'
scene.tm_foliage_show_sprites = True
scene.tm_foliage_show_points = False
scene.tm_foliage_scatter_align = True
toolbox.foliage.refresh(scene)
roles = {o['tm_foliage_role']: o for o in toolbox.foliage.preview_objects(scene)}
assert set(roles) == {'sprites', 'scatter'}
assert not roles['sprites'].hide_get()
assert len(roles['sprites'].data.vertices) == count * 8
scene.tm_foliage_enabled = False
toolbox.foliage.refresh(scene)
assert not toolbox.foliage.preview_objects(scene)
assert len(bpy.data.node_groups) == base_groups - 1
toolbox.unregister()
assert not hasattr(bpy.types.Scene, 'tm_foliage_show_points')
print('FOLIAGE_SCATTER_PASS', count, 'shared points; topology unchanged; no source-position offset; cleanup passed')
