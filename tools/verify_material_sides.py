"""Exercise reversible native-side preview and real Eevee backface visibility."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import addon_utils
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
pkg=addon_utils.enable('materials_toolbox',default_set=True);assert pkg
s=pkg.sidedness;prefs=pkg.panel_focus.preferences(bpy.context)
assert not prefs.preview_game_sides
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
with bpy.context.temp_override(area=area):
    area.spaces.active.shading.type = 'SOLID'
    assert not s.viewport_uses_material_culling(bpy.context)
    assert bpy.ops.tm_materials_toolbox.sides_material_preview() == {'FINISHED'}
    assert area.spaces.active.shading.type == 'MATERIAL'
    assert s.viewport_uses_material_culling(bpy.context)
records=s.audit()['materials']
one=next(r for r in records.values() if r['name']=='TM_RoadTech_asset')
two=next(r for r in records.values() if r['two_sided'] is True)
unknown=next(r for r in records.values() if r['two_sided'] is None)
assert one['two_sided'] is False

def material(name,rule,initial):
    m=bpy.data.materials.new(name);m.use_nodes=True;m['tm_asset_id']=rule['id'];m.use_backface_culling=initial
    return m

one_m=material('Renamed front-only sample',one,False)
two_m=material('Renamed two-sided sample',two,True)
unknown_m=material('Unknown sample',unknown,True)
bpy.ops.mesh.primitive_plane_add()
ob=bpy.context.object
for m in (one_m,two_m,unknown_m):ob.data.materials.append(m)
graphs={m.name: [(n.name,n.type) for n in m.node_tree.nodes] for m in ob.data.materials}
prefs.preview_game_sides=True
assert one_m.use_backface_culling and not two_m.use_backface_culling
assert unknown_m.use_backface_culling and s.BACKUP not in unknown_m
assert one_m[s.BACKUP] is False and two_m[s.BACKUP] is True
assert 'archived native shader' in s.MTB_OT_sides_info.description(bpy.context,None)
added=material('Newly dropped material',one,False);ob.data.materials.append(added);s.tick()
assert added.use_backface_culling
prefs.preview_game_sides=False
assert not one_m.use_backface_culling and two_m.use_backface_culling
assert not added.use_backface_culling
assert all(s.BACKUP not in m for m in ob.data.materials)
assert graphs=={m.name:[(n.name,n.type) for n in m.node_tree.nodes] for m in list(ob.data.materials)[:3]}
# Explicit native link overrides must not reuse an old asset rule.
one_m['MAT_PROPS_AS_JSON']=json.dumps(dict(link='UnresolvedCustomLink'))
prefs.preview_game_sides=True
assert not one_m.use_backface_culling and s.BACKUP not in one_m
del one_m['MAT_PROPS_AS_JSON'];s.refresh(True)
assert one_m.use_backface_culling
one_m['MAT_PROPS_AS_JSON']=json.dumps(dict(link='',isLibraryMaterial=True))
s.refresh(True)
assert not one_m.use_backface_culling and s.BACKUP not in one_m
del one_m['MAT_PROPS_AS_JSON'];s.refresh(True)
assert one_m.use_backface_culling
# Legacy generic model defaults must not upgrade preview-only assets to known.
preview_rule=next(r for r in records.values() if r.get('binding')=='native' and not r.get('export_link'))
preview=material(preview_rule['name'],preview_rule,False)
preview['MAT_PROPS_AS_JSON']=json.dumps(dict(model='TDSN',isLibraryMaterial=False,link=''))
ob.data.materials.append(preview);s.refresh(True)
assert s.record(preview)['two_sided'] is None
assert not preview.use_backface_culling and s.BACKUP not in preview

# Read-only linked material remains untouched.
fixture=a.output/'linked-fixture.blend'
bpy.data.libraries.write(str(fixture),{one_m})
with bpy.data.libraries.load(str(fixture),link=True) as (src,dst):dst.materials=[one_m.name]
linked=dst.materials[0];ob.data.materials.append(linked)
linked_before=linked.use_backface_culling
s.refresh(True)
assert linked.use_backface_culling==linked_before

# Test the Blender flag itself with a bright surface viewed from its back.
prefs.preview_game_sides=False
for obj in list(bpy.data.objects):
    if obj!=ob:bpy.data.objects.remove(obj,do_unlink=True)
ob.data.materials.clear();ob.data.materials.append(one_m)
t=one_m.node_tree;t.nodes.clear()
em=t.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(1,.15,.02,1)
out=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(em.outputs[0],out.inputs['Surface'])
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=scene.render.resolution_y=64;scene.render.resolution_percentage=100
scene.world.color=(0,0,0);scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
camdata=bpy.data.cameras.new('Backface check');cam=bpy.data.objects.new('Backface check',camdata);scene.collection.objects.link(cam)
scene.camera=cam;cam.location=(0,0,-4);cam.rotation_euler=((Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler())
camdata.type='ORTHO';camdata.ortho_scale=3

def render(label):
    scene.render.filepath=str(a.output/(label+'.png'));bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    values=list(image.pixels[:]);bpy.data.images.remove(image)
    return sum(values[i] for i in range(0,len(values),4))/4096

visible=render('back-original')
prefs.preview_game_sides=True
hidden=render('back-native-one-sided')
one_m['tm_asset_id']=two['id'];s.refresh(True)
both=render('back-native-two-sided')
assert visible>.1 and hidden<visible*.1 and both>visible*.9,(visible,hidden,both)
one_m['tm_asset_id']=one['id'];s.refresh(True)
assert one_m.use_backface_culling
# Working-file save/reopen retains the original flag for restoration.
bpy.context.preferences.filepaths.save_version=0
working=a.output/'enabled-preview.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(working))
prefs.preview_game_sides=False
bpy.ops.wm.open_mainfile(filepath=str(working),load_ui=False)
one_m=bpy.data.materials['Renamed front-only sample']
assert not one_m.use_backface_culling and s.BACKUP not in one_m
prefs.preview_game_sides=True
assert one_m.use_backface_culling
# Unregister and file reload must restore the captured original flag.
addon_utils.disable('materials_toolbox',default_set=True)
assert not one_m.use_backface_culling and s.BACKUP not in one_m
assert s.loaded not in bpy.app.handlers.load_post and not bpy.app.timers.is_registered(s.tick)
a.output.joinpath('verification.json').write_text(json.dumps(dict(passed=True,
    one_sided=True,two_sided=True,unknown_unchanged=True,linked_unchanged=True,
    new_material_detected=True,changed_binding_not_misclassified=True,
    restore_and_unregister=True,save_reopen_restore=True,eevee_backface_render=dict(original=visible,one_sided=hidden,two_sided=both)),indent=2))
print('NATIVE_SIDEDNESS_PREVIEW_VERIFIED',flush=True)
