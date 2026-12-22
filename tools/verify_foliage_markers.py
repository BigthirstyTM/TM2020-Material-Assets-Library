"""Verify markers and sprites share placement, and retire saved scatter helpers."""
import argparse
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--library', required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox

toolbox.register()
foliage = toolbox.foliage
scene = bpy.context.scene
assert not hasattr(scene, 'tm_foliage_game_rendering')
assert not hasattr(scene, 'tm_foliage_scatter_enabled')
with bpy.data.libraries.load(args.library, link=False) as (_, dst):
    dst.materials = ['TM_BlueBay_Land_asset']
bpy.ops.mesh.primitive_plane_add(size=12)
host = bpy.context.object
host.data.materials.append(dst.materials[0])
topology = tuple(len(getattr(host.data, kind)) for kind in ('vertices', 'edges', 'polygons'))

# Old files can contain generated helpers and settings from Geometry Nodes.
legacy = foliage.add_preview(scene, host, bpy.data.meshes.new('Old preview mesh'), 'scatter', 0, False)
legacy_name = legacy.name
node_group = bpy.data.node_groups.new('Old preview node group', 'GeometryNodeTree')
group_name = node_group.name
node_group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
node_group.nodes.new('NodeGroupOutput')
legacy.modifiers.new('Old preview modifier', 'NODES').node_group = node_group
scene['tm_foliage_scatter_enabled'] = True

scene.tm_foliage_show_points = True
scene.tm_foliage_show_sprites = False
bpy.context.view_layer.update()
foliage.refresh(scene, force=True)
roles = {o['tm_foliage_role']: o for o in foliage.preview_objects(scene)}
assert set(roles) == {'sprites', 'markers'}
assert legacy_name not in bpy.data.objects and group_name not in bpy.data.node_groups
count = roles['sprites']['tm_foliage_count']
assert count > 0
assert roles['sprites'].hide_get() and roles['sprites'].hide_render
assert len(roles['sprites'].data.vertices) == 0
assert roles['markers'].hide_render and not roles['markers'].hide_get()
assert len(roles['markers'].data.vertices) == count * 6
assert len(roles['markers'].data.edges) == count * 3

scene.tm_foliage_show_sprites = True
scene.tm_foliage_show_points = False
foliage.refresh(scene)
roles = {o['tm_foliage_role']: o for o in foliage.preview_objects(scene)}
assert set(roles) == {'sprites'}
assert not roles['sprites'].hide_get()
assert roles['sprites']['tm_foliage_count'] == count
assert len(roles['sprites'].data.vertices) == count * 8
assert tuple(len(getattr(host.data, kind)) for kind in ('vertices', 'edges', 'polygons')) == topology
scene.tm_foliage_enabled = False
foliage.refresh(scene)
assert not foliage.preview_objects(scene)
toolbox.unregister()
assert not hasattr(bpy.types.Scene, 'tm_foliage_show_points')
print('FOLIAGE_MARKERS_PASS', count)