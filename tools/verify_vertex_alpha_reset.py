"""Verify persistent alpha restore against authored mesh data and real operators."""
import bpy, sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
bpy.ops.wm.read_factory_settings(use_empty=True);toolbox.register();t=toolbox.vertex_alpha_tools
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.mesh.primitive_cube_add();obj=bpy.context.object
layer=obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
original=np.array([(.2,.4,.6,(i+1)/25) for i in range(len(layer.data))],dtype=np.float32)
layer.data.foreach_set('color',original.ravel())
for p in obj.data.polygons:p.material_index=p.index%2
other=obj.copy();other.data=obj.data;bpy.context.collection.objects.link(other)
t.write_alpha(obj,'MATERIAL',0);t.write_alpha(obj,'OBJECT',.5)
assert obj.data!=other.data
t.reset_original(obj,'MATERIAL');values=t.color_values(obj.data)
indices=t.corner_indices(obj.data,t.face_indices(obj,'MATERIAL'))
assert np.array_equal(values[indices],original[indices])
assert np.all(values[[i for i in range(len(values)) if i not in indices],3]==.5)
assert np.array_equal(t.color_values(other.data),original)
# Reset must retain RGB edited after the alpha snapshot.
values[0,:3]=(.7,.1,.3);obj.data.color_attributes['Color'].data.foreach_set('color',values.ravel())
t.reset_original(obj,'OBJECT');assert np.array_equal(t.color_values(obj.data)[:,3],original[:,3])
assert np.allclose(t.color_values(obj.data)[0,:3],(.7,.1,.3))
# Original values survive save/reopen and repeated fills, rather than becoming 100%.
name=obj.name;t.write_alpha(obj,'OBJECT',.9)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'restore.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'restore.blend'),load_ui=False);obj=bpy.data.objects[name]
bpy.context.view_layer.objects.active=obj
t.reset_original(obj,'OBJECT');assert np.array_equal(t.color_values(obj.data)[:,3],original[:,3])
# A originally missing canonical Color is restored to missing, preserving other color layers.
bpy.ops.mesh.primitive_plane_add();fresh=bpy.context.object
other_layer=fresh.data.color_attributes.new(name='Authored RGB',type='FLOAT_COLOR',domain='CORNER')
for item in other_layer.data:item.color=(.13,.37,.59,.23)
fresh.data.color_attributes.active_color=other_layer
t.write_alpha(fresh,'OBJECT',0);t.reset_original(fresh,'OBJECT')
assert fresh.data.color_attributes.get('Color') is None
assert fresh.data.color_attributes.active_color.name=='Authored RGB'
assert np.allclose([x.color[:] for x in fresh.data.color_attributes['Authored RGB'].data],(.13,.37,.59,.23))
# If RGB was subsequently painted, reset alpha without deleting that RGB.
t.write_alpha(fresh,'OBJECT',0);fresh.data.color_attributes['Color'].data[0].color=(.8,.2,.4,0)
t.reset_original(fresh,'OBJECT');assert fresh.data.color_attributes.get('Color')
assert np.allclose(fresh.data.color_attributes['Color'].data[0].color,(.8,.2,.4,1))
# Refuse to restore onto different topology without touching paint data.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.subdivide();bpy.ops.object.mode_set(mode='OBJECT')
before=t.color_values(fresh.data).copy()
try:t.reset_original(fresh,'OBJECT');raise AssertionError('Changed topology accepted')
except ValueError:pass
assert np.array_equal(before,t.color_values(fresh.data))
toolbox.unregister()
(out/'verification.json').write_text(json.dumps(dict(original_mixed_alpha=True,material_scope=True,shared_mesh_isolated=True,rgb_preserved=True,save_reopen=True,missing_layer_restored=True,other_color_layers_preserved=True,new_rgb_retained=True,topology_guard=True),indent=2))
print('VERTEX_ALPHA_RESET_VERIFIED')
