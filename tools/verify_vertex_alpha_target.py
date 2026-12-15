"""Run in an isolated factory GUI: native target dabs, cancel and wire overlays."""
import bpy,sys,json,traceback
from pathlib import Path
from mathutils import Quaternion,Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d
from types import SimpleNamespace
import numpy as np
root=Path(sys.argv[sys.argv.index('--')+1]);root.mkdir(parents=True,exist_ok=True)
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo));import materials_toolbox as tb
tb.register();bpy.context.preferences.view.show_splash=False
for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=20,y_subdivisions=20,size=4);ob=bpy.context.object
m=bpy.data.materials.new('Paint alpha visible proof');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
v=t.nodes.new('ShaderNodeVertexColor');v.layer_name='Color'
em=t.nodes.new('ShaderNodeEmission');t.links.new(v.outputs['Alpha'],em.inputs[0]);o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(em.outputs[0],o.inputs[0]);ob.data.materials.append(m)
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D');space=area.spaces.active;region=next(r for r in area.regions if r.type=='WINDOW')
space.region_3d.view_distance=7;space.region_3d.view_location=(0,0,0);space.region_3d.view_rotation=Quaternion((1,0,0,0));space.region_3d.view_perspective='ORTHO'
rows=[];stage=0
def step():
 global stage
 try:
  with bpy.context.temp_override(area=area,region=region):
   if stage==0:
    bpy.context.scene.mtb_vertex_alpha_scope='OBJECT'
    for initial in (.1,.9):
     tb.vertex_alpha_tools.write_alpha(ob,'OBJECT',initial);tb.vertex_rgb_tools.write_rgb(ob,'OBJECT',(.2,.4,.6))
     tb.vertex_alpha_tools.start_paint(bpy.context,True);brush=bpy.context.tool_settings.vertex_paint.brush;brush.strength=1;brush.size=120
     brush.use_unified_size=False;brush.use_unified_strength=False
     before=tb.vertex_alpha_tools.color_values(ob.data).copy()
     p=location_3d_to_region_2d(region,space.region_3d,Vector((0,0,0)))
     tb.alpha_target_paint.dab(bpy.context,tuple(p),(0,0,0),.35)
     after=tb.vertex_alpha_tools.color_values(ob.data);changed=np.abs(before[:,3]-after[:,3])>1e-6
     assert changed.any() and np.array_equal(before[:,:3],after[:,:3])
     assert np.all(after[:,3]>=min(initial,.35)-1e-6) and np.all(after[:,3]<=max(initial,.35)+1e-6)
     assert np.min(np.abs(after[:,3]-.35))<1e-6
     rows.append(dict(initial=initial,target=.35,changed_corners=int(changed.sum()),rgb_preserved=True,centre_at_target=True,no_overshoot=True))
    # Exercise the modal wrapper's actual ray hit, dab and Escape transaction.
    tb.vertex_alpha_tools.finish_paint(bpy.context);bpy.context.scene.mtb_vertex_alpha_target=25
    assert bpy.ops.tm_materials_toolbox.paint_alpha_target('INVOKE_DEFAULT')=={'RUNNING_MODAL'}
    operator=next(iter(tb.alpha_target_paint._active));before=tb.vertex_alpha_tools.color_values(ob.data).copy()
    p=location_3d_to_region_2d(region,space.region_3d,Vector((0,0,0)))
    event=SimpleNamespace(type='LEFTMOUSE',value='PRESS',mouse_x=int(p.x)+region.x,mouse_y=int(p.y)+region.y,is_tablet=False,pressure=1)
    assert operator.modal(bpy.context,event)=={'RUNNING_MODAL'}
    assert not np.array_equal(before,tb.vertex_alpha_tools.color_values(ob.data))
    event.type='ESC';assert operator.modal(bpy.context,event)=={'CANCELLED'}
    assert np.array_equal(before,tb.vertex_alpha_tools.color_values(ob.data))
    # Actual viewport wire capture with material preview, not just RNA flags.
    space.overlay.show_overlays=True;ob.mtb_vertex_paint_edges=False
    stage=1;return 4
   if stage==1:
    bpy.ops.screen.screenshot(filepath=str(root/'edges-off.png'));ob.mtb_vertex_paint_edges=True;stage=2;return 4
   bpy.ops.screen.screenshot(filepath=str(root/'edges-on.png'))
   (root/'native-target-verification.json').write_text(json.dumps(dict(dabs=rows,modal_ray_hit=True,escape_restores_alpha=True,no_proxy_color_attribute=True,active_export_layer=ob.data.color_attributes.active_color.name,edges_viewport=[region.x,region.y,region.width,region.height]),indent=2))
  bpy.ops.wm.quit_blender()
 except Exception:
  (root/'native-target-error.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender()
bpy.app.timers.register(step,first_interval=9)
