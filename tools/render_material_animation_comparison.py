import bpy,sys,importlib,argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--trial',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'))
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False,persistent=False)
sys.path.insert(0,str(a.source.resolve()));from materials_toolbox import animation
animation.register()
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_Chrono-00-00-01_asset','TM_ItemObstacle_ScreenPusherLevel0_asset']
for m in dst.materials:
 for image in bpy.data.images:
  if image.filepath:image.filepath=bpy.path.abspath(image.filepath)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.resolution_x=640;scene.render.resolution_y=256;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.fps=24;scene.view_settings.view_transform='AgX';scene.view_settings.exposure=1
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.1,.13,.17,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.7
for m,x,sx in [(dst.materials[0],-2.15,.8),(dst.materials[1],1,1.6)]:
 bpy.ops.mesh.primitive_plane_add(size=2,location=(x,0,0));obj=bpy.context.object;obj.scale=(sx,.8,1);obj.data.uv_layers[0].name='BaseMaterial';obj.data.materials.append(m)
bpy.ops.object.camera_add(location=(0,0,10));scene.camera=bpy.context.object;scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=6.5
bpy.ops.object.light_add(type='AREA',location=(0,0,5));bpy.context.object.data.energy=600;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5
assert animation.connect(scene)==2
scene.tm_preview_uv_anims=True;scene.tm_preview_use_timeline=False;scene.mtb_gameplay_time=0
frames=[0,12,24] if a.trial else list(range(32))
for mode,simulate in [('fixed',False),('simulate',True)]:
 scene.mtb_simulate_gameplay=simulate
 folder=a.output/mode;folder.mkdir(exist_ok=True)
 for i in frames:
  scene.tm_preview_time=i*160
  scene.frame_set(i+1);bpy.context.view_layer.update()
  scene.render.filepath=str(folder/f'{i:03}.png');bpy.ops.render.render(write_still=True)
 (a.output/'render-receipt.json').write_text(json.dumps({'materials':[m.name for m in dst.materials],'mode':mode,'frames':frames,'actual_bridge':True,'gameplay_fixed_seconds':0,'time_step_seconds':.16},indent=2))
print('ANIMATION_COMPARISON_RENDERED',flush=True)

