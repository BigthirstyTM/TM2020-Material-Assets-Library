"""Verify RGB/alpha isolation, scoped restore, brush configuration and persistence."""
import bpy,sys,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
bpy.ops.wm.read_factory_settings(use_empty=True);toolbox.register();a=toolbox.vertex_alpha_tools;r=toolbox.vertex_rgb_tools
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.mesh.primitive_cube_add();ob=bpy.context.object
for p in ob.data.polygons:p.material_index=p.index%2
layer=ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
original=np.array([(.2+i*.001,.4,.6,(i+1)/25) for i in range(len(layer.data))],dtype=np.float32);layer.data.foreach_set('color',original.ravel())
other=ob.copy();other.data=ob.data;bpy.context.collection.objects.link(other)
r.write_rgb(ob,'MATERIAL',(.8,.1,.3));v=a.color_values(ob.data);ids=a.corner_indices(ob.data,a.face_indices(ob,'MATERIAL'));rest=[i for i in range(len(v)) if i not in ids]
assert other.data!=ob.data and np.array_equal(a.color_values(other.data),original)
assert np.array_equal(v[:,3],original[:,3]) and np.allclose(v[ids,:3],(.8,.1,.3)) and np.array_equal(v[rest],original[rest])
r.reset_original(ob,'MATERIAL');assert np.array_equal(a.color_values(ob.data),original)
r.write_rgb(ob,'OBJECT',(.9,.3,.5));a.write_alpha(ob,'OBJECT',.25);r.reset_original(ob,'OBJECT');v=a.color_values(ob.data);assert np.array_equal(v[:,:3],original[:,:3]) and np.all(v[:,3]==.25)
a.reset_original(ob,'OBJECT');assert np.array_equal(a.color_values(ob.data),original)
# A missing canonical layer is removed only when both channels are restored.
bpy.ops.mesh.primitive_plane_add();fresh=bpy.context.object;r.write_rgb(fresh,'OBJECT',(.4,.5,.6));a.write_alpha(fresh,'OBJECT',.2);r.reset_original(fresh,'OBJECT');assert fresh.data.color_attributes.get('Color') and np.all(a.color_values(fresh.data)[:,3]==.2)
a.reset_original(fresh,'OBJECT');assert fresh.data.color_attributes.get('Color') is None
r.write_rgb(fresh,'OBJECT',(.2,.4,.6));r.reset_original(fresh,'OBJECT');assert fresh.data.color_attributes.get('Color') is None
# Picker edits are non-destructive; explicit fills preserve alpha.
bpy.context.scene.mtb_vertex_alpha_scope='OBJECT';a.write_alpha(fresh,'OBJECT',.7)
before=a.color_values(fresh.data).copy();bpy.context.scene.mtb_vertex_rgb_color=(.12,.34,.56);assert np.array_equal(a.color_values(fresh.data),before)
bpy.ops.tm_materials_toolbox.vertex_rgb(action='FILL');v=a.color_values(fresh.data);assert np.allclose(v,(.12,.34,.56,.7))
# Paint/finish retains the established mask transaction and alpha-only tools.
bpy.context.scene.mtb_vertex_paint_channel='RGB';r.start_paint(bpy.context);brush=bpy.context.tool_settings.vertex_paint.brush
assert brush.get(r.BRUSH_TAG) and brush.blend=='MIX' and not brush.use_alpha and not brush.use_unified_color
bpy.context.scene.mtb_vertex_paint_channel='ALPHA';assert bpy.context.tool_settings.vertex_paint.brush.get(a.BRUSH_TAG)
bpy.context.scene.mtb_vertex_paint_channel='RGB';assert bpy.context.tool_settings.vertex_paint.brush.get(r.BRUSH_TAG)
a.finish_paint(bpy.context);assert a.PAINT_STATE not in fresh
# Original RGB survives save/reopen and rejects changed topology.
bpy.context.view_layer.objects.active=ob;bpy.ops.object.select_all(action='DESELECT');ob.select_set(True)
r.write_rgb(ob,'OBJECT',(.3,.5,.7));name=ob.name;bpy.ops.wm.save_as_mainfile(filepath=str(out/'rgb-restore.blend'));bpy.ops.wm.open_mainfile(filepath=str(out/'rgb-restore.blend'),load_ui=False);ob=bpy.data.objects[name];bpy.context.view_layer.objects.active=ob;ob.select_set(True);r.reset_original(ob,'OBJECT');assert np.array_equal(a.color_values(ob.data),original)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.subdivide();bpy.ops.object.mode_set(mode='OBJECT')
expected=a.original_values(ob.data,json.loads(ob.data[r.ORIGINAL]),r.ORIGINAL_ATTRIBUTE,'rgb',3).copy()
r.reset_original(ob,'OBJECT');assert np.allclose(a.color_values(ob.data)[:,:3],expected)
toolbox.unregister();assert not hasattr(bpy.types.Scene,'mtb_vertex_rgb_color')
(out/'verification.json').write_text(json.dumps(dict(scoped_rgb=True,alpha_preserved=True,shared_mesh_isolated=True,independent_channel_resets=True,created_attribute_restored=True,explicit_fill=True,brush_channel_switch=True,save_reopen=True,topology_interpolation=True),indent=2));print('VERTEX_RGB_INTEGRATION_PASSED')
