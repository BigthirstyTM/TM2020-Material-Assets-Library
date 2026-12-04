"""Verify selection-wide native colors using actual linked library materials."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import addon_utils

p = argparse.ArgumentParser()
p.add_argument('--library', required=True)
p.add_argument('--blendermania', type=Path, required=True)
p.add_argument('--dependencies', required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path[:0] = [str(a.blendermania.parent), a.dependencies, str(Path(__file__).resolve().parents[1])]
addon_utils.enable(a.blendermania.name, default_set=False)
from materials_toolbox import settings as s, masks
s.register()
bpy.ops.object.select_all(action='DESELECT')
names = ['TM_RoadTech_asset', 'TM_RoadIce_asset']
with bpy.data.libraries.load(a.library, link=True) as (src, dst):
    assert all(n in src.materials for n in names)
    dst.materials = names
sources = dst.materials

def mesh(name, material, data=None):
    data = data or bpy.data.meshes.new(name)
    if not data.materials:
        data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj

linked = mesh('Selected linked road', sources[0])
ice = mesh('Selected linked ice', sources[1])
local = sources[0].copy()
shared = mesh('Selected local shared material', local)
untouched = mesh('Unselected local material user', local)
shared_mesh = mesh('Selected shared mesh', local, shared.data)
unselected_mesh = mesh('Unselected shared mesh', local, shared.data)
unsupported = mesh('Selected unsupported', bpy.data.materials.new('Unrelated material'))
empty = bpy.data.objects.new('Selected empty', None)
bpy.context.collection.objects.link(empty)
extra_slot = sources[1]
linked.data.materials.append(extra_slot)
selected = [linked, ice, shared, shared_mesh]
for obj in selected + [unsupported, empty]:
    obj.select_set(True)
bpy.context.view_layer.objects.active = linked
native_ids = {o.name: o.active_material.get('tm_asset_id') for o in selected}
original_controls = [(socket, tuple(socket.default_value) if kind.startswith('color') else socket.default_value)
                     for socket, kind in masks.controls(local)]
shared_data = shared.data
for obj in selected:
    obj.tm_map_object_kind = 'Item'
    obj.tm_map_object_path = 'SelectionTest.Item.Gbx'

for choice, variant in [('Green', 'classic'), ('Blue', 'stunt')]:
    assert bpy.ops.tm_materials_toolbox.choose_palette(variant=variant)=={'FINISHED'}
    assert bpy.ops.tm_materials_toolbox.palette_slot(choice=choice, variant=variant) == {'FINISHED'}
    for obj in selected:
        material = obj.active_material
        assert material.library is None and material.get('tm_asset_id') == native_ids[obj.name]
        expected = s.palette_rgb(s.record(material), choice, variant)
        for socket, kind in masks.controls(material):
            actual = tuple(socket.default_value) if kind.startswith('color') else (socket.default_value,)
            target = expected[:3] if kind == 'color3' else expected if kind == 'color' else (1.,)
            assert max(abs(x-y) for x,y in zip(actual,target)) < 1e-6, obj.name
        assert obj.tm_map_object_difficultycolor == choice
    assert untouched.active_material == local == unselected_mesh.active_material
    assert shared.data == shared_data == shared_mesh.data == unselected_mesh.data
    assert linked.material_slots[1].material == extra_slot
    assert unsupported.active_material.name == 'Unrelated material'
    assert s.BACKUP not in local
    for socket, expected in original_controls:
        actual = tuple(socket.default_value) if isinstance(expected, tuple) else socket.default_value
        assert actual == expected

assert len({o.active_material.as_pointer() for o in selected}) == len(selected)
assert bpy.ops.tm_materials_toolbox.palette_preview(restore=True) == {'FINISHED'}
assert all(s.BACKUP not in o.active_material for o in selected)
assert all(m.library for m in sources)
# The native export color property uses the same selection, skipping brush-only
# materials and keeping unselected shared users unchanged.
with bpy.data.libraries.load(a.library, link=True) as (src, dst):
    dst.materials = ['TM_CustomIce_asset']
target_source = dst.materials[0]
assert target_source and s.supports_target_color(target_source)
target1 = mesh('Target color A', target_source)
target2 = mesh('Target color B', target_source)
target_unselected = mesh('Target color unselected', target_source)
bpy.ops.object.select_all(action='DESELECT')
for obj in (target1, target2, unsupported): obj.select_set(True)
bpy.context.view_layer.objects.active = target1
target1.mtb_active_target_color = (.1, .6, .2)
for obj in (target1, target2):
    assert max(abs(x-y) for x,y in zip(s.get_target_color(obj.active_material),(.1,.6,.2))) < 1e-6
    assert obj.active_material.useColor
assert target_unselected.active_material == target_source and target_source.library
receipt = dict(passed=True, selected_brush_meshes=4, different_native_masks=True,
    linked_and_local_shared_materials=True, shared_mesh_preserved=True,
    unselected_users_unchanged=True, extra_slots_unchanged=True,
    unsupported_and_nonmesh_skipped=True, selected_map_item_slots=True,
    selected_restore=True, selected_native_export_colors=True, game_tested=False)
a.output.mkdir(parents=True, exist_ok=True)
(a.output/'verification.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('SELECTED_MATERIAL_COLORS_PASSED', json.dumps(receipt))
s.unregister()
