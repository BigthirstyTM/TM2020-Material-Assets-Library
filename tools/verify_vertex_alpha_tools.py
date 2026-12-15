"""Integration checks for material-scoped, exportable vertex-alpha editing."""
import bpy,sys,json,argparse
import numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--library',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);repo=Path(__file__).resolve().parents[1];sys.path.insert(0,str(repo));import materials_toolbox as toolbox
bpy.ops.wm.read_factory_settings(use_empty=True);toolbox.register();t=toolbox.vertex_alpha_tools
with bpy.data.libraries.load(str(a.library),link=False) as (src,dst):dst.materials=['TM_BlueBay_DecoHill2_asset','TM_BlueBay_TransitionToLand_asset','TM_BlueBay_CliffPxz_asset','TM_GlassWaterWall_asset']
hill,transition,projected,water=dst.materials
assert t.alpha_connected(hill) and t.alpha_connected(transition) and not t.alpha_connected(projected)
assert t.native_support(hill) is True
bpy.ops.mesh.primitive_cube_add();ob=bpy.context.object;ob.data.materials.append(hill);ob.data.materials.append(transition)
for poly in ob.data.polygons:poly.material_index=poly.index%2
other=ob.copy();other.data=ob.data;bpy.context.collection.objects.link(other);original_mesh=ob.data
original_layer=original_mesh.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for i,item in enumerate(original_layer.data):item.color=(.13+i*.01,.3,.7,.8)
original= t.color_values(original_mesh).copy();other_attribute=original_mesh.color_attributes.new(name='Other',type='FLOAT_COLOR',domain='CORNER')
for item in other_attribute.data:item.color=(.25,.5,.75,.4)
other_values=np.array([x.color[:] for x in other_attribute.data]);bpy.context.scene.mtb_vertex_alpha_scope='MATERIAL'
assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=0)=={'FINISHED'}
assert ob.data!=original_mesh and other.data==original_mesh
values=t.color_values(ob.data);indices=t.corner_indices(ob.data,t.face_indices(ob,'MATERIAL'));untouched=np.array([i for i in range(len(ob.data.loops)) if i not in set(indices)])
assert np.array_equal(values[:,:3],original[:,:3]);assert np.all(values[indices,3]==0);assert np.array_equal(values[untouched,3],original[untouched,3]);assert np.array_equal(t.color_values(other.data),original)
assert np.allclose([x.color[:] for x in ob.data.color_attributes['Other'].data],other_values)
assert ob.data.color_attributes['Color'].domain=='CORNER' and ob.data.color_attributes['Color'].data_type=='FLOAT_COLOR'
assert ob.data.color_attributes.active_color.name=='Color' and ob.data.color_attributes.render_color_index==ob.data.color_attributes.find('Color')
assert ob[toolbox.vertex_alpha.PROPERTY]==1
ob.mtb_vertex_alpha_percent=37.5;assert abs(ob.mtb_vertex_alpha_percent-37.5)<1e-5;assert np.allclose(t.color_values(ob.data)[indices,3],.375)
assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='INVERT')=={'FINISHED'};assert np.allclose(t.color_values(ob.data)[indices,3],.625)
# Selected-face scope can edit across material boundaries, with no shared-corner leak.
for poly in ob.data.polygons:poly.select=poly.index in {0,1}
bpy.context.scene.mtb_vertex_alpha_scope='SELECTED';before=t.color_values(ob.data).copy();assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=.5)=={'FINISHED'};selected=t.corner_indices(ob.data,[0,1]);assert np.all(t.color_values(ob.data)[selected,3]==.5)
remaining=np.array([i for i in range(len(ob.data.loops)) if i not in set(selected)]);assert np.array_equal(t.color_values(ob.data)[remaining],before[remaining])
# Native alpha-only brush, correct material mask and unchanged user's original brush.
bpy.context.scene.mtb_vertex_alpha_scope='MATERIAL';original_selection=[poly.select for poly in ob.data.polygons];old_mask=ob.data.use_paint_mask
bpy.ops.object.mode_set(mode='VERTEX_PAINT');old_brush=bpy.context.tool_settings.vertex_paint.brush;old_blend=old_brush.blend
assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='ZERO')=={'FINISHED'};brush=bpy.context.tool_settings.vertex_paint.brush;assert brush.get(t.BRUSH_TAG) and brush.blend=='ERASE_ALPHA';assert old_brush.blend==old_blend
assert ob.data.use_paint_mask and all(poly.select==(poly.material_index==0) for poly in ob.data.polygons)
bpy.context.scene.mtb_vertex_alpha_scope='OBJECT';assert not ob.data.use_paint_mask
bpy.context.scene.mtb_vertex_alpha_scope='MATERIAL';assert ob.data.use_paint_mask and all(poly.select==(poly.material_index==0) for poly in ob.data.polygons)
assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='ONE')=={'FINISHED'};assert bpy.context.tool_settings.vertex_paint.brush.blend=='ADD_ALPHA'
assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='EXIT')=={'FINISHED'};assert ob.mode=='OBJECT';assert [poly.select for poly in ob.data.polygons]==original_selection and ob.data.use_paint_mask==old_mask;assert t.PAINT_STATE not in ob
# New layer starts at native opaque default, not Blender's zero-alpha default.
bpy.ops.mesh.primitive_plane_add();fresh=bpy.context.object;fresh.data.materials.append(hill);assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='PREPARE')=={'FINISHED'};assert np.all(t.color_values(fresh.data)==1)
# Inactive alpha node must not produce a false support result; group sockets are traced precisely.
assert not t.alpha_connected(projected)
# Preserve active RGB when preparing a canonical Color layer from another name.
bpy.ops.mesh.primitive_plane_add();rgb_only=bpy.context.object
rgb_layer=rgb_only.data.color_attributes.new(name='Painted RGB',type='FLOAT_COLOR',domain='POINT')
for item in rgb_layer.data:item.color=(.2,.4,.6,.1)
rgb_only.data.color_attributes.active_color=rgb_layer
t.prepare(rgb_only,'OBJECT');assert np.allclose(t.color_values(rgb_only.data),(.2,.4,.6,1))
assert np.allclose([x.color[:] for x in rgb_only.data.color_attributes['Painted RGB'].data],(.2,.4,.6,.1))
# Older manual-alpha graphs are adapted only on this object's material copy.
bpy.ops.mesh.primitive_plane_add();legacy=bpy.context.object;legacy.data.materials.append(water)
neighbor=legacy.copy();neighbor.data=legacy.data.copy();bpy.context.collection.objects.link(neighbor)
groups=[n for n in water.node_tree.nodes if n.type=='GROUP' and 'Use painted vertex alpha' in n.inputs];assert groups and any(n.inputs['Use painted vertex alpha'].default_value==0 for n in groups)
bpy.context.scene.mtb_vertex_alpha_scope='OBJECT';t.write_alpha(legacy,'OBJECT',.5)
assert legacy.active_material!=water and neighbor.active_material==water
assert all(n.inputs['Use painted vertex alpha'].default_value==1 for n in legacy.active_material.node_tree.nodes if n.type=='GROUP' and 'Use painted vertex alpha' in n.inputs)
assert any(n.inputs['Use painted vertex alpha'].default_value==0 for n in groups)
# Creating/converting Color while already painting safely rebuilds paint data.
bpy.ops.mesh.primitive_plane_add();paint_fresh=bpy.context.object
point=paint_fresh.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for item in point.data:item.color=(.2,.4,.6,.8)
bpy.ops.object.mode_set(mode='VERTEX_PAINT');t.write_alpha(paint_fresh,'OBJECT',.3);assert paint_fresh.mode=='VERTEX_PAINT';assert paint_fresh.data.color_attributes['Color'].domain=='CORNER';assert np.allclose(t.color_values(paint_fresh.data)[:,3],.3)
bpy.ops.object.mode_set(mode='OBJECT')
# Zero selected faces must not allocate a Color layer or edit an existing one.
bpy.ops.mesh.primitive_plane_add();empty=bpy.context.object
for poly in empty.data.polygons:poly.select=False
bpy.context.scene.mtb_vertex_alpha_scope='SELECTED';assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=0)=={'CANCELLED'};assert empty.data.color_attributes.get('Color') is None
# Edit selection is flushed before an explicit preset operation.
bpy.context.view_layer.objects.active=fresh;fresh.select_set(True);empty.select_set(False);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=.25)=={'FINISHED'};assert fresh.mode=='EDIT';bpy.ops.object.mode_set(mode='OBJECT');assert np.all(t.color_values(fresh.data)[:,3]==.25)
# Confirm the operators participate in real Blender undo/redo snapshots.
fresh_name=fresh.name
bpy.context.preferences.edit.use_global_undo=True
bpy.ops.ed.undo_push(message='Alpha before preset')
bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=.9)
bpy.ops.ed.undo_push(message='Alpha after preset')
bpy.ops.ed.undo()
fresh=bpy.data.objects[fresh_name];assert np.all(t.color_values(fresh.data)[:,3]==.25)
bpy.ops.ed.redo()
fresh=bpy.data.objects[fresh_name];assert np.allclose(t.color_values(fresh.data)[:,3],.9)
a.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'vertex-alpha-tool-test.blend'))
toolbox.unregister();toolbox.register()
bpy.ops.wm.open_mainfile(filepath=str(a.output/'vertex-alpha-tool-test.blend'),load_ui=False)
fresh=bpy.data.objects[fresh_name];assert np.allclose(t.color_values(fresh.data)[:,3],.9)
assert hasattr(bpy.types.Object,'mtb_vertex_alpha_percent');toolbox.unregister()
(a.output/'verification.json').write_text(json.dumps(dict(material_scope=True,rgb_preserved=True,shared_mesh_isolated=True,other_attributes_preserved=True,point_byte_conversion=True,slider=True,invert=True,selected_faces=True,native_brush_alpha_only=True,brush_preserved=True,paint_mask_restored=True,prepare_native_default=True,legacy_material_isolated=True,conversion_while_painting=True,empty_selection=True,edit_mode=True,undo_redo=True,save_reopen=True),indent=2));print('VERTEX_ALPHA_TOOLS_INTEGRATION_PASSED',flush=True)
