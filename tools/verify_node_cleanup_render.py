"""Render identical fixtures before/after cleanup, including painted channels."""
import argparse,json,sys,time
from pathlib import Path
import bpy,numpy as np
p=argparse.ArgumentParser()
for key in ('before','after','output'):p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox.vertex_alpha import sync_all
names=['TM_CustomBricks_asset','TM_BlueBay_DecoHill_asset','TM_Chrono-00-00-01_asset']
checks=[];samples={};timings={}
for revision,path in [('before',a.before),('after',a.after)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t=time.perf_counter()
    with bpy.data.libraries.load(str(path)) as (src,dst):dst.materials=list(names)
    timings[revision]=time.perf_counter()-t
    for image in bpy.data.images:
        if image.source=='FILE' and not image.packed_file:
            absolute=Path(bpy.path.abspath(image.filepath))
            if not absolute.is_file():
                suffix=image.filepath.replace('\\','/').split('/Textures/',1)[-1]
                resolved=a.before.parent/'Textures'/suffix
                assert resolved.is_file(),resolved
                image.filepath=str(resolved)
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=8
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=128;scene.render.resolution_y=96;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='OPEN_EXR';scene.view_settings.view_transform='Raw'
    world=bpy.data.worlds.new('Fixture world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7;scene.world=world
    bpy.ops.object.camera_add(location=(4,-6,4));camera=bpy.context.object;camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=5;scene.camera=camera
    bpy.ops.object.light_add(type='AREA',location=(-3,-4,6));bpy.context.object.data.energy=700;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=4
    bpy.ops.mesh.primitive_cube_add();obj=bpy.context.object;obj.data.uv_layers[0].name='BaseMaterial'
    color=obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    for material in dst.materials:
        obj.data.materials.clear();obj.data.materials.append(material)
        for alpha,rgb in [(0,(1,1,1)),(1,(.4,.7,.9))]:
            color.data.foreach_set('color',np.tile((*rgb,alpha),len(color.data)).astype(np.float32))
            sync_all();scene.frame_set(61)
            key=material.name+str(alpha);render=a.output/(revision+'-'+key+'.exr');scene.render.filepath=str(render)
            bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(str(render),check_existing=False);values=np.array(im.pixels[:]);bpy.data.images.remove(im)
            if revision=='before':samples[key]=values
            else:
                difference=float(np.abs(samples[key]-values).max());assert difference<1e-5,(key,difference)
                checks.append(dict(material=material.name,alpha=alpha,rgb=rgb,max_difference=difference))
proof=dict(passed=True,renders=12,checks=checks,append_seconds=timings,append_timing_note='One representative append per revision, not an Asset Browser latency benchmark')
(a.output/'verification.json').write_text(json.dumps(proof,indent=2));print('NODE_CLEANUP_RENDER_VERIFIED',len(checks))
