"""Matched shader-family renders, including paint gradients and data channels.

This is a Blender regression test against reviewed adapters, not game parity.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import bpy
import numpy as np

p=argparse.ArgumentParser()
for k in ('before','after','output'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox.vertex_alpha import sync_all

NAMES=['TM_BlueBay_DecoHill_asset','TM_BlueBay_DecoHill2_asset','TM_GreenCoast_DecoHill_asset',
 'TM_RedIsland_DecoHill2_asset','TM_WhiteShore_DecoHill_asset','TM_DecoHill_asset',
 'TM_RedIsland_DetailsToDirt_asset','TM_CustomBricks_asset','TM_CustomGlass_asset',
 'TM_Stadium_GrassFence_asset','TM_Boost_TriggerFX_asset','TM_Experimental_Vehicles_ExhaustBoost_asset',
 'TM_Experimental_Vehicles_ExhaustFlame2_asset','TM_Experimental_Vehicles_ExhaustNitro_asset',
 'TM_Experimental_Vehicles_ParticleExhaustCenter_asset','TM_Water_asset',
 'TM_BlueBay_Water_asset','TM_Chrono-00-00-01_asset','TM_TurboRoulette_Sign_asset',
 'TM_Ad1x1Screen_asset','TM_DecalPaintSponsor4x1D_asset','TM_Boost_Decal_asset',
 'TM_RoadIce_asset','TM_RoadTech_asset']
baseline={};checks=[];timings={};channels={};alpha_renders={}
for revision,path in [('before',a.before),('after',a.after)]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 started=time.perf_counter()
 with bpy.data.libraries.load(str(path)) as (src,dst):
  assert set(NAMES)<=set(src.materials);dst.materials=list(NAMES)
 timings[revision]=time.perf_counter()-started
 for image in bpy.data.images:
  if image.source=='FILE' and not image.packed_file and image.filepath:
   image.filepath=bpy.path.abspath(image.filepath,library=image.library)
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=4
 scene.cycles.use_denoising=False;scene.cycles.seed=19
 scene.render.threads_mode='FIXED';scene.render.threads=2
 scene.render.resolution_x=768;scene.render.resolution_y=512;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='OPEN_EXR';scene.view_settings.view_transform='Raw'
 world=bpy.data.worlds.new('Regression world');world.use_nodes=True
 world.node_tree.nodes['Background'].inputs['Strength'].default_value=.4;scene.world=world
 bpy.ops.object.camera_add(location=(0,0,60));camera=bpy.context.object
 camera.data.type='ORTHO';camera.data.ortho_scale=18;camera.rotation_euler=(0,0,0);scene.camera=camera
 bpy.ops.object.light_add(type='AREA',location=(-3,-5,16));bpy.context.object.data.energy=2300;bpy.context.object.data.size=12
 objects=[];bindings=[]
 for index,m in enumerate(dst.materials):
  x=(index%6-2.5)*3;y=(1.5-index//6)*3
  for kind in ('plane','cube','side'):
   if kind=='cube':bpy.ops.mesh.primitive_cube_add(size=.85,location=(x+.65,y,.1),rotation=(.5,.4,.3))
   else:bpy.ops.mesh.primitive_plane_add(size=1.1,location=(x-.7,y+(.65 if kind=='side' else -.65),0),rotation=(1.0 if kind=='side' else 0,0,0))
   ob=bpy.context.object;ob.data.materials.append(m);ob.data.uv_layers[0].name='BaseMaterial'
   ob.data.uv_layers.new(name='Lightmap')
   ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
   objects.append(ob)
  tree=m.node_tree;out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
  original=out.inputs['Surface'].links[0].from_socket
  bsdf=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  emission=tree.nodes.new('ShaderNodeEmission')
  bindings.append((m,out,original,bsdf,emission))
  channels[m.name]=[key for key in ('Alpha','Normal','Roughness','Emission Color') if bsdf and bsdf.inputs.get(key)]
 for mode in ('beauty-0','beauty-1','beauty-gradient','Alpha','Normal','Roughness','Emission Color'):
  for ob in objects:
   layer=ob.data.color_attributes['Color']
   values=[]
   for loop in ob.data.loops:
    x=ob.data.vertices[loop.vertex_index].co.x
    alpha=0 if mode=='beauty-0' else 1 if mode=='beauty-1' else min(1,max(0,x+.5))
    values.extend((.25+.5*alpha,.75-.5*alpha,.5,alpha))
   layer.data.foreach_set('color',values)
  sync_all();scene.frame_set(61)
  for m,out,original,bsdf,em in bindings:
   t=m.node_tree
   if mode.startswith('beauty'):
    t.links.new(original,out.inputs['Surface']);continue
   socket=bsdf.inputs.get(mode) if bsdf else None
   for l in list(em.inputs['Color'].links):t.links.remove(l)
   if socket and socket.is_linked:t.links.new(socket.links[0].from_socket,em.inputs['Color'])
   elif socket:
    v=socket.default_value
    em.inputs['Color'].default_value=tuple(v) if hasattr(v,'__len__') and len(v)==4 else (*v,1) if hasattr(v,'__len__') else (v,v,v,1)
   else:em.inputs['Color'].default_value=(0,0,0,1)
   t.links.new(em.outputs[0],out.inputs['Surface'])
  scene.render.filepath=str(a.output/(revision+'-'+mode.replace(' ','-')+'.exr'))
  bpy.ops.render.render(write_still=True)
  im=bpy.data.images.load(scene.render.filepath,check_existing=False)
  pixels=np.array(im.pixels[:],dtype=np.float32);bpy.data.images.remove(im)
  assert np.isfinite(pixels).all(),(revision,mode)
  if revision=='before':baseline[mode]=pixels
  else:
   delta=float(abs(pixels-baseline[mode]).max());assert delta<1e-5,(mode,delta)
   checks.append(dict(mode=mode,max_difference=delta))
  if mode in ('beauty-0','beauty-1'):alpha_renders[revision,mode]=pixels
assert float(abs(alpha_renders['before','beauty-0']-alpha_renders['before','beauty-1']).max())>.01
report=dict(passed=True,materials=NAMES,render_passes=14,checks=checks,diagnostic_channels=channels,
 paint_endpoints_visibly_differ=True,append_seconds=timings,
 scope='Blender adapter regression, not new game parity verification',
 families=['Projected top/side','Alpha endpoints/gradient','RGB paint','Additive effects','Cutout','Illumination','Normal','Roughness','Water'])
(a.output/'verification.json').write_text(json.dumps(report,indent=2))
print('SHADER_FAMILY_RENDERS_VERIFIED',len(NAMES),flush=True)
