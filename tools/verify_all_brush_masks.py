"""Audit every brush asset using active graph sockets and actual texture renders.

Run headlessly; reads the supplied library, never saves it or edits preferences.
The atlas includes an authored-UV plane and an angled cube per material, so
projected side layers are exercised too. Palette changes must preserve opacity.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--library',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox import settings as s,masks
rows=list(s.palettes().values());assert len(rows)==86
source_hash=hashlib.sha256(a.library.read_bytes()).hexdigest()
with bpy.data.libraries.load(str(a.library),link=False) as (src,dst):dst.materials=[r['name'] for r in rows]
scene=bpy.context.scene;bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
cols=8;countrows=11;w,h=2.4,1.4
nodes=[];records=[];originals={}
def values(m):
 return [(sock.node.name,sock.name,kind,list(sock.default_value) if kind.startswith('color') else sock.default_value) for sock,kind in masks.controls(m)]
for index,m in enumerate(dst.materials):
 before={k:str(v.to_dict() if hasattr(v,'to_dict') else list(v) if hasattr(v,'to_list') else v) for k,v in m.items()};t=m.node_tree;bsdf=t.nodes['Principled BSDF']
 invariant={x.name:([(l.from_node.name,l.from_socket.name) for l in x.links],str(x.default_value)) for x in bsdf.inputs if x.name!='Base Color' and x.name!='Emission Color'}
 s.preview_palette(m,'Green');initial=values(m);ncount=len(t.nodes)
 s.preview_palette(m,'Blue');s.preview_palette(m,'Default');original=values(m);originals[m.name]=original
 for choice in ('Green','Blue'):
  s.preview_palette(m,choice);assert len(t.nodes)==ncount
  assert {k:str(v.to_dict() if hasattr(v,'to_dict') else list(v) if hasattr(v,'to_list') else v) for k,v in m.items() if k not in (s.BACKUP,'_mtb_palette_slot','_mtb_palette_variant')}==before,m.name
  assert invariant=={x.name:([(l.from_node.name,l.from_socket.name) for l in x.links],str(x.default_value)) for x in bsdf.inputs if x.name!='Base Color' and x.name!='Emission Color'},m.name
  s.preview_palette(m,'Default');assert values(m)==original,m.name
 x=(index%cols+.5)*w;y=-(index//cols+.5)*h
 for iscube in (False,True):
  if iscube:
   bpy.ops.mesh.primitive_cube_add(size=.75,location=(x+.55,y,0),rotation=(math.radians(25),math.radians(20),math.radians(20)))
  else:bpy.ops.mesh.primitive_plane_add(size=1,location=(x-.6,y,0))
  obj=bpy.context.object;obj.name=m.name+(' cube' if iscube else ' plane');obj.data.materials.append(m)
  obj.data.uv_layers.active.name='BaseMaterial'
  attr=obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
  for v in attr.data:v.color=(1,1,1,1)
 output=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
 source=bsdf.inputs['Base Color'].links[0].from_socket
 emission=t.nodes.new('ShaderNodeEmission');t.links.new(source,emission.inputs[0]);t.links.new(emission.outputs[0],output.inputs['Surface'])
 nodes.append((m,emission,source,bsdf.inputs['Alpha']))
 records.append(dict(name=m.name,id=m.get('tm_asset_id'),controls=[(x.node.name,x.name,k) for x,k in masks.controls(m)],metadata_preserved=True,noncolour_layers_preserved=True))
bpy.ops.object.camera_add(location=(cols*w/2,-countrows*h/2,15));scene.camera=bpy.context.object;scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=cols*w
scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.use_denoising=False
scene.render.resolution_x=cols*240;scene.render.resolution_y=countrows*140;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.view_settings.view_transform='Raw'
scene.render.film_transparent=False;scene.world.color=(0,0,0)
arrays={}
for mode in ('colour','opacity'):
 for choice in ('Green','Blue','Stunt'):
  for m,e,source,alpha in nodes:
   s.preview_palette(m,'Green' if choice=='Stunt' else choice,'stunt' if choice=='Stunt' else 'classic')
   if mode=='colour':m.node_tree.links.new(source,e.inputs[0])
   elif alpha.is_linked:m.node_tree.links.new(alpha.links[0].from_socket,e.inputs[0])
   else:
    for l in list(e.inputs[0].links):m.node_tree.links.remove(l)
    e.inputs[0].default_value=(alpha.default_value,)*3+(1,)
  path=a.output/(mode+'-'+choice+'.exr');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
  image=bpy.data.images.load(str(path),check_existing=False)
  arrays[mode,choice]=np.array(image.pixels[:]).reshape(countrows*140,cols*240,4).copy()
  image.filepath_raw=str(a.output/(mode+'-'+choice+'.png'));image.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.image_settings.file_format='PNG';image.save_render(image.filepath_raw,scene=scene);scene.render.image_settings.file_format='OPEN_EXR';scene.view_settings.view_transform='Raw'
for i,r in enumerate(records):
 # Blender image buffers start at the lower edge.
 sl=(slice((countrows-1-i//cols)*140,(countrows-i//cols)*140),slice(i%cols*240,(i%cols+1)*240),slice(0,3))
 delta=abs(arrays['colour','Green'][sl]-arrays['colour','Blue'][sl])
 alpha_delta=float(abs(arrays['opacity','Green'][sl]-arrays['opacity','Blue'][sl]).max())
 assert alpha_delta<1e-6,(r['name'],alpha_delta)
 stunt_delta=float(abs(arrays['colour','Green'][sl]-arrays['colour','Stunt'][sl]).max())
 assert float(abs(arrays['opacity','Green'][sl]-arrays['opacity','Stunt'][sl]).max())<1e-6
 r.update(classic_stunt_max_delta=stunt_delta,green_blue_max_delta=float(delta.max()),green_blue_mean_delta=float(delta.mean()),opacity_palette_delta=alpha_delta)
# Group-input/inline controls must restore after saving and reopening too.
for m,*_ in nodes:s.preview_palette(m,'Green')
snapshot={m.name:values(m) for m,*_ in nodes}
bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'all-brush-audit.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(a.output/'all-brush-audit.blend'),load_ui=False)
for name,expected in snapshot.items():
 m=bpy.data.materials[name];assert values(m)==expected
 s.preview_palette(m,'Default');assert s.BACKUP not in m;assert values(m)==originals[name]
assert hashlib.sha256(a.library.read_bytes()).hexdigest()==source_hash
assert [r['name'] for r in records if max(r['green_blue_max_delta'],r['classic_stunt_max_delta'])<1e-5]==['TM_CanopyGlass_asset']
receipt=dict(passed=True,materials=records,count=len(records),render_passes=6,uv_and_projected_views=True,source_sha256=source_hash,
             opacity_invariant=True,save_reopen_restore=True,game_tested=False,
             native_mask_exception='CanopyGlass: source mask has zero alpha; no forced full-surface tint',
             nonresponders=[r['name'] for r in records if max(r['green_blue_max_delta'],r['classic_stunt_max_delta'])<1e-5])
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2));print('ALL_BRUSH_AUDIT_PASSED',receipt['count'],'NONRESPONDERS',receipt['nonresponders'])
