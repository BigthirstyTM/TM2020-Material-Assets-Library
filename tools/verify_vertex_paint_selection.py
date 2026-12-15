"""Selected-face/vertex edits, RGB isolation, and topology-aware reset."""
import bpy,sys,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
bpy.ops.wm.read_factory_settings(use_empty=True);toolbox.register()
a=toolbox.vertex_alpha_tools;r=toolbox.vertex_rgb_tools
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.mesh.primitive_cube_add();ob=bpy.context.object
layer=ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
original=np.array([(.15,.4,.7,.2+p.index*.1) for p in ob.data.polygons for i in p.loop_indices],dtype=np.float32)
layer.data.foreach_set('color',original.ravel())
for p in ob.data.polygons:p.select=p.index==2
for v in ob.data.vertices:v.select=False
bpy.context.tool_settings.mesh_select_mode=(False,False,True)
bpy.context.scene.mtb_vertex_alpha_scope='MATERIAL'
bpy.ops.object.mode_set(mode='EDIT');bpy.context.scene.mtb_vertex_alpha_target=33
assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='FILL',selection_only=True)=={'FINISHED'}
assert ob.mode=='EDIT';bpy.ops.object.mode_set(mode='OBJECT')
v=a.color_values(ob.data);indices=a.corner_indices(ob.data,[2]);rest=[i for i in range(len(v)) if i not in indices]
assert np.allclose(v[indices,3],.33) and np.array_equal(v[rest],original[rest]) and np.array_equal(v[:,:3],original[:,:3])
# A preset in Edit Mode also respects selection despite an old MATERIAL scope.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=0)
assert ob.mode=='EDIT';bpy.ops.object.mode_set(mode='OBJECT');assert np.all(a.color_values(ob.data)[indices,3]==0)
assert np.array_equal(a.color_values(ob.data)[rest],original[rest])
# RGB picker has no implicit fill. Explicit selected-vertex fill affects corners
# of that vertex only, keeping every other RGB and all alpha values.
for p in ob.data.polygons:p.select=False
for vertex in ob.data.vertices:vertex.select=vertex.index==0
bpy.context.tool_settings.mesh_select_mode=(True,False,False)
before=a.color_values(ob.data).copy();bpy.context.scene.mtb_vertex_rgb_color=(.9,.3,.1)
assert np.array_equal(before,a.color_values(ob.data))
bpy.ops.tm_materials_toolbox.vertex_rgb(action='FILL',selection_only=True)
after=a.color_values(ob.data);ids=a.scope_indices(ob.data,'VERTICES',[]);others=[i for i in range(len(after)) if i not in ids]
assert np.allclose(after[ids,:3],(.9,.3,.1)) and np.array_equal(after[others],before[others]) and np.array_equal(after[:,3],before[:,3])
# New snapshots use interpolating non-colour attributes. Subdivision must retain
# a restorable original instead of rejecting every topology change.
a.record_current_original(ob);a.write_alpha(ob,'OBJECT',.9);r.write_rgb(ob,'OBJECT',(.01,.02,.03))
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.subdivide();bpy.ops.object.mode_set(mode='OBJECT')
expected_alpha=a.original_values(ob.data,json.loads(ob.data[a.ORIGINAL]),a.ORIGINAL_ALPHA,'alpha')
expected_rgb=a.original_values(ob.data,json.loads(ob.data[r.ORIGINAL]),r.ORIGINAL_ATTRIBUTE,'rgb',3)
name=ob.name;bpy.ops.wm.save_as_mainfile(filepath=str(out/'topology-reset.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'topology-reset.blend'),load_ui=False);ob=bpy.data.objects[name];bpy.context.view_layer.objects.active=ob
a.reset_original(ob,'OBJECT');r.reset_original(ob,'OBJECT')
assert np.allclose(a.color_values(ob.data)[:,3],expected_alpha) and np.allclose(a.color_values(ob.data)[:,:3],expected_rgb)
assert len(ob.data.color_attributes)==1 and ob.data.color_attributes.active_color.name=='Color'
# Missing backups from older releases still cannot invent original values.
ob.data.attributes.remove(ob.data.attributes[r.ORIGINAL_ATTRIBUTE]);before=a.color_values(ob.data).copy()
try:r.reset_original(ob,'OBJECT')
except ValueError as error:assert 'older backup' in str(error)
else:raise AssertionError('Invalid legacy snapshot accepted')
assert np.array_equal(before,a.color_values(ob.data))
a.record_current_original(ob);r.write_rgb(ob,'OBJECT',(0,0,0));r.reset_original(ob,'OBJECT')
assert np.array_equal(before,a.color_values(ob.data))
ob.mtb_vertex_paint_edges=True;assert ob.show_wire and ob.show_all_edges
ob.mtb_vertex_paint_edges=False;assert not ob.show_wire
# Channel buttons follow verified capabilities even with a stored choice from
# the previous material. Unknown authored graphs may expose both channels.
hill=bpy.data.materials.new('TM_DecoHill2_asset');fx=bpy.data.materials.new('TM_Boost_TriggerFX_asset')
ob.data.materials.append(hill);ob.data.materials.append(fx)
bpy.context.scene.mtb_vertex_paint_channel='RGB';ob.active_material_index=0
assert a.available_channels(hill)==['ALPHA'] and a.selected_channel(bpy.context)=='ALPHA'
ob.active_material_index=1;assert a.available_channels(fx)==['RGB'] and a.selected_channel(bpy.context)=='RGB'
both=bpy.data.materials.new('Authored RGB and Alpha');both.use_nodes=True;t=both.node_tree
c=t.nodes.new('ShaderNodeVertexColor');c.layer_name='Color';p=t.nodes['Principled BSDF'];t.links.new(c.outputs['Color'],p.inputs['Base Color']);t.links.new(c.outputs['Alpha'],p.inputs['Alpha'])
assert a.available_channels(both)==['ALPHA','RGB']
bpy.context.scene.mtb_vertex_paint_channel='AUTO' # Legacy hot-update token.
assert a.selected_channel(bpy.context)=='RGB' and 'AUTO' not in a.available_channels(fx)
toolbox.unregister()
(out/'verification.json').write_text(json.dumps(dict(selected_face_fill=True,edit_mode_preserved=True,presets_respect_edit_selection=True,selected_vertex_rgb=True,picker_does_not_fill=True,independent_channels=True,subdivision_reset=True,save_reopen=True,legacy_guard=True,explicit_new_baseline=True,no_extra_color_channels=True),indent=2))
print('VERTEX_PAINT_SELECTION_AND_TOPOLOGY_RESET_PASSED')
