"""Render-test the native alpha/chroma operation using real library materials."""
import argparse,json,sys
from pathlib import Path
import bpy
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox import settings as s,masks
s.register()
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_RoadTech_asset','TM_RoadBump_asset']
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_plane_add(size=2);plane=bpy.context.object
plane.data.uv_layers.active.name='BaseMaterial'
bpy.ops.object.camera_add(location=(0,0,3));scene.camera=bpy.context.object
scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=2
scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.use_denoising=False
scene.render.resolution_x=scene.render.resolution_y=32;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.view_settings.view_transform='Raw'
materials=[]
for m in dst.materials:
    metadata=dict(m.items());images=[n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
    s.preview_palette(m,'Green')
    assert masks.NAME in m.node_tree.nodes,m.name
    assert dict(m.items()).keys()==metadata.keys()|{s.BACKUP}
    assert m.get('tm_asset_id')==metadata.get('tm_asset_id')
    assert images==[n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
    count=len(m.node_tree.nodes)
    s.preview_palette(m,'Blue');assert len(m.node_tree.nodes)==count
    materials.append(m.name)
group=dst.materials[0].node_tree.nodes[masks.NAME].node_tree
m=bpy.data.materials.new('Mask numeric fixture');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
n=t.nodes.new('ShaderNodeGroup');n.node_tree=group
em=t.nodes.new('ShaderNodeEmission');out=t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(n.outputs[0],em.inputs[0]);t.links.new(em.outputs[0],out.inputs[0]);plane.data.materials.append(m)
base=np.array([.2,.3,.4]);mask=np.array([.2,.8,.4]);target=np.array([.4,.2,.6])
chroma=max(mask[1]-.5*(mask[0]+mask[2]),0);grey=mask[1]-chroma
replacement=np.clip(chroma*target+grey*target.mean(),0,1)
n.inputs['Base'].default_value=(*base,1);n.inputs['Mask'].default_value=(*mask,1);n.inputs['Target'].default_value=(*target,1)
tests=[]
for enable,alpha in [(0,1),(1,0),(1,.25),(1,.5),(1,1)]:
    n.inputs['Enabled'].default_value=enable;n.inputs['Mask alpha'].default_value=alpha
    scene.render.filepath=str(a.output/f'mask-{enable}-{alpha}.exr');bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=np.array(image.pixels[:]).reshape(32,32,4)[4:-4,4:-4,:3]
    expected=base*(1-enable*alpha)+replacement*enable*alpha
    error=float(abs(pixels-expected).max());assert error<.0005,(alpha,error)
    tests.append(dict(enable=enable,alpha=alpha,max_error=error))
# Actual texture previews, using the corrected surface color without lighting.
scene.render.resolution_x=scene.render.resolution_y=256
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
for mat in dst.materials:
    for choice in ['Green','Blue']:
        s.preview_palette(mat,choice)
        nt=mat.node_tree;source=nt.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_socket
        output=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
        previous=output.inputs['Surface'].links[0].from_socket
        e=nt.nodes.new('ShaderNodeEmission');nt.links.new(source,e.inputs[0]);nt.links.new(e.outputs[0],output.inputs[0])
        plane.data.materials.clear();plane.data.materials.append(mat)
        scene.render.filepath=str(a.output/f'{mat.name}-{choice}.png');bpy.ops.render.render(write_still=True)
        nt.links.new(previous,output.inputs['Surface']);nt.nodes.remove(e)
s.unregister()
road=[]
for choice in ['Green','Blue']:
    im=bpy.data.images.load(str(a.output/f'TM_RoadTech_asset-{choice}.png'),check_existing=False)
    road.append(np.array(im.pixels[:]).reshape(256,256,4)[:,:,:3])
center=(slice(80,176),slice(64,192))
center_delta=float(abs(road[0][center]-road[1][center]).max())
center_chroma=float(np.ptp(road[0][center],axis=2).max())
assert center_delta<2/255,(center_delta,'Unmasked center changed')
assert center_chroma<.08,(center_chroma,'Unmasked center is no longer neutral')
assert float(abs(road[0]-road[1]).max())>.1,'No masked palette response'
receipt=dict(passed=True,materials=materials,numeric_alpha_renders=tests,actual_texture_renders=4,
             roadtech_unmasked_center_delta=center_delta,roadtech_unmasked_center_chroma=center_chroma,
             repeated_edits_no_duplicates=True,source_images_and_identity_preserved=True,game_tested=False)
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2));print('NATIVE_MASK_TEST_PASSED',json.dumps(receipt))
