"""Exercise scene-wide palette choice and per-selection slots in native Blender."""
import argparse
import json
from pathlib import Path
import sys
import bpy

p=argparse.ArgumentParser()
p.add_argument('--library',required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
toolbox.register()
s=toolbox.settings
scene=bpy.context.scene
with bpy.data.libraries.load(a.library,link=True) as (src,dst):
    dst.materials=['TM_RoadTech_asset','TM_RoadIce_asset']
sources=list(dst.materials)
objects=[]
for index in range(3):
    mesh=bpy.data.meshes.new('Palette test')
    mesh.materials.append(sources[0]);mesh.materials.append(sources[1])
    obj=bpy.data.objects.new('Palette test '+str(index),mesh)
    scene.collection.objects.link(obj);objects.append(obj)
bpy.context.view_layer.update()
assert not scene.mtb_palette_chosen
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Green',variant='classic')=={'CANCELLED'}
assert bpy.ops.tm_materials_toolbox.choose_palette(variant='classic')=={'FINISHED'}
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Green',variant='classic')=={'FINISHED'}
assert all(slot.material['_mtb_palette_slot']=='Green' for obj in objects for slot in obj.material_slots)
scene.mtb_palette_scope='SELECTED'
for obj in bpy.context.view_layer.objects:obj.select_set(False)
objects[0].select_set(True)
bpy.context.view_layer.objects.active=objects[0]
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Blue',variant='classic')=={'FINISHED'}
assert objects[0].active_material!=objects[1].active_material
assert objects[1].active_material['_mtb_palette_slot']=='Green'
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Red',variant='stunt')=={'CANCELLED'}
assert scene.mtb_palette_variant=='classic'
count=len(bpy.data.materials)
assert bpy.ops.tm_materials_toolbox.choose_palette(variant='stunt')=={'FINISHED'}
assert scene.mtb_palette_scope=='SELECTED'
assert len(bpy.data.materials)==count
for index,obj in enumerate(objects):
    for slot in obj.material_slots:
        material=slot.material
        assert material['_mtb_palette_slot']==('Blue' if index==0 else 'Green')
        assert material['_mtb_palette_variant']=='stunt'
        expected=s.palette_rgb(s.record(material),material['_mtb_palette_slot'],'stunt')
        for socket,kind in toolbox.masks.controls(material):
            if kind.startswith('color'):assert all(abs(x-y)<1e-6 for x,y in zip(socket.default_value[:3],expected[:3]))
scene.mtb_palette_colorblind=True
assert scene.mtb_palette_variant=='stunt_colorblind'
# An unsupported adapter makes the complete palette switch fail without changes.
broken=objects[0].active_material
original_prepare=toolbox.masks.prepare
def fail_one(material):
    if material.get('tm_asset_id')==broken.get('tm_asset_id'):return []
    return original_prepare(material)
toolbox.masks.prepare=fail_one
before=[slot.material.as_pointer() for obj in objects for slot in obj.material_slots]
try:
    try:result=bpy.ops.tm_materials_toolbox.choose_palette(variant='classic')
    except RuntimeError:result={'CANCELLED'}
    assert result=={'CANCELLED'}
finally:toolbox.masks.prepare=original_prepare
assert scene.mtb_palette_variant=='stunt_colorblind'
assert before==[slot.material.as_pointer() for obj in objects for slot in obj.material_slots]
scene.mtb_palette_scope='SCENE'
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Red',variant='stunt_colorblind')=={'FINISHED'}
assert all(slot.material['_mtb_palette_slot']=='Red' for obj in objects for slot in obj.material_slots)
assert all(s.BACKUP not in m and m.library for m in sources)
a.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'scene-palette.blend'))
bpy.ops.wm.open_mainfile(filepath=str(a.output/'scene-palette.blend'),load_ui=False)
assert bpy.context.scene.mtb_palette_chosen and bpy.context.scene.mtb_palette_variant=='stunt_colorblind'
assert bpy.ops.tm_materials_toolbox.palette_preview(restore=True)=={'FINISHED'}
assert all('_mtb_palette_slot' not in slot.material for obj in bpy.context.scene.objects if obj.type=='MESH' for slot in obj.material_slots)
toolbox.unregister()
(a.output/'verification.json').write_text(json.dumps(dict(passed=True,one_palette_per_scene=True,selection_slots_preserved=True,scene_colour_unifies=True,palette_switch_atomic=True,no_material_growth=True,colorblind_and_save_reopen=True,source_unchanged=True),indent=2),encoding='utf-8')
print('SCENE_PALETTE_PASSED')
