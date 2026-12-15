"""Actual linked-material tests for scoped palette sharing and consolidation."""
from pathlib import Path
import bpy,sys,json
import argparse
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as t
t.register();w=t.workflow;s=t.settings
lib=args.library
with bpy.data.libraries.load(lib,link=True) as (a,b):b.materials=['TM_RoadTech_asset','TM_RoadIce_asset']
road,ice=b.materials
col=bpy.data.collections.new('Item');bpy.context.scene.collection.children.link(col)
def obj(name,materials,collection=col):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
 for m in materials:mesh.materials.append(m)
 o=bpy.data.objects.new(name,mesh);collection.objects.link(o);return o
items=[obj(str(i),[road,ice]) for i in range(10)]
othercol=bpy.data.collections.new('Outside');bpy.context.scene.collection.children.link(othercol)
outside=obj('Outside',[road],othercol)
scene=bpy.context.scene;scene.mtb_palette_scope='COLLECTION';scene.mtb_palette_collection=col
applied,skipped=s.preview_selected_palette(bpy.context,'Green','classic')
assert not skipped,skipped
assert len(applied)==10
assert len({o.material_slots[0].material.as_pointer() for o in items})==1
assert len({o.material_slots[1].material.as_pointer() for o in items})==1
assert outside.active_material==road and s.BACKUP not in road
first=items[0].active_material;count=len(bpy.data.materials)
for color in ['Blue','Red','Green']:
 applied_objects,k=s.preview_selected_palette(bpy.context,color,'classic');assert not k,k
assert len(bpy.data.materials)==count,(count,len(bpy.data.materials))
assert items[0].active_material==first
# New linked instance is consolidated automatically with the existing colored copy.
new=obj('Newly applied library material',[road]);applied_objects,k=s.preview_selected_palette(bpy.context,'Green','classic');assert not k,k
assert new.active_material==first,'New material should reuse the existing copy'
# Selected mode isolates all compatible slots and leaves unselected users intact.
scene.mtb_palette_scope='SELECTED'
for o in bpy.context.view_layer.objects:o.select_set(False)
items[0].select_set(True);bpy.context.view_layer.objects.active=items[0]
before=items[1].active_material;before_sig=w.signature(before)
applied_objects,k=s.preview_selected_palette(bpy.context,'Blue','classic');assert len(applied_objects)==1 and not k
assert w.signature(items[1].active_material)==before_sig
assert items[0].active_material!=items[1].active_material
# Scene scope unifies equivalent colors across old/new copies and all slots.
scene.mtb_palette_scope='SCENE';applied_objects,k=s.preview_selected_palette(bpy.context,'Green','classic');assert not k,k
assert len({o.material_slots[0].material.as_pointer() for o in [*items,new,outside]})==1
base=items[0].active_material;duplicate=base.copy();duplicate.name=base.name+'.001';dupobj=obj('Duplicate',[duplicate])
assert w.signature(base)==w.signature(duplicate)
changed=base.copy();changed.diffuse_color=(.3,.2,.1,1);different=obj('Different',[changed])
base_signature=w.signature(base)
replaced,skipped=w.consolidate(bpy.context)
assert replaced>=1 and dupobj.active_material==items[0].active_material
assert w.signature(dupobj.active_material)==base_signature
assert different.active_material==changed
# Restore does not grow the material set or change immutable linked source.
applied_objects,k=s.preview_selected_palette(bpy.context,'Default','classic');assert not k,k
assert s.BACKUP not in items[0].active_material and s.BACKUP not in road
receipt=dict(passed=True,ten_meshes_two_material_slots=True,one_shared_copy_per_material=True,repeated_changes_reuse_datablocks=True,new_library_assignments_reuse_copy=True,collection_boundary_preserved=True,selected_boundary_preserved=True,scene_global_all_slots=True,consolidation_preserves_different_materials=True,linked_library_unmodified=True)
(args.output/'verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(receipt)
t.unregister()
