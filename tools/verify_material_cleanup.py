"""Native regression checks for canonical material reuse and bounded deletion."""
import argparse,json,sys
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
toolbox.register();w=toolbox.workflow;scene=bpy.context.scene
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_RoadTech_asset']
original=dst.materials[0]
def mesh(name,material,data=None):
    data=data or bpy.data.meshes.new(name)
    if not data.materials:data.materials.append(material)
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);return obj
first=mesh('Original',original)
coloured=original.copy();coloured_name=coloured.name
toolbox.settings.preview_palette(coloured,'Green','classic')
coloured_obj=mesh('Coloured duplicate',coloured)
duplicates=[]
for index in range(3):
    duplicate=original.copy();duplicate.use_fake_user=True
    duplicates.append(duplicate.name);mesh('Duplicate '+str(index),duplicate)
different=original.copy();different['useColor']=True;different['surfaceColor']=(.123,.456,.789,1.0);different.diffuse_color=(.123,.456,.789,1)
different_name=different.name;special=mesh('Different',different)
# Exact copy-chain scenario: original plus .001/.002/.003 copies all merge.
copy_names=[]
copy_objs=[]
for index in range(3):
    copy=original.copy();copy.name=f'TM_RoadTech_asset.{index+1:03d}';copy.use_fake_user=True
    copy_names.append(copy.name);copy_objs.append(mesh('Copy '+str(index),copy))
# A hidden mesh DATA reference must not retain an otherwise unused duplicate.
hidden=original.copy();hidden_name=hidden.name;override=mesh('Override',hidden)
override.material_slots[0].link='OBJECT';override.material_slots[0].material=original.copy()
override_name=override.active_material.name
scene.mtb_palette_scope='SCENE'
replaced,skipped=w.consolidate(bpy.context)
special_after=bpy.data.materials.get(different_name);print('REPLACED',replaced,skipped)
assert replaced>=4 and not skipped
assert all(obj.active_material==original for obj in scene.objects if obj.type=='MESH' and obj!=special and obj.name not in ('Cube','Coloured duplicate') and obj.material_slots)
assert all(bpy.data.materials.get(name) is None for name in duplicates+[override_name])
assert all(obj.active_material==original for obj in copy_objs)
assert all(bpy.data.materials.get(name) is None for name in copy_names)
assert bpy.data.materials.get('TM_RoadTech_asset')==original
# Hidden duplicate references in these meshes are repaired too.
assert bpy.data.materials.get(hidden_name) is None
assert special.active_material==different and bpy.data.materials.get(different_name)==different
# Canonical material outside the selected scope still serves as the target.
duplicate=original.copy();name=duplicate.name
selected=mesh('Selected only',duplicate)
outside=mesh('Outside selection',duplicate,selected.data)
for obj in scene.objects:obj.select_set(False)
selected.select_set(True);bpy.context.view_layer.objects.active=selected
scene.mtb_palette_scope='SELECTED';w.consolidate(bpy.context)
assert selected.active_material==original and outside.active_material==duplicate
assert bpy.data.materials.get(name)==duplicate
outside.select_set(True);w.consolidate(bpy.context)
assert outside.active_material==original and bpy.data.materials.get(name) is None
assert selected.data.materials[0]==original
# If the original is missing, a surviving local copy takes its canonical name.
missing=bpy.data.materials.new('Missing_asset.001');only=mesh('Missing original',missing)
scene.mtb_palette_scope='SCENE';w.consolidate(bpy.context)
assert only.active_material.name=='Missing_asset'
# Unrelated orphans, even numbered ones, are outside this targeted cleanup.
orphan=bpy.data.materials.new('KeepMe.001');w.consolidate(bpy.context)
assert bpy.data.materials.get('KeepMe.001')==orphan
a.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'cleanup.blend'))
bpy.ops.wm.open_mainfile(filepath=str(a.output/'cleanup.blend'),load_ui=False)
assert bpy.data.objects['Selected only'].active_material.name=='TM_RoadTech_asset'
toolbox.unregister()
(a.output/'verification.json').write_text(json.dumps(dict(passed=True,canonical_original=True,unused_numbered_copies_removed=True,different_settings_retained=True,selection_boundary_shared_mesh=True,hidden_data_references_repaired=True,unrelated_orphans_retained=True,missing_original_renamed=True,save_reopen=True),indent=2),encoding='utf-8')
print('MATERIAL_CLEANUP_PASSED')
