import bpy,sys,json,math
import numpy as np
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--trial',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
repo=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);sys.path[:0]=[str(repo),str(repo/'tools')]
from family_thumbnail_material import preview_copy
from materials_toolbox.vertex_alpha import sync_all
lib=a.source.resolve()
with bpy.data.libraries.load(str(lib)) as (s,d):d.materials=['TM_DecoHill_asset','TM_Chrono-00-00-01_asset']
for im in bpy.data.images:
 if im.source=='FILE' and not im.packed_file:
  suffix=im.filepath.replace('\\','/').split('/Textures/',1)[-1];p=lib.parent/'Textures'/suffix
  if p.is_file():im.filepath=str(p)
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x=256;s.render.resolution_y=256;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Flat gallery');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.03,.04,.05,1)
bpy.ops.object.camera_add(location=(0,0,40));s.camera=bpy.context.object;s.camera.data.type='ORTHO';s.camera.data.ortho_scale=32
bpy.ops.mesh.primitive_grid_add(x_subdivisions=97,y_subdivisions=97,size=32);ob=bpy.context.object;ob.data.uv_layers[0].name='BaseMaterial'
# Sample DecoHill's authored wood region; grass remains world projected.
for uv in ob.data.uv_layers[0].data:uv.uv.y*=.22
c=ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT');m,_,_=preview_copy(d.materials[0],flat=True);ob.data.materials.append(m)

for n in m.node_tree.nodes:
 if n.type=='GROUP' and n.inputs.get('Use painted vertex alpha'):
  n.inputs['Use painted vertex alpha'].driver_remove('default_value');n.inputs['Use painted vertex alpha'].default_value=1
coords=np.array([v.co[:] for v in ob.data.vertices]);pixels=np.column_stack(((coords[:,0]/32+.5)*256,(.5-coords[:,1]/32)*256));colors=np.ones((len(coords),4),dtype=np.float32)
def render(name):
 ob.data.update();bpy.context.view_layer.update();sync_all();bpy.context.view_layer.update();s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
if a.trial:
 for alpha in [0,1]:colors[:,3]=alpha;c.data.foreach_set('color',colors.ravel());render('deco-'+str(alpha))
else:
 path=[]
 for row in range(4):
  xs=np.linspace(24,232,7)
  if row%2:xs=xs[::-1]
  path.extend((float(x),float(44+row*56)) for x in xs)
 history=[];rows=[]
 for i,pos in enumerate(path):
  if history:
   previous=np.array(history[-1]);current=np.array(pos);dist=np.linalg.norm(current-previous);history.extend([tuple(previous+(current-previous)*t) for t in np.linspace(0,1,max(2,int(dist/3)))])
  else:history.append(pos)
  dist=np.sqrt(((pixels[:,None,:]-np.array(history)[None,:,:])**2).sum(axis=2)).min(axis=1)
  colors[:,3]=np.clip((28-dist)/6,0,1);c.data.foreach_set('color',colors.ravel());render('paint-%02d'%i);rows.append(dict(frame=i,brush=pos,painted_vertices=int((colors[:,3]>.5).sum())))
 (out/'paint-path.json').write_text(json.dumps(rows,indent=2))
# Restore full atlas UVs for the Chrono digit.
for uv in ob.data.uv_layers[0].data:uv.uv.y/=.22
ob.data.materials.clear();m,_,_=preview_copy(d.materials[1],flat=True);ob.data.materials.append(m)
# The native MulInside atlas changes; every other texture path is retained.
g=m.node_tree.nodes['TM Animated MulInside'];socket=g.inputs['Manual Frame (-1 = timeline)']
for link in list(socket.links):m.node_tree.links.remove(link)
for frame in (range(10) if not a.trial else [0,5]):socket.default_value=frame;render('chrono-%02d'%frame)
print('REAL_MATERIAL_DEMOS_RENDERED',flush=True)
