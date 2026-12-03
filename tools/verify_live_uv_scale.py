"""Verify live absolute UV edits, persistent restore, selection and FBX output."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import bpy

p = argparse.ArgumentParser()
p.add_argument('--output', type=Path, required=True)
p.add_argument('--addon-module')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.output = a.output.resolve()
a.output.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if a.addon_module:
    package=importlib.import_module(a.addon_module)
    s=package.settings
    uv=importlib.import_module(a.addon_module+'.uv')
else:
    from materials_toolbox import settings as s, uv
    s.register()
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.mesh.primitive_cube_add()
first = bpy.context.object
first.name = 'LiveUV'
mesh = first.data
mesh.uv_layers.active.name = 'BaseMaterial'
base = mesh.uv_layers['BaseMaterial']
light = mesh.uv_layers.new(name='LightMap')
for i, row in enumerate(base.data): row.uv = (.15 + i*.015, .23 + i*.007)
for row in light.data: row.uv = (.3, .4)
original = [tuple(row.uv) for row in base.data]
active_layer = mesh.uv_layers.active.name
mat = bpy.data.materials.new('LiveUVMaterial')
mesh.materials.append(mat)
mesh.materials.append(bpy.data.materials.new('Other slot'))
mesh.polygons[0].material_index = 1
first.active_material_index = 0
second = bpy.data.objects.new('Second selected', mesh)
control = bpy.data.objects.new('Unselected shared mesh', mesh)
for obj in (second, control): bpy.context.collection.objects.link(obj)
second.select_set(True)
affected = {i for face in mesh.polygons if face.material_index == 0 for i in face.loop_indices}

def check(obj, factor):
    for i, row in enumerate(obj.data.uv_layers['BaseMaterial'].data):
        expected = tuple(.5+(v-.5)*factor for v in original[i]) if i in affected else original[i]
        assert max(abs(x-y) for x,y in zip(row.uv,expected)) < 1e-6
    assert all(max(abs(x-y) for x,y in zip(row.uv,(.3,.4))) < 1e-6 for row in obj.data.uv_layers['LightMap'].data)

for repeat in (2., 3., .5, 2.17):
    bpy.context.scene.mtb_uv_scale = repeat  # No apply operator.
    assert abs(bpy.context.scene.mtb_uv_scale-repeat) < 1e-6
    for obj in (first, second): check(obj, repeat)
    check(control, 1.)
assert first.data != second.data != control.data
assert first.data.uv_layers.active.name == active_layer  # no layer-selection side effects
# Export the real edited mesh through Blender FBX, then read it back.
bpy.ops.object.select_all(action='DESELECT')
first.select_set(True)
expected = [tuple(row.uv) for row in first.data.uv_layers['BaseMaterial'].data]
fbx = a.output/'live-uv.fbx'
bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=True, object_types={'MESH'}, add_leaf_bones=False)
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(fbx))
imported = next(obj for obj in bpy.data.objects if obj not in before and obj.type == 'MESH')
actual = [tuple(row.uv) for row in imported.data.uv_layers['BaseMaterial'].data]
assert len(actual) == len(expected)
assert max(abs(x-y) for a,b in zip(actual, expected) for x,y in zip(a,b)) < 1e-5
bpy.data.objects.remove(imported, do_unlink=True)
for obj in bpy.context.view_layer.objects: obj.select_set(False)
first.select_set(True)
second.select_set(True)
bpy.context.view_layer.objects.active = first
blend = a.output/'live-uv.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
first = bpy.data.objects['LiveUV']
second = bpy.data.objects['Second selected']
control = bpy.data.objects['Unselected shared mesh']
assert abs(bpy.context.scene.mtb_uv_scale-2.17) < 1e-6
assert bpy.ops.tm_materials_toolbox.scale_uv() == {'FINISHED'}
for obj in (first, second, control): check(obj, 1.)
assert all(uv.BACKUP not in obj.data for obj in (first, second))
assert bpy.context.scene.mtb_uv_scale == 1.
# Other material slots get separate baselines and survive restoring one slot.
first.active_material_index = 1
bpy.context.scene.mtb_uv_scale = 4.
first.active_material_index = 0
assert bpy.context.scene.mtb_uv_scale == 1.
bpy.context.scene.mtb_uv_scale = 2.
assert bpy.ops.tm_materials_toolbox.scale_uv() == {'FINISHED'}
first.active_material_index = 1
assert bpy.context.scene.mtb_uv_scale == 4.
assert bpy.ops.tm_materials_toolbox.scale_uv() == {'FINISHED'}
check(first, 1.)
# Refuse restoration into changed topology rather than indexing wrong loops.
first.active_material_index = 0
bpy.context.scene.mtb_uv_scale = 2.
first.data.polygons[0].material_index = 0
try: uv.edit(first, None)
except ValueError as error: assert 'assignments changed' in str(error)
else: raise AssertionError('Changed face assignments were not detected')
receipt = dict(passed=True, live_property_without_apply=True, absolute_not_cumulative=True,
    selected_meshes=True, shared_mesh_isolated=True, inactive_faces_unchanged=True,
    lightmap_unchanged=True, actual_fbx_roundtrip=True, save_reopen_restore=True,
    per_slot_factors=True, changed_face_assignments_refused=True, game_tested=False)
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('LIVE_UV_SCALE_PASSED',json.dumps(receipt))
if not a.addon_module: s.unregister()
